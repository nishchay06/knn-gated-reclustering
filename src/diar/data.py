"""Datasets: reference RTTMs from the official repositories, audio from Hugging Face.

Audio (CC BY 4.0), open Hugging Face copies made with the ``diarizers`` tool:
  * VoxConverse dev/test: ``diarizers-community/voxconverse``, splits dev, test.
  * AMI dev/test, headset mix: ``diarizers-community/ami``, config ``ihm``,
    splits validation, test. The audio file names are ``<meeting>.Mix-Headset.wav``.

References (we score only against these, never against the mirror labels):
  * VoxConverse v0.3: https://github.com/joonson/voxconverse (dev/, test/).
  * AMI "only_words" RTTMs and UEMs of the BUT setup:
    https://github.com/BUTSpeechFIT/AMI-diarization-setup (Landini et al. 2022).

Each mirror row keeps the original file name in ``audio.path`` (checked on
2026-11-27 for one shard of each dataset). We map rows to official IDs by
that name. If a name is missing or unknown, we fall back to a match by
total speech time and last-turn end time, and stop if the match is not
unique (paper plan, section 3.1, caution 2).
"""

import functools
import io
import json
import os
import random
import shutil
import stat
import tarfile
import zipfile
import time
import urllib.error
import urllib.request

import numpy as np

from .score import make_scripts_executable, read_rttm, reference_stats

SAMPLE_RATE = 16000

# Pinned commits and revisions (checked on 2026-11-27).
GITHUB_REPOS = {
    "voxconverse": ("joonson/voxconverse", "24bf60be297701cd7e4ef18550c6d390c1b87365"),
    "ami": ("BUTSpeechFIT/AMI-diarization-setup", "2509d8933721023fab4def2618aabd5c28eb82e9"),
    "dscore": ("nryant/dscore", "e02f949ac6592279300a2c33d03daf9e0c12fd27"),
}

HF_DATASETS = {
    "voxconverse": {
        "repo": "diarizers-community/voxconverse",
        "revision": "3acfa1b45ca4b7419aee999d67d94c617f9c9d47",
        "prefix": {"dev": "data/dev-", "test": "data/test-"},
    },
    "ami": {
        "repo": "diarizers-community/ami",
        "revision": "8cdaae2eaf968f3b000b6eb1204ab9b8db006ed0",
        "prefix": {"dev": "ihm/validation-", "test": "ihm/test-"},
    },
}


# ---------------------------------------------------------------------------
# Downloads: retries and Hugging Face authentication
# ---------------------------------------------------------------------------

RETRY_STATUS = {408, 425, 429, 500, 502, 503, 504}
RETRY_ERROR_NAMES = ("Timeout", "Connection", "ConnectError", "Transport", "RemoteProtocol",
                     "IncompleteRead", "ChunkedEncoding", "LocalEntryNotFound")


def http_status(exc):
    """The HTTP status code of a download error, or None."""
    status = getattr(getattr(exc, "response", None), "status_code", None)
    if status is None and isinstance(exc, urllib.error.HTTPError):
        status = exc.code
    return status


def retry_after_s(exc):
    """The Retry-After header of a download error in seconds, or None."""
    headers = getattr(getattr(exc, "response", None), "headers", None)
    if headers is None and isinstance(exc, urllib.error.HTTPError):
        headers = exc.headers
    try:
        return float(headers.get("Retry-After"))
    except (AttributeError, TypeError, ValueError):
        return None


def is_retryable(exc):
    """True for rate limits (HTTP 429), server errors and network errors.

    Errors such as 401, 403 and 404 (no access, file not found) are not
    retried, because the next attempt gives the same result.
    """
    status = http_status(exc)
    if status is not None:
        return status in RETRY_STATUS
    if isinstance(exc, (ConnectionError, TimeoutError, urllib.error.URLError)):
        return True
    names = [cls.__name__ for cls in type(exc).__mro__]
    return any(key in name for name in names for key in RETRY_ERROR_NAMES)


