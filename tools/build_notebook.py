"""Build kaggle/run_all.ipynb from the files in src/diar and requirements.txt.

The notebook must be one self-contained file that you can upload to Kaggle.
So it carries a copy of the package: one ``%%writefile`` cell per module.
Edit the code in src/diar, then run:

    python3 tools/build_notebook.py

tests/test_notebook.py checks that the notebook copy matches src/diar.
"""

import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES = ["__init__.py", "timing.py", "cluster.py", "knn_gated.py", "score.py", "wespeaker_resnet.py",
           "data.py", "embed.py", "pipeline.py", "experiment.py", "report.py"]


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text, collapsed=False):
    meta = {"jupyter": {"source_hidden": True}} if collapsed else {}
    return {"cell_type": "code", "execution_count": None, "metadata": meta,
            "outputs": [], "source": text.strip("\n").splitlines(True)}


INTRO = """
# Streaming speaker diarization: clustering benchmark (Kaggle run)

This notebook does the complete run:

1. installs pinned packages,
2. downloads VoxConverse dev/test and AMI dev/test (headset mix) from the open
   Hugging Face copies, and the official reference RTTMs,
3. extracts Resemblyzer d-vectors and SpeechBrain ECAPA embeddings on the GPU
   (fixed window, 0.4 s hop) and caches them,
4. runs all clusterers (B1 AHC, B2 spectral, B3 naive online, B4 multi-stage,
   P1 kNN-gated multi-stage; with `RUN_V3`: P4 kNN-gated AHC, B5 streaming AHC,
   P5 fixed schedule, and the derived sets with a larger hop),
5. scores them with dscore,
6. writes `results/` and `results.zip`.

**Before you start:** in the notebook settings, select a GPU accelerator and turn
**Internet** on. Optional: add a Kaggle secret named `HF_TOKEN` with a Hugging Face
read token (**Add-ons** > **Secrets**) for higher download rate limits. The Kaggle API
(`kaggle kernels push`) cannot attach a secret, so start a version that must use the
token from the notebook editor (**Save Version** > **Save & Run All (Commit)**). Cell 5
prints why no token was found. `QUICK = True` is a pipeline check of about 15 minutes;
`QUICK = False` is the full run. Every step caches its output, so you can run the
notebook again and it continues where it stopped (cell 4). See README.md for details.

The code cells in section 2 are generated from the repository (`src/diar`) by
`tools/build_notebook.py`. Edit the repository, not these cells.
"""

