"""Speaker embedding extraction with a fixed window and hop.

Two pretrained models (no training):

* Resemblyzer ``VoiceEncoder`` (Apache-2.0, https://github.com/resemble-ai/Resemblyzer):
  the GE2E LSTM d-vector of Wan et al. 2018, 256 dimensions, 1.6 s window.
  ``rate=2.5`` windows per second gives a 0.4 s hop.
* SpeechBrain ECAPA-TDNN ``speechbrain/spkrec-ecapa-voxceleb`` (Apache-2.0,
  Desplanques et al. 2020), 192 dimensions, 1.5 s window, 0.4 s hop.
* WeSpeaker ResNet34 ``Wespeaker/wespeaker-voxceleb-resnet34-LM`` (CC BY 4.0,
  Wang et al. 2023), 256 dimensions, 1.5 s window, 0.4 s hop (the windows of
  ECAPA). E6 of the v3 experiments; see ``diar.wespeaker_resnet``.

Rules from the paper plan (section 3.2):
* Do not call Resemblyzer ``preprocess_wav``: it trims silence and moves all
  times. We apply only its volume normalisation.
* Load audio with soundfile (see ``diar.data.decode_audio``), not with
  torchaudio file I/O.

Each file gives an ``.npz`` file with ``emb`` (n, d) float32 and ``centers``
(n,) in seconds: the centre time of each window.
"""

import os

import numpy as np

SAMPLE_RATE = 16000
HOP_S = 0.4


