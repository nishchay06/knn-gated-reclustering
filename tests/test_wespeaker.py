"""Tests of the WeSpeaker embedder (E6) without the model file.

The window grid and the frame counts need only numpy. The other tests need
torch and torchaudio (skipped if absent). They use the ResNet34 with random
weights, so no download is necessary.
"""

import numpy as np
import pytest

from diar import embed


def test_window_grid_is_the_ecapa_grid():
    for n_samples in (100, 24000, 24001, 16000 * 61 + 37):
        n, starts, centers = embed.window_grid(n_samples, 1.5, 0.4)
        # The formula of EcapaEmbedder.embed.
        want = max(1, int(np.ceil(max(n_samples - 24000, 0) / 6400)) + 1)
        assert n == want and len(starts) == len(centers) == n
        assert np.allclose(centers, (np.arange(n) * 6400 + 12000) / 16000)
        assert starts[-1] + 24000 >= n_samples


def test_wespeaker_frames():
    assert embed.wespeaker_frames(1.5, 0.4) == (148, 40)
    assert embed.wespeaker_frames(2.0, 0.5) == (198, 50)


def test_make_embedder_knows_wespeaker(monkeypatch):
    calls = []

    class Fake:
        def __init__(self, device, savedir):
            calls.append((device, savedir))

    monkeypatch.setattr(embed, "WeSpeakerEmbedder", Fake)
    embed.make_embedder("wespeaker", device="cpu", cache_dir="/tmp/m")
    assert calls == [("cpu", "/tmp/m/wespeaker")]
    assert embed.WeSpeakerEmbedder is Fake


def test_wespeaker_embeddings_equal_the_embeddings_of_each_window():
    torch = pytest.importorskip("torch")
    pytest.importorskip("torchaudio")
    from diar import wespeaker_resnet as w

    torch.manual_seed(0)
    model = w.ResNet34().eval()
    e = embed.WeSpeakerEmbedder(device="cpu", model=model, batch_size=7)
    wav = np.random.default_rng(1).normal(0, 0.1, 16000 * 9 + 123).astype(np.float32)
    emb, centers = e.embed(wav)
    n, _, want = embed.window_grid(len(wav), 1.5, 0.4)
    assert emb.shape == (n, 256) and np.allclose(centers, want)
    assert np.allclose(np.linalg.norm(emb, axis=1), 1.0, atol=1e-5)
    padded = np.pad(wav, (0, (n - 1) * 6400 + 24000 - len(wav)))
    for i in (0, 4, n - 1):
        f = w.fbank(torch.from_numpy(padded[i * 6400:i * 6400 + 24000]))
        with torch.no_grad():
            d = model((f - f.mean(0)).unsqueeze(0))[0].numpy()
        assert float(d @ emb[i]) / np.linalg.norm(d) == pytest.approx(1.0, abs=1e-4)


def test_wespeaker_state_dict_names_match_the_toolkit():
    torch = pytest.importorskip("torch")
    from diar import wespeaker_resnet as w

    keys = set(w.ResNet34().state_dict())
    assert {"conv1.weight", "bn1.running_var", "layer1.0.conv1.weight",
            "layer2.0.shortcut.0.weight", "layer4.2.bn2.num_batches_tracked",
            "seg_1.weight", "seg_1.bias"} <= keys
    assert len(keys) == 218       # avg_model has 219 entries: these and projection.weight
    assert tuple(w.ResNet34().seg_1.weight.shape) == (256, 5120)
    del torch
