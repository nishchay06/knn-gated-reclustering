# Reproduce the full experiment

This page describes how to run the complete experiment of the paper on
Kaggle, from the audio to `results.json`. To rebuild the tables and the
figure of the paper from the results in this repository, you do not need
Kaggle. See "Rebuild the tables of the paper" in the [README](../README.md).

Run all commands from the repository root.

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
   merged with `tools/merge_results.py` ([`docs/framing.md`](framing.md), section 7).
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

## The overlapped speech and the DER floor

The overlapped speech and the DER floor of the paper come from the official
reference RTTM files. The notebook downloads them into `diar-cache/refs/`.
Then run:

```bash
python3 tools/overlap_floor.py \
    "VoxConverse test=refs/voxconverse/test" \
    "AMI test=refs/ami/only_words/rttms/test"
```