def with_retries(fn, attempts=6, base_delay=5.0, max_delay=300.0, what="download",
                 log=print, sleep=time.sleep):
    """Call ``fn()``. Retry with exponential backoff if the error is retryable.

    The delays are about 5, 10, 20, 40 and 80 s (with random jitter), or the
    Retry-After time of the server if that is longer, at most ``max_delay``.
    After the last attempt the error goes to the caller.
    """
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except Exception as e:
            if attempt == attempts or not is_retryable(e):
                raise
            delay = min(max_delay, base_delay * 2 ** (attempt - 1)) * random.uniform(0.75, 1.25)
            delay = min(max_delay, max(delay, retry_after_s(e) or 0.0))
            status = http_status(e)
            note = " (rate limit: the download pauses, then continues)" if status == 429 else ""
            log(f"{what}: {type(e).__name__}" + (f" (HTTP {status})" if status else "") +
                f"{note}; attempt {attempt} of {attempts}, next attempt in {delay:.0f} s")
            sleep(delay)


# Hugging Face downloads wait longer than the GitHub downloads. The rate limits
# of the Hub count requests in windows of 5 minutes, so a run that hits HTTP 429
# pauses for up to 10 minutes per attempt and then continues. hf_hub_download
# continues a partial file (".incomplete") instead of starting again.
HF_ATTEMPTS = 10
HF_MAX_DELAY_S = 600.0


def hf_token_info():
    """(token or None, explanation). The explanation never contains the token.

    Sources, in this order: the ``HF_TOKEN`` environment variable, then a
    Kaggle secret named ``HF_TOKEN`` (Add-ons > Secrets in the notebook
    editor). If there is no token, the explanation says why, so the log
    shows the cause.
    """
    token = os.environ.get("HF_TOKEN", "").strip()
    if token:
        return token, "token from the HF_TOKEN environment variable"
    run_type = os.environ.get("KAGGLE_KERNEL_RUN_TYPE")  # "Interactive" or "Batch" on Kaggle
    try:
        from kaggle_secrets import UserSecretsClient
    except Exception:
        return None, ("no HF_TOKEN environment variable, and this is not a Kaggle notebook "
                      "(no kaggle_secrets module)")
    try:
        token = (UserSecretsClient().get_secret("HF_TOKEN") or "").strip()
    except Exception as e:  # the secret does not exist or is not attached to this version
        where = f" (Kaggle run type: {run_type})" if run_type else ""
        return None, (f"the Kaggle secret HF_TOKEN is not available to this notebook version"
                      f"{where}; kaggle_secrets raised {type(e).__name__}. A version that "
                      "`kaggle kernels push` starts often has no secrets: the Kaggle API "
                      "has no field to attach them. Start the version in the notebook editor "
                      "with the secret attached (README.md, \"Hugging Face token\")")
    if not token:
        return None, "the Kaggle secret HF_TOKEN is attached but empty"
    return token, "token from the Kaggle secret HF_TOKEN"


@functools.lru_cache(maxsize=1)
def hf_token():
    """The Hugging Face token, or None for unauthenticated downloads.

    See ``hf_token_info`` for the sources. The token is never printed or
    written to a file.
    """
    return hf_token_info()[0]


def setup_hf_auth(log=print, require=False):
    """Use the Hugging Face token (if there is one) for all downloads of this process.

    A token from a Kaggle secret is put into the ``HF_TOKEN`` environment
    variable of this process, so that huggingface_hub uses it for every
    download (also for the ECAPA model). Logs whether a token is in use and,
    if not, why not. It never logs the token. With ``require=True``, a
    missing token raises RuntimeError, so that a run that must be
    authenticated stops in the first minutes. Returns True if the downloads
    are authenticated.
    """
    hf_token.cache_clear()
    token, why = hf_token_info()
    if token and not os.environ.get("HF_TOKEN"):
        os.environ["HF_TOKEN"] = token
    if token:
        log(f"Hugging Face: authenticated downloads ({why})")
        return True
    msg = f"Hugging Face: unauthenticated downloads, because {why}."
    if require:
        raise RuntimeError(msg + " REQUIRE_HF_TOKEN is True, so the run stops here.")
    log(msg + " The run continues; rate limits are lower, and a rate limit pauses the "
        "download (see README.md).")
    return False


# ---------------------------------------------------------------------------
# Reference repositories
# ---------------------------------------------------------------------------