SETTINGS = '''
# 1. Settings. Edit these values, then select "Run All".
import os
import time

START = time.time()

QUICK = False              # True: 3 files per split, first 5 minutes of each file.
                           # False: the full run (all files).
EMBEDDINGS = ["resemblyzer", "ecapa"]
DATASETS = ["voxconverse", "ami"]
TIME_BUDGET_HOURS = 11.0   # Kaggle stops a session after 12 hours. No new work starts after this.
N_WORKERS = os.cpu_count() or 4   # parallel clustering processes (one CPU thread each)
PIN_TORCH = True           # install torch/torchaudio 2.9.1 as the paper plan says
RTTM_MERGE_GAP = 0.0       # merge turns of one speaker with a gap <= this (s); 0.0 = touching only
MAX_FAILURE_SHARE = 0.05   # the run fails at the end if more than 5% of the jobs failed
REQUIRE_HF_TOKEN = False   # True: stop in cell 5 if no Hugging Face token is found
SCORE_RESERVE_MIN = 20 if QUICK else 90   # no new cluster jobs in the last minutes: scoring time
# Run v3 (docs/framing.md, section 8): attach ONLY the output of version 11 (full-v2c).
# Hop-1 sets (EMBEDDINGS): P4 and P5 only. Derived sets (<model>_h4, <model>_h8, built in
# cell 6b from the cached embeddings): B1, B3, B4, P1, P3, P4, P5 and B5. No B2, no P2.
RUN_V3 = True
HOP_FACTORS = (4, 8)       # derived sets: hop 0.4 s x 4 = 1.6 s and 0.4 s x 8 = 3.2 s
ENABLE_P2 = False          # P2 (contingency method, docs/framing.md). Not part of v3.
ENABLE_P3 = True           # P3: ablation (no vote). With RUN_V3, P3 runs for the derived sets,
                           # and the cached hop-1 P3 of version 11 is scored again (E5).
P2_TAUS = (0.0, 0.3, 0.5, 0.8)   # P2 vote thresholds (None: the P1 grid). Short grid: time.
EXTRAS_ONLY = False        # full-v2b/c: True ran P3 only. Not used with RUN_V3.
# E3b and E6 (docs/framing.md, 8.6; docs/v3-plan.md, section 6). The values below are those
# of S2 (the first v3 CPU run). README.md, "v3 sessions S1 and S3", gives the values of S1
# (GPU: WeSpeaker embeddings only) and S3 (CPU: WeSpeaker full flow and P6).
NEW_EMBEDDINGS = []        # models that this session computes (not in the preflight count)
EMBED_ONLY = False         # True: stop after the embeddings and the derived sets (S1)
V3_FULL_SETS = []          # hop-1 sets with the full flow in RUN_V3 (S3: ["wespeaker"])
ENABLE_P6 = False          # P6 fixed timers (60, 120, 300 s), both back ends, every set (S3)
PACK_CACHE = True          # write the cache as one diar-cache.tar at the end (Kaggle file limit)
P3_LOW_MARGINS = ()        # S3: (-0.15, -0.1, -0.05) extends the P3 grid below the B3 threshold

QUICK_FILES = 3
QUICK_SECONDS = 300.0

ON_KAGGLE = os.path.isdir("/kaggle/working")
WORK = "/kaggle/working" if ON_KAGGLE else os.path.abspath("work")
DATA_DIR = "/tmp/diar-data"        # parquet shards: temporary, deleted after use
MODEL_DIR = "/tmp/diar-models"     # pretrained ECAPA files
CACHE = os.path.join(WORK, "diar-cache", "quick" if QUICK else "full")
REFS = os.path.join(WORK, "diar-cache", "refs")
RESULTS = os.path.join(WORK, "results")
CODE = os.path.join(WORK, "diar_src")
DEADLINE = START + TIME_BUDGET_HOURS * 3600

# One BLAS/OpenMP thread per process, so that CPU times measure one core.
# The worker processes inherit these variables.
for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
            "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[var] = "1"
os.makedirs(os.path.join(CODE, "diar"), exist_ok=True)
print("work:", WORK, "| cache:", CACHE, "| workers:", N_WORKERS)
'''

CODE_MD = """
## 2. Code

These cells write the Python package `diar` and `requirements.txt` into `diar_src/`.
They are a copy of the repository files. Do not edit them here.
"""

INSTALL = '''
# 3. Install pinned packages (see requirements.txt for the order).
import subprocess
import sys
from importlib import metadata

TORCH_VERSION = "2.9.1"
TORCHVISION_VERSION = "0.24.1"   # the torchvision release for torch 2.9.1
TORCH_INDEX = "https://download.pytorch.org/whl/cu126"   # has wheels for Python 3.10 to 3.13


def pip_install(*args):
    print("pip install", " ".join(args))
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *args], check=True)


def installed(pkg):
    try:
        return metadata.version(pkg)
    except metadata.PackageNotFoundError:
        return None


# The Kaggle image has a newer torch with a matching torchvision. If torch changes
# and torchvision does not, pip reports a conflict ("torchvision ... requires
# torch==..."). So torchvision is pinned to the matching release when it is installed.
torch_pkgs = [f"torch=={TORCH_VERSION}", f"torchaudio=={TORCH_VERSION}"]
if installed("torchvision"):
    torch_pkgs.append(f"torchvision=={TORCHVISION_VERSION}")
if PIN_TORCH and not (str(installed("torch")).startswith(TORCH_VERSION)
                      and str(installed("torchaudio")).startswith(TORCH_VERSION)
                      and str(installed("torchvision") or TORCHVISION_VERSION)
                      .startswith(TORCHVISION_VERSION)):
    pip_install(*torch_pkgs, "--index-url", TORCH_INDEX)
pip_install("webrtcvad-wheels==2.0.14.post1")
pip_install("--no-deps", "Resemblyzer==0.1.4")
pip_install("-r", os.path.join(CODE, "requirements.txt"))

sys.path.insert(0, CODE)
import torch

GPU = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
print("python", sys.version.split()[0], "| torch", torch.__version__, "| GPU:", GPU)
'''

