# When to Re-cluster: kNN-Gated Re-clustering for Streaming Speaker Diarization

This repository contains the code and the final results of the paper "When to
Re-cluster: kNN-Gated Re-clustering for Streaming Speaker Diarization".

## What the code does

The code measures speaker clustering for streaming speaker diarization. A
streaming system must give a speaker label to each new speaker embedding. It
can also re-cluster all recent embeddings, but a re-cluster costs much CPU
time. The proposed gate gives most new embeddings a label with a
k-nearest-neighbour (kNN) vote over recent labelled embeddings. It starts the
expensive clusterer only when the vote is not confident. The code compares
the gated methods with online centroid clustering, multi-stage clustering,
fixed re-cluster schedules and agglomerative clustering (AHC) at every step.
It uses three pretrained speaker embeddings (Resemblyzer, SpeechBrain
ECAPA-TDNN and WeSpeaker ResNet34) and two public datasets (VoxConverse and
AMI). It reports the diarization error rate (DER) and the clustering CPU time
of each method. The voice activity detection is "oracle": the speech regions
come from the reference files, so the comparison isolates the clustering step.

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

The repository contains no audio, no model weights and no reference files.
The notebook downloads them (see `THIRD_PARTY_NOTICES.md`).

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

## Run on Kaggle

The complete run uses the Kaggle notebook `kaggle/run_all.ipynb`. The GPU is
necessary only for the embedding step. The clustering uses the CPU.

You need a Kaggle account with a verified phone number. Kaggle requires the
phone number for GPU and internet access.

### Hugging Face token (optional)

Without a token, the downloads from Hugging Face are unauthenticated, and the
rate limits are low. To use a token:

1. Create a Hugging Face access token of the type **Read**.
2. In the Kaggle notebook editor, select **Add-ons** > **Secrets**.
3. Add a secret with the label `HF_TOKEN`. Paste the token as the value.
4. Select the check box of the `HF_TOKEN` secret.
5. Start the version from the editor (**Save Version** > **Save & Run All
   (Commit)**).

The Kaggle API (`kaggle kernels push`) cannot attach a secret. Cell 5 prints
whether the downloads are authenticated. It never prints the token. Do not
write the token into the notebook, a dataset or a log.

### Pipeline check (QUICK mode)

1. In Kaggle, select **Create** > **New Notebook**.
2. Select **File** > **Import Notebook**. Upload `kaggle/run_all.ipynb`.
3. In the notebook settings, set **Accelerator** to **GPU T4 x2** (or **GPU
   P100**). Set **Internet** to **On**.
4. In cell 1, set `QUICK = True`.
5. Select **Run All**.

The QUICK run takes about 15 minutes. It uses 3 files of each split and the
first 5 minutes of each file. Its numbers are not results.

### Full runs

The full experiment needs more time than one Kaggle session (12 hours). Every
step caches its output in `diar-cache/`. To continue a run, attach the output
of the last version as an input (**Add Input** > **Your Work**). Then start a
new version. Cell 4 finds the cache under `/kaggle/input`, and the notebook
does not do cached work again.

The results of the paper come from these sessions, in this sequence:

1. Hop-1 run (GPU, Resemblyzer and ECAPA): set `RUN_V3 = False`,
   `ENABLE_P3 = True` and `EMBEDDINGS = ["resemblyzer", "ecapa"]`. This run
   computes the embeddings with the 0.4 s hop, the dev selections and the
   test results of B1 to B4, P1 and P3. Continue it until the log shows
   "0 not started" for every stage.
   The hop-1 results of the paper come from two versions of this run: the
   main run, and a second run of P3 with a wider gate grid. They were
   merged with `tools/merge_results.py` (`docs/framing.md`, section 7).
2. S2 (CPU): attach the output of step 1. Use the settings of the repository
   notebook (`RUN_V3 = True`). This session makes the derived embedding sets
   with the 1.6 s and 3.2 s hops. It runs P4 and P5 on the hop-1 sets, and
   B1, B3, B4, P1, P3, P4, P5 and B5 on the derived sets.