def fetch_github_archive(name, dest_root, refresh=False, log=print):
    """Download and unpack a pinned GitHub repository archive.

    Returns the directory with the repository files. Without ``refresh``, a
    complete copy (with a ``.complete`` marker) is used as it is. With
    ``refresh``, the archive is downloaded again and replaces the copy; if
    the download fails and a complete copy exists, the copy is used and the
    log says so. The commit is pinned, so both copies have the same files.
    """
    repo, commit = GITHUB_REPOS[name]
    dest = os.path.join(dest_root, name)
    marker = os.path.join(dest, ".complete")
    have_copy = os.path.exists(marker)
    if have_copy and not refresh:
        return dest
    os.makedirs(dest_root, exist_ok=True)
    url = f"https://github.com/{repo}/archive/{commit}.tar.gz"
    archive = os.path.join(dest_root, f"{name}.tar.gz")
    tmp = dest + ".tmp"
    try:
        # With a copy to fall back to, do not wait minutes for a network that is off.
        with_retries(lambda: urllib.request.urlretrieve(url, archive),
                     attempts=2 if have_copy else 6, what=f"download {url}", log=log)
        shutil.rmtree(tmp, ignore_errors=True)
        with tarfile.open(archive) as tar:
            try:
                tar.extractall(tmp, filter="data")  # safe extraction (Python >= 3.10.12)
            except TypeError:
                tar.extractall(tmp)
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.exists(archive):
            os.remove(archive)
        if not have_copy:
            raise
        log(f"{name}: could not download a fresh copy ({type(e).__name__}: {e}); "
            f"using the copy in the cache, {dest}")
        return dest
    (top,) = os.listdir(tmp)  # GitHub archives have one top-level directory
    if os.path.exists(dest):
        shutil.rmtree(dest)
    os.replace(os.path.join(tmp, top), dest)
    os.rmdir(tmp)
    os.remove(archive)
    open(marker, "w").close()
    if refresh:
        log(f"{name}: fresh copy of {repo} at {commit[:12]}")
    return dest


def fetch_dscore(refs_root, log=print):
    """The dscore scorer: a fresh download if possible, else the copy in the cache.

    A fresh copy has the executable bits of the archive. A copy that cell 4
    restored from a Kaggle input has lost them, so every program under the
    dscore directory gets mode 0o755 in both cases (``make_scripts_executable``).
    ``score.run_dscore`` starts md-eval-22.pl with ``perl`` and so does not need
    the bit; the chmod is a second protection. Returns the dscore directory.
    """
    dest = fetch_github_archive("dscore", refs_root, refresh=True, log=log)
    changed = make_scripts_executable(dest)
    if changed:
        log(f"dscore: set mode 0o755 on {len(changed)} programs "
            f"({', '.join(os.path.relpath(p, dest) for p in changed)})")
    return dest


def find_caches(top="/kaggle/input", max_depth=5):
    """Every ``diar-cache`` directory under ``top`` (Kaggle inputs), at most ``max_depth`` deep."""
    found = []
    for path, dirs, _ in os.walk(top):
        if os.path.basename(path) == "diar-cache":
            found.append(path)
            dirs[:] = []
        elif path[len(top):].count(os.sep) >= max_depth:
            dirs[:] = []
    return sorted(found)


CACHE_ARCHIVES = ("_output_.zip", "diar-cache.tar")


def find_cache_archives(top="/kaggle/input", max_depth=6):
    """Every cache archive under ``top``: a Kaggle ``_output_.zip`` or a ``diar-cache.tar``.

    Kaggle mounts a notebook output with very many files as one
    ``_output_.zip`` instead of a directory (full-v3, version 12: about 125,000
    files). A run with ``PACK_CACHE`` writes its cache as ``diar-cache.tar``.
    """
    found = []
    for path, dirs, files in os.walk(top):
        found += [os.path.join(path, f) for f in files if f in CACHE_ARCHIVES]
        if path[len(top):].count(os.sep) >= max_depth:
            dirs[:] = []
    return sorted(found)


def _cache_member(name):
    """The part of an archive member path from its ``diar-cache`` component, or None.

    Members outside ``diar-cache``, absolute paths and paths with ``..`` give None.
    """
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    if name.startswith("/") or ".." in parts or "diar-cache" not in parts:
        return None
    return "/".join(parts[parts.index("diar-cache"):])