RESUME = '''
# 4. Optional: continue an earlier run.
# Add the output of an earlier version of this notebook as input
# ("Add Input" > "Your Work" > "Notebook output"). For v3, attach ONLY version 11
# (the full-v2c output). This cell copies its cache: embeddings, system RTTMs,
# statistics, scores and the reference files. Kaggle inputs are read-only and lose the
# executable bit, so the copy is made writable and the dscore programs get mode 0o755.
# The next cells then skip all work that is in the cache: with all embeddings cached,
# cell 6 downloads nothing and loads no model, and cell 7 starts the sweep at once.
# RTTMs that an older version of the code wrote are repaired before scoring.
import glob
import shutil

from diar import data

earlier = data.restore_caches(data.find_caches("/kaggle/input"), os.path.join(WORK, "diar-cache"),
                              archives=data.find_cache_archives("/kaggle/input"))
if not earlier:
    print("no earlier cache found under /kaggle/input: starting a new run")
n_emb = len(glob.glob(os.path.join(CACHE, "emb", "*", "*", "*.npz")))
print(f"cache {CACHE}: {n_emb} embedding files")
'''

REFS_CELL = '''
# 5. Reference RTTMs (VoxConverse v0.3, BUT AMI setup) and the dscore scorer, at pinned
# commits, then the preflight. Also use the Hugging Face token, if the HF_TOKEN variable or
# Kaggle secret exists.
# dscore: a fresh download if the network allows it, else the restored copy; its programs
# get mode 0o755, and run_dscore starts md-eval-22.pl with perl, so a lost executable bit
# cannot break scoring (full-v2, version 8: PermissionError on every dscore call).
# The preflight (a few seconds) scores small files end to end with dscore and checks the
# number of cached embeddings. It stops the run here if something is wrong.
from diar import experiment

data.setup_hf_auth(require=REQUIRE_HF_TOKEN)  # prints whether a token is in use and why, never the token
for name in ("voxconverse", "ami"):
    print(name, "->", data.fetch_github_archive(name, REFS))
DSCORE = data.fetch_dscore(REFS)
print("dscore ->", DSCORE)
# The models in NEW_EMBEDDINGS are computed in this session (cell 6), so the preflight
# counts only the others. Cell 6 checks the count of all models after the extraction.
CACHED_EMBEDDINGS = [e for e in EMBEDDINGS if e not in NEW_EMBEDDINGS]
expected_emb = experiment.expected_embedding_count(
    REFS, CACHED_EMBEDDINGS, DATASETS, max_files=QUICK_FILES if QUICK else None)
print(f"a complete cache has {expected_emb} embedding files of {', '.join(CACHED_EMBEDDINGS)}")
experiment.preflight(DSCORE, REFS, CACHE, CACHED_EMBEDDINGS, DATASETS,
                     expected_embeddings=expected_emb if earlier else None,
                     max_seconds=QUICK_SECONDS if QUICK else None)
print(f"preflight OK, elapsed {(time.time() - START) / 60:.1f} min")
from diar.report import cpu_model
print("CPU model:", cpu_model(), "| CPUs:", os.cpu_count())
'''

EMBED_CELL = '''
# 6. Audio -> embeddings on the GPU (cached as .npz; files that exist are skipped).
# A model loads only when a file needs it, so a run with a complete cache loads none.
from diar import pipeline
from diar.embed import LazyEmbedder

device = "cuda" if torch.cuda.is_available() else "cpu"
if device == "cpu":
    print("WARNING: no GPU. Embedding extraction will be slow. "
          "Select a GPU accelerator in the notebook settings.")
embedders = {name: LazyEmbedder(name, device=device, cache_dir=MODEL_DIR) for name in EMBEDDINGS}
for ds in DATASETS:
    for split in ("dev", "test"):
        files = pipeline.embed_split(
            ds, split, embedders, CACHE, REFS, DATA_DIR,
            max_files=QUICK_FILES if QUICK else None,
            max_seconds=QUICK_SECONDS if QUICK else None,
            deadline=DEADLINE - 2 * 3600)  # leave time for clustering
        print(f"{ds}/{split}: {len(files)} files mapped")
        failed_shards = data.load_json(os.path.join(
            CACHE, "mapping", f"{ds}_{split}.json"), {}).get("shards_failed", [])
        if failed_shards:
            print(f"WARNING {ds}/{split}: {len(failed_shards)} shards not downloaded: "
                  f"{failed_shards}. Continue the run in a new version (README.md).")
del embedders
if torch.cuda.is_available():
    torch.cuda.empty_cache()
if NEW_EMBEDDINGS:
    # No silent gap: every model must now have one file per reference file.
    want = experiment.expected_embedding_count(
        REFS, EMBEDDINGS, DATASETS, max_files=QUICK_FILES if QUICK else None)
    have = experiment.count_embeddings(CACHE, EMBEDDINGS)
    print(f"embedding files of {', '.join(EMBEDDINGS)}: {have} of {want}")
    if have != want:
        raise experiment.PreflightError(
            f"{have} of {want} embedding files after cell 6 (NEW_EMBEDDINGS = "
            f"{NEW_EMBEDDINGS}). Continue in a new version with the output of this one.")
print(f"elapsed {(time.time() - START) / 60:.1f} min")
'''