def save_embeddings(path, emb, centers, **meta):
    """Write an .npz file atomically (a partial file never looks complete)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp.npz"
    np.savez(tmp, emb=np.asarray(emb, dtype=np.float32),
             centers=np.asarray(centers, dtype=np.float64),
             **{k: np.asarray(v) for k, v in meta.items()})
    os.replace(tmp, path)


def load_embeddings(path):
    with np.load(path) as z:
        return {k: z[k] for k in z.files}


class ResemblyzerEmbedder:
    """Resemblyzer d-vectors, one per 1.6 s window, hop 1/rate seconds."""

    name = "resemblyzer"
    window_s = 1.6

    def __init__(self, device="cuda", rate=2.5, batch_size=256):
        import torch
        from resemblyzer import VoiceEncoder

        try:
            self.encoder = VoiceEncoder(device=device, verbose=False)
        except Exception as err:  # torch >= 2.6 loads with weights_only=True
            if "weights_only" not in str(err):
                raise
            # The checkpoint is the file that ships inside the Resemblyzer
            # package, so a full load is safe here.
            original = torch.load
            torch.load = lambda *a, **k: original(*a, **{**k, "weights_only": False})
            try:
                self.encoder = VoiceEncoder(device=device, verbose=False)
            finally:
                torch.load = original
        self.encoder.eval()
        self.torch = torch
        self.rate = rate
        self.hop_s = 1.0 / rate
        self.batch_size = batch_size

    def embed(self, wav):
        """Return (emb, centers). Same slicing as ``VoiceEncoder.embed_utterance``."""
        from resemblyzer import audio

        torch = self.torch
        wav = audio.normalize_volume(wav, -30, increase_only=True)  # as preprocess_wav, no trim
        wav_slices, mel_slices = self.encoder.compute_partial_slices(len(wav), self.rate, 0.75)
        if wav_slices[-1].stop >= len(wav):
            wav = np.pad(wav, (0, wav_slices[-1].stop - len(wav)))
        mel = audio.wav_to_mel_spectrogram(wav)
        out = []
        with torch.inference_mode():
            for i in range(0, len(mel_slices), self.batch_size):
                batch = np.stack([mel[s] for s in mel_slices[i:i + self.batch_size]])
                out.append(self.encoder(torch.from_numpy(batch).to(self.encoder.device)).cpu().numpy())
        emb = np.concatenate(out)
        centers = np.array([(s.start + s.stop) / 2 / SAMPLE_RATE for s in wav_slices])
        return emb, centers


class EcapaEmbedder:
    """SpeechBrain ECAPA-TDNN embeddings on fixed 1.5 s windows with a 0.4 s hop."""

    name = "ecapa"
    source = "speechbrain/spkrec-ecapa-voxceleb"
    revision = "0f99f2d0ebe89ac095bcc5903c4dd8f72b367286"  # checked on 2026-11-27

    def __init__(self, device="cuda", savedir="pretrained_models/ecapa",
                 window_s=1.5, hop_s=HOP_S, batch_size=128):
        import torch
        from huggingface_hub import snapshot_download
        from speechbrain.inference.speaker import EncoderClassifier

        # Download a pinned model revision, then load it from the local folder.
        # The model's hyperparams.yaml names the Hugging Face repository in
        # "pretrained_path"; the override makes SpeechBrain use the pinned copy.
        from .data import hf_token, with_retries

        local = with_retries(lambda: snapshot_download(
            self.source, revision=self.revision, local_dir=savedir + "_download",
            token=hf_token()), what=f"download {self.source}")
        self.model = EncoderClassifier.from_hparams(
            source=local, savedir=savedir, overrides={"pretrained_path": local},
            run_opts={"device": device})
        self.model.eval()
        self.torch = torch
        self.device = device
        self.window_s = window_s
        self.hop_s = hop_s
        self.batch_size = batch_size

    def embed(self, wav):
        torch = self.torch
        win = int(round(self.window_s * SAMPLE_RATE))
        hop = int(round(self.hop_s * SAMPLE_RATE))
        n = max(1, int(np.ceil(max(len(wav) - win, 0) / hop)) + 1)
        need = (n - 1) * hop + win
        if need > len(wav):
            wav = np.pad(wav, (0, need - len(wav)))  # zero-pad the last window
        starts = np.arange(n) * hop
        out = []
        with torch.inference_mode():
            for i in range(0, n, self.batch_size):
                batch = np.stack([wav[s:s + win] for s in starts[i:i + self.batch_size]])
                e = self.model.encode_batch(torch.from_numpy(batch).to(self.device))
                out.append(e.squeeze(1).float().cpu().numpy())
        emb = np.concatenate(out)
        emb /= np.maximum(np.linalg.norm(emb, axis=1, keepdims=True), 1e-10)
        centers = (starts + win / 2) / SAMPLE_RATE
        return emb, centers


def window_grid(n_samples, window_s, hop_s, sample_rate=SAMPLE_RATE):
    """(number of windows, start samples, centre times) of the ECAPA window grid.

    The last window ends at or after the end of the audio (the audio is
    padded with zeros to ``(n - 1) * hop + window`` samples). ECAPA and
    WeSpeaker use this grid, so their embeddings have the same times.
    """
    win = int(round(window_s * sample_rate))
    hop = int(round(hop_s * sample_rate))
    n = max(1, int(np.ceil(max(n_samples - win, 0) / hop)) + 1)
    starts = np.arange(n) * hop
    return n, starts, (starts + win / 2) / sample_rate


def wespeaker_frames(window_s, hop_s, frame_ms=25, shift_ms=10, sample_rate=SAMPLE_RATE):
    """(frames per window, frames per hop) of Kaldi frames without edge padding.

    A 1.5 s window has 1 + (24000 - 400) // 160 = 148 frames; a 0.4 s hop
    is 40 frames.
    """
    win = int(round(window_s * sample_rate))
    shift = sample_rate * shift_ms // 1000
    length = sample_rate * frame_ms // 1000
    return 1 + (win - length) // shift, int(round(hop_s * sample_rate)) // shift


class WeSpeakerEmbedder:
    """WeSpeaker ResNet34-LM embeddings on fixed 1.5 s windows with a 0.4 s hop.

    The windows are those of ``EcapaEmbedder`` (``window_grid``). The filter
    banks of the whole file are computed once. Each window takes its 148
    frames (10 ms shift, 25 ms frames), and the mean of the window is
    subtracted, as the WeSpeaker toolkit does for one segment. The output
    is L2-normalized.

    The model files come from the pinned revision of the Hugging Face
    repository (not gated, CC BY 4.0). The SHA-256 of ``avg_model`` is
    checked, so another file stops the run.
    """

    name = "wespeaker"
    source = "Wespeaker/wespeaker-voxceleb-resnet34-LM"
    revision = "f0c48c298fd835726c27956a5d617bad7115627e"   # checked on 2026-11-30
    sha256 = "9872b375f2c6a3851ca471cbbf59e06efd23a627d78bf5872e1f0269fd298449"

    def __init__(self, device="cuda", savedir="pretrained_models/wespeaker", window_s=1.5,
                 hop_s=HOP_S, batch_size=256, model=None):
        import torch

        self.torch = torch
        self.device = device
        self.window_s = window_s
        self.hop_s = hop_s
        self.batch_size = batch_size
        if model is None:
            model = self.load_model(device, savedir)
        self.model = model

    @classmethod
    def load_model(cls, device, savedir):
        import hashlib

        from huggingface_hub import snapshot_download

        from .data import hf_token, with_retries
        from .wespeaker_resnet import load_resnet34

        local = with_retries(lambda: snapshot_download(
            cls.source, revision=cls.revision, local_dir=savedir,
            allow_patterns=["avg_model", "config.yaml"], token=hf_token()),
            what=f"download {cls.source}")
        path = os.path.join(local, "avg_model")
        with open(path, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        if digest != cls.sha256:
            raise RuntimeError(f"{path}: SHA-256 {digest}, expected {cls.sha256}. The model "
                               "file is not the pinned WeSpeaker ResNet34-LM.")
        return load_resnet34(path, device)

    def frames(self):
        """(frames per window, frames per hop) of the Kaldi frames (25 ms, 10 ms shift)."""
        return wespeaker_frames(self.window_s, self.hop_s)

    def embed(self, wav):
        from .wespeaker_resnet import fbank, window_features

        torch = self.torch
        n, starts, centers = window_grid(len(wav), self.window_s, self.hop_s)
        need = int(starts[-1]) + int(round(self.window_s * SAMPLE_RATE))
        if need > len(wav):
            wav = np.pad(wav, (0, need - len(wav)))   # zero-pad the last window
        per_window, per_hop = self.frames()
        out = []
        with torch.inference_mode():
            feats = fbank(torch.from_numpy(np.ascontiguousarray(wav, dtype=np.float32))
                          .to(self.device))
            windows = window_features(feats, n, per_window, per_hop)
            for i in range(0, n, self.batch_size):
                e = self.model(windows[i:i + self.batch_size])
                out.append(e.float().cpu().numpy())
        emb = np.concatenate(out)
        emb /= np.maximum(np.linalg.norm(emb, axis=1, keepdims=True), 1e-10)
        return emb, centers


def make_embedder(name, device="cuda", cache_dir="pretrained_models"):
    if name == "resemblyzer":
        return ResemblyzerEmbedder(device=device)
    if name == "ecapa":
        return EcapaEmbedder(device=device, savedir=os.path.join(cache_dir, "ecapa"))
    if name == "wespeaker":
        return WeSpeakerEmbedder(device=device, savedir=os.path.join(cache_dir, "wespeaker"))
    raise ValueError(f"unknown embedding model: {name}")


class LazyEmbedder:
    """An embedder that loads its model on first use.

    When a run continues from a cache that already has all embeddings, no
    model loads and nothing downloads (see ``pipeline.embed_split``).
    """

    def __init__(self, name, **kwargs):
        self.name = name
        self.kwargs = kwargs
        self.model = None

    def get(self):
        if self.model is None:
            self.model = make_embedder(self.name, **self.kwargs)
        return self.model

    def embed(self, wav):
        return self.get().embed(wav)

    @property
    def window_s(self):
        return self.get().window_s

    @property
    def hop_s(self):
        return self.get().hop_s