def extract_cache_archive(path, dest_root, log=print):
    """Extract the ``diar-cache`` part of an archive into ``dest_root``.

    Writes ``dest_root/diar-cache/...``. Other members (results, the notebook) are
    skipped. Returns the number of extracted files.
    """
    n = 0
    log(f"extracting the earlier cache from {path}")
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                rel = _cache_member(info.filename)
                if rel is None or info.is_dir():
                    continue
                target = os.path.join(dest_root, rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with z.open(info) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                n += 1
    else:
        with tarfile.open(path) as t:
            for m in t.getmembers():
                rel = _cache_member(m.name)
                if rel is None or not m.isfile():
                    continue
                target = os.path.join(dest_root, rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with t.extractfile(m) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                n += 1
    log(f"extracted {n} cache files from {os.path.basename(path)}")
    return n


def pack_cache(cache_dir, tar_path, log=print):
    """Write ``cache_dir`` (a ``diar-cache`` directory) as one tar file, then delete the directory.

    The Kaggle output then has few files, so Kaggle mounts it as files and not as one
    ``_output_.zip``. The directory is deleted only after the tar file is complete.
    """
    tmp = tar_path + ".part"
    with tarfile.open(tmp, "w") as t:
        t.add(cache_dir, arcname="diar-cache")
    os.replace(tmp, tar_path)
    shutil.rmtree(cache_dir)
    log(f"packed {cache_dir} into {tar_path} ({os.path.getsize(tar_path) / 1e9:.2f} GB)")
    return tar_path


def restore_caches(sources, dest, log=print, archives=()):
    """Copy earlier ``diar-cache`` directories (Kaggle inputs) into ``dest``.

    If ``sources`` is empty, the ``diar-cache`` part of each file in ``archives``
    (see ``find_cache_archives``) is extracted into the parent of ``dest``.
    Kaggle inputs are read-only and do not keep the executable bit. After the
    copy, every file and directory is writable by the user, and every program
    under ``dest/refs/dscore`` has mode 0o755. Returns ``sources``.
    """
    if len(sources) > 1:
        log(f"WARNING: {len(sources)} earlier caches are attached ({', '.join(sources)}). "
            "They are copied in this order, and a later one overwrites files of an earlier "
            "one. Attach only the output of the version that the README names.")
    for src in sources:
        log(f"copying earlier cache from {src}")
        shutil.copytree(src, dest, dirs_exist_ok=True)
    if not sources and archives:
        for arc in archives:
            extract_cache_archive(arc, os.path.dirname(dest), log=log)
        sources = list(archives)
    if sources:
        user_rw = stat.S_IRUSR | stat.S_IWUSR
        for path, dirs, files in os.walk(dest):
            for name, bits in [(d, user_rw | stat.S_IXUSR) for d in dirs] + \
                    [(f, user_rw) for f in files]:
                p = os.path.join(path, name)
                if not os.path.islink(p):
                    os.chmod(p, os.stat(p).st_mode | bits)
        dscore_dir = os.path.join(dest, "refs", "dscore")
        if os.path.isdir(dscore_dir):
            changed = make_scripts_executable(dscore_dir)
            log(f"restored dscore copy: set mode 0o755 on {len(changed)} programs")
    return sources


def reference_files(refs_root, dataset, split):
    """Return ({file_id: rttm_path}, {file_id: uem_path or None})."""
    if dataset == "voxconverse":
        rttm_dir = os.path.join(refs_root, "voxconverse", split)
        uem_dir = None
    elif dataset == "ami":
        base = os.path.join(refs_root, "ami")
        rttm_dir = os.path.join(base, "only_words", "rttms", split)
        uem_dir = os.path.join(base, "uems", split)
    else:
        raise ValueError(dataset)
    rttms = {f[:-5]: os.path.join(rttm_dir, f) for f in sorted(os.listdir(rttm_dir))
             if f.endswith(".rttm")}
    uems = {fid: (os.path.join(uem_dir, fid + ".uem") if uem_dir else None) for fid in rttms}
    return rttms, uems


# ---------------------------------------------------------------------------
# Hugging Face mirror
# ---------------------------------------------------------------------------


def hf_shards(dataset, split):
    """List the parquet shards of one split, in name order."""
    from huggingface_hub import HfApi

    info = HF_DATASETS[dataset]
    files = with_retries(lambda: HfApi().list_repo_files(
        info["repo"], repo_type="dataset", revision=info["revision"], token=hf_token()),
        attempts=HF_ATTEMPTS, max_delay=HF_MAX_DELAY_S, what=f"list {info['repo']}")
    prefix = info["prefix"][split]
    return sorted(f for f in files if f.startswith(prefix) and f.endswith(".parquet"))


def download_shard(dataset, filename, dest_root):
    """Download one parquet shard (skipped if it is already there)."""
    from huggingface_hub import hf_hub_download

    info = HF_DATASETS[dataset]
    return with_retries(lambda: hf_hub_download(
        info["repo"], filename, repo_type="dataset", revision=info["revision"],
        local_dir=os.path.join(dest_root, dataset), token=hf_token()),
        attempts=HF_ATTEMPTS, max_delay=HF_MAX_DELAY_S,
        what=f"download {info['repo']}/{filename}")


def iter_rows(parquet_path, with_audio=True):
    """Yield one dict per mirror row: name, audio bytes, mirror turn times."""
    import pyarrow.parquet as pq

    columns = ["audio", "timestamps_start", "timestamps_end"] if with_audio else \
        ["audio.path", "timestamps_start", "timestamps_end"]
    pf = pq.ParquetFile(parquet_path)
    row = 0
    for batch in pf.iter_batches(batch_size=1, columns=columns):
        rec = batch.to_pylist()[0]
        audio = rec["audio"] or {}
        yield {
            "row": row,
            "name": audio.get("path"),
            "bytes": audio.get("bytes"),
            "starts": rec["timestamps_start"] or [],
            "ends": rec["timestamps_end"] or [],
        }
        row += 1


def decode_audio(audio_bytes):
    """Decode an encoded audio file (bytes) to a float32 mono 16 kHz array."""
    import soundfile as sf

    wav, sr = sf.read(io.BytesIO(audio_bytes), dtype="float32", always_2d=True)
    wav = wav.mean(axis=1)
    if sr != SAMPLE_RATE:
        import librosa
        wav = librosa.resample(wav, orig_sr=sr, target_sr=SAMPLE_RATE)
    return np.ascontiguousarray(wav, dtype=np.float32)


# ---------------------------------------------------------------------------
# Mirror row -> official file ID
# ---------------------------------------------------------------------------


def official_id_from_name(name):
    """'EN2002a.Mix-Headset.wav' -> 'EN2002a'; 'abjxc.wav' -> 'abjxc'."""
    if not name:
        return None
    return os.path.basename(name).split(".")[0]


def reference_signatures(rttm_paths):
    """{file_id: (total speech s, last turn end s)} for the signature fallback."""
    sigs = {}
    for fid, path in rttm_paths.items():
        st = reference_stats(read_rttm(path))
        sigs[fid] = (st["speech_s"], st["last_end_s"])
    return sigs


def match_by_signature(starts, ends, signatures, tol=2.0):
    """Find the unique reference whose speech time and last end match the mirror turns.

    Returns the file ID, or raises ValueError if there is no unique match.
    """
    from .score import merge_intervals

    regions = merge_intervals(list(zip(starts, ends)))
    speech = sum(b - a for a, b in regions)
    last = max((b for _, b in regions), default=0.0)
    dist = {fid: abs(s - speech) + abs(e - last) for fid, (s, e) in signatures.items()}
    ranked = sorted(dist, key=dist.get)
    if not ranked or dist[ranked[0]] > tol or (len(ranked) > 1 and dist[ranked[1]] <= tol):
        raise ValueError(f"no unique reference match (speech={speech:.1f}s, last={last:.1f}s)")
    return ranked[0]


def map_row(row, rttm_paths, signatures):
    """Return (official_id, how) for one mirror row."""
    fid = official_id_from_name(row["name"])
    if fid in rttm_paths:
        return fid, "name"
    return match_by_signature(row["starts"], row["ends"], signatures), "signature"


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)