DERIVE_CELL = '''
# 6b. v3: derived embedding sets (docs/framing.md, section 8). For each hop factor f, the
# mean of each group of f consecutive cached embeddings (L2-normalized), on a fixed grid of
# the base hop; only the embeddings that the oracle VAD keeps are members. Each derived
# embedding labels the span of its group. No audio and no GPU. Files that exist are skipped.
DERIVED = []
if RUN_V3:
    for name in EMBEDDINGS:
        for f in HOP_FACTORS:
            for ds in DATASETS:
                for split in ("dev", "test"):
                    pipeline.derive_split(CACHE, REFS, name, f, ds, split,
                                          max_seconds=QUICK_SECONDS if QUICK else None)
            DERIVED.append(pipeline.derived_name(name, f))
print("derived sets:", ", ".join(DERIVED) or "none (RUN_V3 = False)")
print(f"elapsed {(time.time() - START) / 60:.1f} min")
'''

SWEEP_CELL = '''
# 7. Dev sweep: AHC (B1) and naive online (B3) thresholds, selected on dev only.
# A failed job (clustering or dscore) is logged and recorded; the run continues.
# With RUN_V3, the derived sets are checked first (one file for each base file), and
# their thresholds are selected again on dev. The hop-1 sweeps come from the cache.
from diar import experiment

failures = experiment.Failures()
settings = experiment.Settings(
    root=CACHE, refs_root=REFS, dscore_dir=DSCORE,
    embeddings=tuple(EMBEDDINGS) + tuple(DERIVED), datasets=tuple(DATASETS),
    max_seconds=QUICK_SECONDS if QUICK else None,
    stream_dev_files={} if QUICK else {"voxconverse": 40, "ami": 6},
    n_workers=N_WORKERS,
    rttm_merge_gap=RTTM_MERGE_GAP,
    max_failure_share=MAX_FAILURE_SHARE,
    enable_p2=ENABLE_P2, enable_p3=ENABLE_P3, extras_only=EXTRAS_ONLY, p2_taus=P2_TAUS,
    run_v3=RUN_V3, v3_full_sets=tuple(V3_FULL_SETS), enable_p6=ENABLE_P6,
    p3_low_margins=tuple(P3_LOW_MARGINS),
    deadline=DEADLINE - SCORE_RESERVE_MIN * 60)  # leave time for scoring and the report
if RUN_V3:
    experiment.check_derived(settings)
if EMBED_ONLY:
    print("EMBED_ONLY: no clustering, no scoring in this session (cells 7 to 10)")
else:
    selection = experiment.run_dev_sweep(settings, failures=failures)
print(f"elapsed {(time.time() - START) / 60:.1f} min")
'''

MAIN_CELL = '''
# 8. Main runs, in this order: B4 on the dev subset (one run per eigen-gap type) and its
# selection; P1 on the dev subset (every vote threshold) and its selection; B1, B2, B3 on
# test; B4 and P1 on test with the dev-selected settings.
# With ENABLE_P2 / ENABLE_P3: then P2 / P3 on the dev subset, and on test with the
# dev-selected threshold. EXTRAS_ONLY = True skips the main methods.
# With RUN_V3 (experiment.run_v3), the stages are instead, most important first:
# derived sets B4 dev, P1 and P4 dev, B1/B3 test, B4/P1/P4/B5 test, P5 test, P3; then the
# hop-1 sets P4 and P1 dev (P1 gives the P5 period), P4 and P5 test. Each stage prints
# a CPU-hour estimate when it starts. With ENABLE_P6, the P6 timers run after P5.
if not EMBED_ONLY:
    experiment.run_main(settings, selection, failures=failures)
print(f"elapsed {(time.time() - START) / 60:.1f} min")
'''