3. S1 (GPU): attach the output of S2. Use the S1 settings of the table
   below. This session computes only the WeSpeaker embeddings.
4. S3 (CPU): attach the output of S1. Use the S3 settings of the table
   below. This session runs the full flow for WeSpeaker and P6 for every
   set.

| Setting in cell 1 | S2 | S1 (GPU) | S3 (CPU) |
|---|---|---|---|
| `EMBEDDINGS` | `["resemblyzer", "ecapa"]` | `["resemblyzer", "ecapa", "wespeaker"]` | `["resemblyzer", "ecapa", "wespeaker"]` |
| `NEW_EMBEDDINGS` | `[]` | `["wespeaker"]` | `[]` |
| `EMBED_ONLY` | `False` | `True` | `False` |
| `V3_FULL_SETS` | `[]` | `[]` | `["wespeaker"]` |
| `ENABLE_P6` | `False` | `False` | `True` |
| `RUN_V3`, `HOP_FACTORS`, `ENABLE_P3` | `True`, `(4, 8)`, `True` | the same | the same |

For a CPU session, set **Accelerator** to **None**. For each session, check
that the log shows "preflight OK", "0 not started" for every stage, no
"SELECTION FAILED" line and no "EXTRAS INCOMPLETE" block. If the time budget
stops a session before the end, continue it in a new version with the same
settings.

When a version is complete, download `results.zip` from its **Output**. It
contains the `results/` directory.

### Merge the results

Merge the hop-1 results (step 1) with the results of the last v3 session
(S3). The S3 results also contain the S2 results.

```bash
python3 tools/merge_results.py HOP1_RUN/results S3_RUN/results \
    --out kaggle/runs/v3-merged/results \
    --methods P4 P5 P6 \
    --embeddings resemblyzer_h4 ecapa_h4 resemblyzer_h8 ecapa_h8 \
    wespeaker wespeaker_h4 wespeaker_h8
python3 tools/analyze_results.py kaggle/runs/v3-merged/results \
    --out kaggle/runs/v3-merged/analysis
```

Replace `HOP1_RUN` and `S3_RUN` with the directories of the two runs.

## Rebuild the tables of the paper

The repository contains the merged results of the paper. You do not need a
Kaggle run to rebuild the tables and the figure.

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
| `v5_numbers.md`, `key_stats.md`, `cost_stats.md` | The counts, ranges and paired statistics that the text quotes. |

The script also writes `table1_v3.tex` and `fig_tradeoff_v3.pdf` (an earlier
form of Table 1 and the figure). The script takes no number from the text: the
dev-selected configurations come from `stats.json`.

To make `kaggle/runs/v3-merged/analysis/` again from the results, run
`tools/analyze_results.py` (see "Merge the results"). It uses 10,000
bootstrap resamples with the seed 0.

The overlapped speech and the DER floor of the paper come from the official
reference RTTM files. The notebook downloads them into `diar-cache/refs/`.
Then run:

```bash
python3 tools/overlap_floor.py \
    "VoxConverse test=refs/voxconverse/test" \
    "AMI test=refs/ami/only_words/rttms/test"
```

## Decision rules

`docs/framing.md` holds the decision rules of the experiments, and
`docs/v3-plan.md` holds the plan of the v3 experiments. The rules were
written before the test runs that they govern.

## Run the tests

The tests use synthetic embeddings and the small QUICK outputs in
`kaggle/runs/`. They need no audio, no GPU and no PyTorch.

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

## Licence

The code of this repository has the MIT licence. See `LICENSE`.
`src/diar/wespeaker_resnet.py` contains code of the WeSpeaker toolkit under the
Apache License 2.0. The datasets, models and libraries keep their own
licences. See `THIRD_PARTY_NOTICES.md`.
