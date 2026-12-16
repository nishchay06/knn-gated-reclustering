# When to Re-cluster: kNN-Gated Re-clustering for Streaming Speaker Diarization

[![Tests](https://github.com/nishchay06/knn-gated-reclustering/actions/workflows/tests.yml/badge.svg)](https://github.com/nishchay06/knn-gated-reclustering/actions/workflows/tests.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)
![Python 3.10 to 3.13](https://img.shields.io/badge/python-3.10%20to%203.13-blue.svg)

This repository contains the code and the final results of the paper "When to
Re-cluster: kNN-Gated Re-clustering for Streaming Speaker Diarization".

A streaming speaker diarization system must give a speaker label to each new
speaker embedding. It can re-cluster all recent embeddings at every step, but
each re-cluster costs much CPU time. The kNN gate gives most new embeddings a
label with a cheap vote over the recent labelled embeddings. It starts the
expensive clusterer only when the vote is not confident.

## Result

- In the 12 test settings (3 embeddings, 2 hops, VoxConverse and AMI),
  kNN-gated AHC **outperforms AHC at every step in 8 settings and matches it
  in the other 4**. It does not lose in any setting.
- It re-clusters on only **5 to 17%** of the embeddings. Its clustering CPU
  time per embedding is **6 to 22 times lower**.

"Outperforms": the 95% confidence interval of the per-file paired difference
in DER is below 0. "Matches": its upper bound is at most +0.5 DER points.

<p align="center">
  <img src="docs/fig_tradeoff.png" width="480"
       alt="Causal DER against clustering CPU time per embedding for six settings. kNN-gated AHC (star) has the DER of AHC at every step (diamond) or lower, at much less CPU time.">
</p>

The figure shows the causal DER against the clustering CPU time per embedding
(log scale) in the three main settings. Lower and to the left is better. The
star (kNN-gated AHC) is at or below the DER of the green diamond (AHC at
every step), with much less CPU time.

The main settings (Table 1 of the paper):

| Setting | Online centroid | AHC at every step | kNN-gated AHC | Offline AHC | CPU, AHC at every step | CPU, kNN-gated AHC | Re-cluster rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| WeSpeaker 1.6 s, VoxConverse | 5.16 | 5.60 | 5.42 | 5.53 | 17.1 ms | 2.07 ms | 14% |
| WeSpeaker 1.6 s, AMI | 18.17 | 14.24 | 13.68† | 14.36 | 32.4 ms | 1.48 ms | 5% |
| ECAPA 3.2 s, VoxConverse | 6.62 | 6.80 | 6.72 | 6.66 | 5.26 ms | 0.75 ms | 15% |
| ECAPA 3.2 s, AMI | 16.43 | 15.10 | 14.34† | 15.18 | 15.6 ms | 1.07 ms | 7% |
| Resemblyzer 1.6 s, VoxConverse | 13.95 | 11.87 | 10.79† | 10.58 | 18.0 ms | 2.44 ms | 15% |
| Resemblyzer 1.6 s, AMI | 31.91 | 28.49 | 27.93 | 26.36 | 33.5 ms | 5.60 ms | 17% |

The DER columns give the causal DER in % (the labels as first emitted),
pooled over the test files, with a collar of 0.25 s, overlapped speech scored
and oracle voice activity detection. CPU is the clustering CPU time per
embedding on one thread, without the embedding extraction. Online centroid
clustering costs only 0.05 to 0.06 ms per embedding. Offline AHC sees the
whole recording: it is a reference, not a streaming system. †: outperforms
AHC at every step. All settings were selected on the dev sets.
`tools/paper_tables.py` makes the table and the figure from the results in
this repository.

## How the gate works

For each new embedding x<sub>t</sub>:

1. Find the k = 10 most similar items (cosine similarity) among the 600 most
   recent labelled embeddings (the memory).
2. Each neighbour votes for its label with the weight max(similarity, 0).
   Let y be the winning label and c its share of the vote (the confidence).
   Let s be the mean similarity between x<sub>t</sub> and the memory items
   with label y.
3. If c ≥ τ and s ≥ 1 − t, emit y. This step is cheap: no re-clustering.
4. If not, run one full step of the clusterer. In kNN-gated AHC, this is
   average-linkage AHC with the distance threshold t on the 600 most recent
   embeddings. The full step can correct earlier labels in the memory. The
   labels that were already emitted do not change.

The first k steps always re-cluster. t is the dev-selected threshold of
offline AHC, and the vote threshold τ is selected on dev. The gate does not
depend on the clusterer: kNN-gated MS puts the same gate in front of the
multi-stage clusterer of Wang et al. 2022. `src/diar/knn_gated.py` has the
full description.

## Use the gate on your own embeddings

The gate with the AHC back end needs only numpy, scipy and scikit-learn. Run
from the repository root with `PYTHONPATH=src`:

```python
import numpy as np
from diar.knn_gated import run_knn_gated

X = X / np.linalg.norm(X, axis=1, keepdims=True)  # (n, d) embeddings, in arrival order
t = 0.5                                           # the AHC distance threshold (cosine)
res = run_knn_gated(X, backend="ahc", ahc_threshold=t, history=600,
                    k=10, threshold=0.8, min_similarity=1 - t, window=600)

res.causal        # the label of each embedding when it arrived
res.final         # the labels at the end of the stream
res.n_reclusters  # the number of full AHC steps
res.step_cpu_ms   # the CPU time of each step
```

Select `t` and `threshold` (τ) on your dev data.

## Rebuild the tables of the paper

The repository contains the merged results of the paper. You do not need a
GPU, a download or a Kaggle run to rebuild the tables and the figure.

1. Install numpy, scipy and matplotlib:

   ```bash
   python3 -m pip install numpy scipy matplotlib
   ```

2. Run `tools/paper_tables.py` from the repository root:

   ```bash
   python3 tools/paper_tables.py kaggle/runs/v3-merged/results \
       kaggle/runs/v3-merged/analysis --out generated
   ```

The script writes these files into `generated/`:

| File | Content |
|---|---|
| `table1_v5.tex` | Table 1: the causal DER, the re-cluster rate and the CPU time per embedding of the main settings. |
| `table2_v5.tex` | Table 2: the paired differences of the main settings. |
| `fig_tradeoff_v5.pdf` | The figure: causal DER against CPU time per embedding. |
| `fig_tradeoff_v5.png` | The same figure as an image (`docs/fig_tradeoff.png` in this README). |
| `v5_numbers.md`, `key_stats.md`, `cost_stats.md` | The counts, ranges and paired statistics that the text quotes. |

The script also writes `table1_v3.tex` and `fig_tradeoff_v3.pdf` (an earlier
form of Table 1 and the figure). The script takes no number from the text: the
dev-selected configurations come from `stats.json`.

To make `kaggle/runs/v3-merged/analysis/` again from the results, run
`tools/analyze_results.py` (see "Merge the results" in
[`docs/REPRODUCE.md`](docs/REPRODUCE.md#merge-the-results)). It uses 10,000
bootstrap resamples with the seed 0.

## What the experiment measures

The code measures speaker clustering for streaming speaker diarization. It
compares the gated methods with online centroid clustering, multi-stage
clustering, fixed re-cluster schedules and agglomerative clustering (AHC) at
every step. It uses three pretrained speaker embeddings (Resemblyzer,
SpeechBrain ECAPA-TDNN and WeSpeaker ResNet34) and two public datasets
(VoxConverse and AMI). It reports the diarization error rate (DER) and the
clustering CPU time of each method. The voice activity detection is "oracle":
the speech regions come from the reference files, so the comparison isolates
the clustering step.

## Methods

| ID | Method in the paper | Code |
|---|---|---|
| B1 | Offline AHC (cosine distance, average linkage) | `diar/cluster.py` |
| B3 | Online centroid | `diar/cluster.py` |
| B4 | Multi-stage (MS) clustering of Wang et al. 2022 | `diar/cluster.py`, `spectralcluster` |
| B5 | AHC at every step on the most recent 600 embeddings | `diar/knn_gated.py` |
| P1 | kNN-gated MS | `diar/knn_gated.py` |
| P3 | Ablation: P1 without the vote | `diar/knn_gated.py` |
| P4 | kNN-gated AHC (the proposed method) | `diar/knn_gated.py` |
| P5 | Fixed schedule (MS): one full step on every n-th embedding | `diar/knn_gated.py` |
| P6 | Fixed timers (60 s, 120 s and 300 s of speech) | `diar/knn_gated.py` |

The code also has B2 (offline spectral clustering) and P2. The paper does not
use them.

## Repository layout

| Path | Content |
|---|---|
| `src/diar/` | The Python package: data, embeddings, clusterers, the kNN gate, scoring and reports. |
| `kaggle/run_all.ipynb` | The Kaggle notebook. `tools/build_notebook.py` generates it from `src/diar/`. |
| `tools/build_notebook.py` | Builds the notebook. |
| `tools/merge_results.py` | Merges the results of two runs. |
| `tools/analyze_results.py` | Makes the tables, the paired statistics, the figures and a rule-based verdict. |
| `tools/paper_tables.py` | Makes the tables, the figure and the numbers of the paper. |
| `tools/overlap_floor.py` | Calculates the overlapped speech and the DER floor of a one-label system from reference RTTM files. |
| `tools/make_synthetic_results.py`, `tools/synthetic_deflicker_audit.py` | Synthetic data for the tests. |
| `tests/` | The unit tests. |
| `kaggle/runs/v3-merged/results/` | The final results of the paper (`results.json`, `per_file.csv`). |
| `kaggle/runs/v3-merged/analysis/` | The output of `tools/analyze_results.py` for these results. |
| `kaggle/runs/quick-v5/results/`, `kaggle/runs/quick-v1/bad-rttms/` | Small outputs of two QUICK runs. The tests use them. They are not results. |
| `docs/REPRODUCE.md` | How to run the full experiment on Kaggle. |
| `docs/framing.md`, `docs/v3-plan.md` | The decision rules and the plan of the experiments. |
| `docs/fig_tradeoff.png` | The figure of this README. |

The repository contains no audio, no model weights and no reference files.
The notebook downloads them (see `THIRD_PARTY_NOTICES.md`).

## Reproduce the full experiment

The complete run uses the Kaggle notebook `kaggle/run_all.ipynb`. The GPU is
necessary only for the embedding step. The clustering uses the CPU. A QUICK
run checks the pipeline in about 15 minutes. The full experiment needs
several Kaggle sessions, and each session continues from the cache of the
last one. [`docs/REPRODUCE.md`](docs/REPRODUCE.md) gives the steps, the
settings of each session and the commands that merge the results.

## Decision rules

`docs/framing.md` holds the decision rules of the experiments, and
`docs/v3-plan.md` holds the plan of the v3 experiments. The rules were
written before the test runs that they govern.

## Run the tests

The tests use synthetic embeddings and the small QUICK outputs in
`kaggle/runs/`. They need no audio, no GPU and no PyTorch. GitHub Actions runs
them on Python 3.10 and 3.13 for each push.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -m pytest -q tests
```

Some tests need more tools. Without them, pytest skips these tests:

- `spectralcluster` (in `requirements-test.txt`) for the B2, B4 and P1 tests.
- dscore for the end-to-end tests. Clone <https://github.com/nryant/dscore>.
  Then set `DSCORE_DIR` to the clone. `requirements-test.txt` contains the
  packages that dscore needs (`intervaltree` and `tabulate`).
- `perl` for the dscore scorer.
- PyTorch for the two WeSpeaker model tests.

## Change the code

1. Edit the files in `src/diar/`.
2. Run the tests.
3. Rebuild the notebook: `python3 tools/build_notebook.py`.

The notebook carries a copy of `src/diar/` in `%%writefile` cells, so you can
upload one file to Kaggle. `tests/test_notebook.py` fails if the copy is out
of date.

## Citation

```bibtex
@misc{mago_when_to_recluster,
  title  = {When to Re-cluster: {kNN}-Gated Re-clustering for Streaming
            Speaker Diarization},
  author = {Mago, Nishchay and Goyal, Ramansh and Dhaka, Siddharth and
            Maheshkar, Vikas},
  note   = {Submitted}
}
```

arXiv: TBD

`CITATION.cff` has the same information. GitHub shows it as "Cite this
repository".

## Licence

The code of this repository has the MIT licence. See `LICENSE`.
`src/diar/wespeaker_resnet.py` contains code of the WeSpeaker toolkit under the
Apache License 2.0. The datasets, models and libraries keep their own
licences. See `THIRD_PARTY_NOTICES.md`.