SCORE_CELL = '''
# 9. Scoring with dscore (final and causal labels; collar 0.25 s, and 0 s for AMI).
# Only the configurations of the current settings are scored: old configurations in a
# continued cache (for example B2, B4 and P1 of full-v1) stay out of the results.
scores = experiment.score_all(settings, failures=failures, selection=selection)
print(f"elapsed {(time.time() - START) / 60:.1f} min")
'''

REPORT_CELL = '''
# 10. Write results/ and results.zip. Download results.zip from the output panel.
# Then print the failure summary. The cell fails if more than MAX_FAILURE_SHARE of the jobs failed.
from IPython.display import Markdown, display

from diar import report

mapping = {}
for path in sorted(glob.glob(os.path.join(CACHE, "mapping", "*.json"))):
    files = data.load_json(path)["files"]
    mapping[os.path.basename(path)[:-5]] = {
        "n_files": len(files),
        "mapped_by_name": sum(v["how"] == "name" for v in files.values()),
        "mapped_by_signature": sum(v["how"] == "signature" for v in files.values()),
        "duration_problems": sorted(k for k, v in files.items() if not v["duration_ok"]),
        "shards_failed": data.load_json(path).get("shards_failed", []),
    }
extra = {"elapsed_hours": (time.time() - START) / 3600, "gpu": GPU, "file_mapping": mapping}
report.write_results(RESULTS, scores, settings.to_dict(), selection, CACHE, QUICK, extra,
                     failures=failures)
shutil.make_archive(os.path.join(WORK, "results"), "zip", RESULTS)
print("wrote", RESULTS, "and", os.path.join(WORK, "results.zip"))
with open(os.path.join(RESULTS, "summary.md")) as f:
    display(Markdown(f.read()))
'''

PACK_CELL = '''
# 11. Pack the cache, then check the failures. This cell runs in every mode (also with
# EMBED_ONLY): one tar file instead of about 125,000 files, so Kaggle mounts the output
# of this version as files and the next version can restore the cache from it.
if PACK_CACHE and ON_KAGGLE:
    data.pack_cache(os.path.join(WORK, "diar-cache"), os.path.join(WORK, "diar-cache.tar"))
failures.check(settings.max_failure_share)
'''


def embed_only_guard(text):
    """The cell code under ``if not EMBED_ONLY:`` (the comment lines at the top stay)."""
    lines = text.strip("\n").splitlines()
    head = []
    while lines and lines[0].startswith("#"):
        head.append(lines.pop(0))
    body = ["    " + line if line else line for line in lines]
    return "\n".join(head + ["if EMBED_ONLY:", '    print("EMBED_ONLY: cell skipped")',
                             "else:"] + body) + "\n"


def build():
    cells = [md(INTRO), code(SETTINGS), md(CODE_MD)]
    with open(os.path.join(REPO, "requirements.txt")) as f:
        cells.append(code("%%writefile {CODE}/requirements.txt\n" + f.read(), collapsed=True))
    for name in MODULES:
        with open(os.path.join(REPO, "src", "diar", name)) as f:
            cells.append(code(f"%%writefile {{CODE}}/diar/{name}\n" + f.read(), collapsed=True))
    cells += [md("## 3. Run"), code(INSTALL), code(RESUME), code(REFS_CELL), code(EMBED_CELL),
              code(DERIVE_CELL), code(SWEEP_CELL), code(MAIN_CELL), code(embed_only_guard(SCORE_CELL)),
              code(embed_only_guard(REPORT_CELL)), code(PACK_CELL)]
    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    for i, cell in enumerate(nb["cells"]):
        cell["id"] = f"cell-{i:02d}"
    out = os.path.join(REPO, "kaggle", "run_all.ipynb")
    with open(out, "w") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("wrote", out)


if __name__ == "__main__":
    build()
