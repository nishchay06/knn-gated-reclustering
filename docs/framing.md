# Paper framing: decision tree

This document gives the possible framings of the paper. It gives the evidence
that each framing needs, so that the framing follows from the full results
and not from hope. `tools/analyze_results.py` applies the rules below and
writes the outcome to `verdict.md`. The rules were written on 2026-11-27,
before the full results were available.

## 1. Run the analysis

When the full Kaggle run is complete:

1. Download `results.zip` from the output of the version.
2. Run the analysis:

   ```bash
   python3 tools/analyze_results.py results.zip --out paper/
   ```

3. Read `paper/verdict.md`. It names the framing (F1 to F4).
4. Use the table and the figure that the framing names below.

The tool takes less than one minute. It writes:

| File | Content |
|---|---|
| `tables.md`, `tables.tex` | Table 1: compact streaming table (one column). Tables 2 to 5: one table for each dataset and embedding. Then the paired statistics and the dev threshold sweep. The LaTeX is plain `tabular` with `\hline` (no booktabs). It compiles with TeX Live 2013. |
| `stats.json`, `stats.csv` | Paired per-file statistics of every comparison. |
| `verdict.md` | The rule-based reading of the results. |
| `fig_tradeoff` | (a) Causal DER against CPU ms per step on test, one point for each method. |
| `fig_threshold_dev` | (b) Pooled causal DER (the selection criterion) and re-cluster rate of P1 against the vote threshold on the dev subset, with B4 (pooled) and B3 (file mean on the same files) as reference lines. |
| `fig_paired_p1_b4` | (c) Per-file differences P1 - B4 of the causal DER on test. |

Each figure is a PNG (300 dpi) and a PDF with TrueType fonts. The figures use
the Okabe-Ito colours, which are safe for colour-blind readers. Figures (a) and
(c) fit one column of a 2-column paper (3.5 inches). Figure (b) needs the full
page width (7 inches, `figure*`).

All settings come from the dev split. The tool never selects on test.

## 2. The rules

The DER is the causal (online) DER on test, collar 0.25 s. A difference
"A - B" is the mean of the per-file differences. Its 95% confidence interval
(CI) comes from a percentile bootstrap over files (10,000 resamples, seed 0).
The tool also gives the Wilcoxon signed-rank p-value and the number of files.
The compute ratio is the total CPU time of B4 divided by that of P1, with a
bootstrap CI.

- **CLAIM-A** (for each dataset and embedding): the upper CI bound of
  P1 - B4 is at most +0.5 points, and the compute ratio B4/P1 is at least 4.
  CLAIM-A holds for an embedding if it holds on both datasets.
- **CLAIM-B** (P1 against B3): P1 *beats* B3 if the CI of P1 - B3 is below 0.
  P1 *loses to* B3 if the CI is above 0. Otherwise P1 *ties with* B3.
- The tool selects the first framing whose conditions are true, in the order
  F1, F2, F4, F3.

## 3. The framings

### F1: the method works

- **Evidence:** CLAIM-A holds on both datasets and both embeddings. P1 beats
  or ties with B3 everywhere.
- **Contribution (one sentence):** "kNN-gated re-clustering keeps the causal
  accuracy of multi-stage clustering at a fraction of its compute."
- **Main table:** Table 1 of `tables.tex` (causal DER, CPU ms per step, CPU
  saving against B4, re-cluster rate).
- **Main figure:** (a) `fig_tradeoff`. P1 is near B4 on the DER axis and near
  B3 on the CPU axis. Use (c) `fig_paired_p1_b4` to show that the parity holds
  file by file, and (b) to show the effect of the vote threshold.
- **Also report:** P1 against P3 (if the second run has P3). Reviewers will ask
  whether the kNN vote matters. If P1 ties with P3, say that a centroid gate
  gives the same result.
- **Venue:** EUSIPCO 2027 (deadline 6 February 2027). Alternative: IEEE SSP
  2027 (deadline 7 February 2027).

### F2: cheap online clustering is enough

- **Evidence:** with ECAPA, B3 beats P1 and B4 on both datasets.
- **Contribution (one sentence):** "With modern embeddings, cheap online
  clustering is competitive with multi-stage clustering for streaming
  diarization." P1 is one point on the trade-off curve, not the headline.
- **Main table:** Table 1, with the ECAPA rows first. Give the Resemblyzer
  rows as the contrast: with older d-vectors, the order can be different.
- **Main figure:** (a) `fig_tradeoff`. B3 is in the lower-left corner (low
  DER, low CPU). Put the paired statistics B3 - B4 and P1 - B3 in the text.
- **Next step:** run P2 (sections 5 and 6). P2 keeps the B3
  update for the confident steps and uses B4 only for the others. If P2 beats
  or ties with B3, P2 can be the method of the paper.
- **Venue:** EUSIPCO 2027 as a benchmark paper. If the second run is late,
  TSD or NCC (later deadlines).

### F3: mixed results

- **Evidence:** the rules give different outcomes for different datasets or
  embeddings. For example, CLAIM-A holds on VoxConverse but not on AMI.
- **Contribution (one sentence):** "The benefit of gated re-clustering
  depends on the data: it holds for [conditions] and fails for [conditions],
  because [cause]."
- **Main table:** Tables 2 to 5 (one for each dataset and embedding), so that
  the reader sees where each claim holds.
- **Main figure:** (c) `fig_paired_p1_b4`. It shows the spread of the
  per-file differences in each condition. Add (b) to show whether a different
  vote threshold would close the gap (on dev only).
- **Next step:** find the cause before you write. Look at the files with the
  largest P1 - B4 differences (`stats.json`, `diffs`). Typical causes: many
  speakers, short turns, or overlap (AMI).
- **Venue:** EUSIPCO 2027 if the cause is clear. Otherwise TSD or NCC.

### F4: an honest trade-off study

- **Evidence:** CLAIM-A fails on every dataset and embedding, and B3 does not
  win with ECAPA.
- **Contribution (one sentence):** "Gating the re-cluster trades accuracy for
  compute; we measure this trade-off curve on two datasets and two
  embeddings."
- **Main table:** Table 1, plus the dev sweep table (P1 vote threshold).
- **Main figure:** (b) `fig_threshold_dev`: the causal DER and the
  re-cluster rate as the vote threshold changes.
- **Venue:** NCC or TSD (later deadlines). A short workshop paper is also
  possible.

## 4. Audit of B4 and B2 after full-v1

The full run `kaggle/runs/full-v1` (11,418 jobs, no failures) gave framing F2.
B4 was worse than B3 everywhere, and B2 was worse than B1 by 14 to 40 points.
An audit of B4 and B2 found three defects. The evidence comes from the
per-file results of full-v1 (`results/per_file.csv`) and from synthetic
streams. The run has no RTTMs and no embeddings in its results, so the label
sequences cannot be checked directly.

### 4.1 B4 causal labels drift (fixed)

The library deflicker (`spectralcluster.Deflicker.Hungarian`) matches the
labels of each step to the corrected labels of the step before, not to the
labels that B4 emitted. When a cluster splits and merges again, its label
changes, and the causal output then uses more labels than there are
speakers. The library matching can also give one label to two speakers (a
collision, `tests/test_b4_b2_audit.py`).

Evidence:

- full-v1, causal against final output of B4: 5.5 against 3.0 speakers per
  file (VoxConverse, Resemblyzer), 5.1 against 3.2 (VoxConverse, ECAPA),
  6.4 against 2.9 (AMI, Resemblyzer). The causal DER is 2.4 to 17.8 points
  higher than the final DER.
- Synthetic streams (8 streams of 1,500 steps, 3 to 8 speakers): the causal
  accuracy of B4 is 81.2%. A per-step optimal mapping (an oracle) gives
  91.3%. So about 10 points are lost to label drift only.

Fix: `deflicker="emitted"`. Each step is matched (Hungarian method, on
overlap) to the labels that were already emitted. A cluster without a
partner gets a new label. The partition of each step does not change, so the
final DER does not change. Synthetic results (`python3
tools/synthetic_deflicker_audit.py`; the docstring of the tool describes the
streams, the settings and the metrics):

| Deflicker | B4 causal | B4 final | P1 causal (thr 0.3) |
|---|---:|---:|---:|
| library (full-v1) | 81.2% | 99.1% | 87.5% |
| previous step, new labels only ("stable") | 76.5% | 99.1% | - |
| emitted labels ("emitted", full-v2) | 90.0% | 99.1% | 91.8% |
| per-step oracle | 91.3% | - | - |

A harder regime (the same streams with 3,000 steps) gives a B4 causal
accuracy of 87.8% (library), 94.7% (emitted) and 94.9% (oracle). The final
B4 partition is the same for every deflicker mode. The P1 re-cluster rate is
5.0%.

The table above comes from the tool, which was added on 2026-11-30. It
replaces an earlier table without a script (library 82.8%, stable 80.9%,
emitted 91.7%, oracle 92.3%, final 98.3%, P1 88.8% and 93.2%; harder regime
84.3%, 92.8% and 93.1%), and the conclusions do not change.

### 4.2 B4 merges speakers to 2 (not fixed; the eigen-gap type is selected on dev)

The final output of B4 has 2 speakers in 96 (ECAPA) and 114 (Resemblyzer) of
the 232 VoxConverse test files. Only 32 reference files have 2 speakers. The
mean is 3.0 to 3.2 speakers against 6.0 in the reference. The under-count
grows with the file length (Spearman correlation 0.44 to 0.48). Even on short files (fewer
than 600 embeddings, so no dynamic compression), the final DER of B4 is
twice that of B1 (ECAPA: 13.1% against 6.4%).

Cause: the eigen-gap "ratio" of the main clusterer divides by a small
eigenvalue of the graph-cut Laplacian. If the speakers form two groups (for
example by gender), the second eigenvalue is close to zero, and the ratio
selects 2 speakers. On synthetic data with two speaker groups, "ratio"
gives 2 speakers on every stream, offline and in B4.

Fix: `eigengap` in `make_spectral_clusterer`, with the values "ratio" and
"ndiff" (normalized difference). B4 runs both on the dev subset, and the one
with the lower causal DER is used on test, for P1, P2 and P3, and for B2.
"ndiff" recovers the speaker count offline and in B4 without compression
(2 of 3 synthetic streams), but not after the dynamic compression at
U2 = 600. Thus B4 will probably still under-count long files.

### 4.3 B2 gives about one speaker per file (fixed)

B2 used the refinement of Wang et al. 2018 with the fixed percentile 0.95.
It gets the number of speakers from the eigen-gap of the refined affinity
itself (no Laplacian). The affinity (cos + 1) / 2 has a large common
component, so its first eigenvalue dominates. In full-v1, B2 had 1.0
speakers per file on VoxConverse with ECAPA (DER 46.0%) and 2.0 with
Resemblyzer. The library configuration `icassp2018_clusterer`
(`min_clusters=2`, `max_clusters=7`) gives 2 speakers on the same synthetic
streams. This configuration was made for the LSTM d-vectors of 2018.

Fix: B2 is now the offline form of the B4 main clusterer (Turn-to-Diarize
refinement, graph-cut Laplacian, auto-tune, the dev-selected eigen-gap
type). On synthetic streams it finds the correct number of speakers on 8 of
8 streams; the old B2 finds 1 on 8 of 8.

### 4.4 B4 configuration against Wang et al. 2022 and the library

| Item | B4 | Wang et al. 2022 / library | Note |
|---|---|---|---|
| L, U1, U2 | 50, 100, 600 | 50, 100, 600 (Table 6); README example 50, 200, 400 | Same values |
| Embeddings per minute | 150 (0.4 s hop) | 10 to 30 (one per speaker turn, at most 6 s) | U2 = 600 covers 4 min here, about 1 h in the paper. Compression runs every 200 s. A larger U2 costs O(U2^2) per step (AHC: 55 ms at 600, 167 ms at 1,200 rows), so it does not fit the Kaggle time. |
| Fallback and single-speaker check | AHC, average linkage, threshold of B1 | AHC, average linkage, threshold "pre-determined on dev" | B4 has no grid of its own; it uses the B1 threshold |
| Pre-clusterer | AHC, complete linkage | AHC, complete linkage | Same |
| Main clusterer | Turn-to-Diarize refinement, graph-cut Laplacian, row-wise re-normalization, auto-tune 0.40 to 0.95 | Turn-to-Diarize system with auto-tune | Same, without turn constraints (no turn detector) |
| min / max clusters | 1 / 25 | library: 2 / 7 | min 1 is necessary for the single-speaker check; VoxConverse has up to 21 speakers |
| max_spectral_size | None | None (required by MultiStageClusterer) | Same |
| Affinity, normalization | (cos + 1) / 2; embeddings L2-normalized | (cos + 1) / 2 | Same |
| Deflicker | library Hungarian (full-v1); emitted (full-v2) | Hungarian | See 4.1 |

### 4.5 Tuning grids

B4 had no dev grid in full-v1. It inherited the B1 threshold, and nothing
else was tuned. full-v2 selects the eigen-gap type on dev (2 values). The
P1 vote threshold grid now reaches 0.0 (0.0, 0.15, 0.3, 0.4, 0.5, 0.6, 0.8,
0.9), because full-v1 selected the old lowest value 0.3 for AMI with
Resemblyzer (dev causal DER 32.95 at 0.3 against 39.19 at 0.4).

### 4.6 What the fixes probably change

- The fixes change only B2, B4 and the methods that use B4 (P1, P2, P3).
  B1 and B3 keep their tags, so their full-v1 results stay valid.
- B4 and P1 causal DER: lower by up to the causal-final gap of full-v1
  (2.4 to 17.8 points). B4 final DER: lower only where "ndiff" wins on dev.
- B4 will probably still lose to B3, because the final DER of B4 in full-v1
  (24.1, 19.6, 38.0) is already worse than the causal DER of B3 (20.3, 9.9,
  31.8). F2 is the most probable framing.

## 5. Run full-v2 (one combined run)

Do not continue full-v1 with the old code. The 311 jobs that did not start
(B4 and P1 on AMI test with ECAPA, P1 thr 0.9 on VoxConverse test with ECAPA)
use the old B4. Their results would be replaced. Run one combined version
with the fixed code instead. It reuses the embeddings and the B1 and B3
results of full-v1. It runs B2, B4, P1, P2 and P3 again. `score_all` scores
only the tags of the current settings, so the old B2, B4 and P1 results in
the cache stay out of the tables.

### Jobs

| Stage | Configurations | Files |
|---|---|---|
| B4, dev subset | 2 eigen-gap types x 4 (embedding, dataset) | 40 VoxConverse + 6 AMI |
| P1, dev subset | 8 vote thresholds x 4, on the selected B4 | the same |
| B2, test | 1 x 4 | all test files |
| B4 and P1, test | 1 + 1 x 4 (dev-selected) | all test files |
| P2, dev subset and test | 4 vote thresholds x 4, then 1 x 4 | the same |
| P3, dev subset and test | 6 gate values x 4, then 1 x 4 | the same |
| B1, B3 | from the full-v1 cache | - |

### Time estimate (Kaggle, 4 CPUs)

The CPU costs come from full-v1: B4 62 to 67 ms per step; P1 11% to 22% of
B4; B4 on the dev subset 7,100 CPU s for each configuration (four cells).

| Part | CPU hours |
|---|---:|
| B4, dev subset, 2 configurations | 4.0 |
| P1, dev subset, 8 thresholds | 2.5 |
| B2, test (auto-tune, at most 1,500 rows per file) | 1.0 |
| B4, test (four cells; AMI with ECAPA estimated as AMI with Resemblyzer) | 14.9 |
| P1, test, 1 threshold | 2.4 |
| Main methods, total | 24.8 (6.2 h on 4 workers) |
| P2 (4 thresholds) and P3 (6 gate values) | 8.0 (2.0 h on 4 workers) |

Add about 45 minutes for the installation, the copy of the cache, the pass
over the cached B1 and B3 jobs, and the scoring. Total: about 9 hours. The
budget is 11 hours, and no new job starts in the last 90 minutes. P2 and P3
run last. If the budget stops them, the main tables are still complete;
continue P2 and P3 in a second version (`EXTRAS_ONLY = True`, about 1 to
2 hours).

### Procedure (Kaggle web interface)

1. In the repository, run `python3 tools/build_notebook.py`. The notebook in
   the repository is already configured for full-v2: `QUICK = False`,
   `ENABLE_P2 = True`, `ENABLE_P3 = True`, `P2_TAUS = (0.0, 0.3, 0.5, 0.8)`,
   `EXTRAS_ONLY = False`.
2. Open the Kaggle notebook of full-v1 in the editor (**Edit**).
3. Select **File** > **Import Notebook**. Upload `kaggle/run_all.ipynb`.
4. Select **Add Input** > **Your Work**. Select this notebook and its version
   6 (the full-v1 output). The input must contain `diar-cache/full/emb`.
   Attach ONLY version 6. Do not attach version 8 (see "Version 8" below).
5. Select **Add-ons** > **Secrets**. Make sure that the check box of
   `HF_TOKEN` is selected. With a complete cache, the run sends no Hugging
   Face request, but the token does no harm.
6. In the session settings, set **Internet** to **On** (package
   installation).
7. Set **Accelerator** to **None**. Version 6 has all 964 embeddings
   (482 files x 2 models), so no GPU is necessary.
8. Run cells 1 to 5 in the editor (interactive session, about 5 minutes).
   Cell 4 must print "cache /kaggle/working/diar-cache/full: 964 embedding
   files". Cell 5 must print "preflight OK". The preflight scores small
   files with dscore end to end and checks the 964 embeddings. If it stops
   with "PreflightError", do not start the run: read the message.
9. Select **Save Version** > **Save & Run All (Commit)**.
10. In the log, check these lines: "preflight OK", "B4 selected on ...",
    "P1 selected on ...", "not scored: N configurations of other settings
    in the cache", and "streaming test: finished in ..., 0 not started".
    The log must have no "SELECTION FAILED" line.
11. When the version is complete, download `results.zip` from **Output**.
12. Run `python3 tools/analyze_results.py results.zip --out paper/`.

### Version 8 (stopped): dscore lost its executable bit

Version 8 of full-v2 failed on every dscore call: "PermissionError: [Errno
13] Permission denied: .../refs/dscore/scorelib/md-eval-22.pl". Cell 4
copied dscore from the version 6 output, and Kaggle inputs do not keep the
executable bit. dscore starts md-eval-22.pl as a program, so the call
failed. The B4 dev selection had no score, and the code then used the first
B4 configuration (egratio) for P1, P2 and P3 without an error.

The fixes:

- `score.run_dscore` starts dscore through a launcher that runs every
  `.pl` program as `perl <script>`. The executable bit does not matter, and
  dscore's files do not change.
- Cell 4 (`data.restore_caches`) and cell 5 (`data.fetch_dscore`) set mode
  0o755 on every program under `refs/dscore`. Cell 5 downloads a fresh
  dscore if the network allows it, else it uses the restored copy.
- Cell 5 runs `experiment.preflight`: dscore end to end on small files, the
  executable bits, and the number of cached embeddings (964).
- A selection that other methods use (B1, B3, B4) stops the run with a
  `SelectionError` if a grid value has no complete score. P1, P2 and P3 log
  "WARNING SELECTION FAILED" and the run fails at the end.
- P1, P2 and P3 tags end with `_up<hash>`, a hash of the dev-selected B1,
  B3 and B4. No output of version 8 has this key, so none is reused.

Record the CPU model of the session (`lscpu`). B1 and B3 CPU times come from
the full-v1 session. If the CPU models are different, compare CPU times only
inside one session (B4, P1, P2, P3), and give the B3 time with a note.

## 6. P2 and P3: definitions and a separate second run

Two optional methods are in the code. They are off in `Settings` by default.
The notebook for full-v2 turns them on (`ENABLE_P2 = True`,
`ENABLE_P3 = True`); they run after the main methods. The procedure below is
for a separate second run on a cached run (`EXTRAS_ONLY = True`). Its time
estimate is from before full-v1 (the P1 grid had 6 values).

- **P2** (contingency for F2): the gate of P1 (the kNN vote). When the vote
  is confident, P2 does the B3 nearest-centroid update. When the vote is not
  confident, or when no centroid is similar enough (a new speaker), P2 runs
  one B4 step. After each B4 step, the centroids follow the new labels. Code:
  `CentroidGatedClusterer` in `src/diar/knn_gated.py`.
- **P3** (ablation for every framing): P1 without the kNN vote. P3 has the
  same structure as P1: a cheap step or one B4 step. The gate is the cosine
  similarity of the new embedding to its nearest speaker centroid. If the
  similarity is at least the gate value, P3 emits the label of that centroid.
  Otherwise it runs one B4 step. The gate grid is the dev-selected B3
  threshold plus 0, 0.05, 0.1, 0.15, 0.2 and 0.3. Code:
  `CentroidThresholdGatedClusterer` in `src/diar/knn_gated.py`.

For each method, the second run does the dev subset for every grid value
(6 values), selects the value with the lowest causal dev DER, and runs only
that value on test. It uses the cached embeddings and the cached results of
the full run, so it computes only P2 and P3.

### Procedure

1. Build the notebook from this repository: `python3 tools/build_notebook.py`.
2. In the Kaggle editor, select **File** > **Import Notebook**. Upload
   `kaggle/run_all.ipynb`.
3. Select **Add Input** > **Your Work**. Add the output of the full-run
   version (its `diar-cache`).
4. In cell 1, set `ENABLE_P2 = True` and `ENABLE_P3 = True` (or only one of
   them). Set `EXTRAS_ONLY = True`. Keep `QUICK = False`.
5. Set **Accelerator** to **None**. All embeddings are in the cache, so no
   GPU is necessary. Set **Internet** to **On** (for the package install).
6. Select **Save Version** > **Save & Run All (Commit)**.
7. Download `results.zip`. It has the full-run results and P2 and P3.
8. Run `python3 tools/analyze_results.py results.zip --out paper/`. The
   tables, the statistics (P1 - P3, P2 - B3, P2 - B4) and figure (a) then
   include P2 and P3.

If the full run had "not started" jobs, set `EXTRAS_ONLY = False`. Then the
second run also completes the main methods.

### Time estimate

The estimate uses the step counts of the README (about 55,000 dev-subset
steps and 420,000 test steps for each embedding) and the CPU cost of P1 in the
QUICK run quick-v5 (5 to 19 ms per step). P2 and P3 have a cheap step and a B4
step, as P1, so their cost is similar.

| Part | Steps | CPU time (10 ms per step) |
|---|---|---|
| P2, dev subset, 6 vote thresholds, 2 embeddings | 660,000 | 1.8 CPU hours |
| P2, test, 1 vote threshold, 2 embeddings | 840,000 | 2.3 CPU hours |
| P3, dev subset, 6 gate values, 2 embeddings | 660,000 | 1.8 CPU hours |
| P3, test, 1 gate value, 2 embeddings | 840,000 | 2.3 CPU hours |

With 4 CPU workers, each method needs about 1 hour of clustering (0.5 to
1.6 hours for 5 to 15 ms per step). Add about 30 to 45 minutes for the
installation, the copy of the cache, the pass over the cached jobs and the
new scores. Thus:

- P2 only or P3 only: about 1.5 to 2.5 hours.
- P2 and P3 together: about 2.5 to 4 hours. This is well inside one Kaggle
  session of 12 hours.

### Caution

Compare the CPU times of P2 and P3 with those of B4 and P1 only if the CPU
model is the same in both sessions. The second run is a new Kaggle session,
and Kaggle can give a different CPU. Record the CPU model of each session
(for example `!lscpu | grep "Model name"` in a new cell). If the CPU models
are different, give the CPU times of P2 and P3 in a separate table, or report
the re-cluster rate as the compute measure.

## 7. Outcome of full-v2 and the P3 completion run (full-v2b)

full-v2 is Kaggle version 9 (`kaggle/runs/full-v2`). The CPU model was
"Intel(R) Xeon(R) CPU @ 2.20GHz" (4 CPUs). The run stopped with an error at
the end, but it wrote all results first. The error came from 3 P3 dev
selections. The time budget stopped P3 (533 jobs did not start).

The verdict is F3 (`analysis/verdict.md`):

- CLAIM-A holds in all four cells: P1 is not worse than B4 (upper CI bound
  at most +0.5) and needs 4.4 to 8.7 times less CPU time. The mean per-file
  difference P1 - B4 is -2.2 to -3.3 points. Its CI is below 0 in three
  cells. On AMI with Resemblyzer the CI is [-5.66, +0.16], so P1 ties with B4
  there.
- P1 ties with B3 in three cells and loses to B3 on VoxConverse with ECAPA
  (+5.05 points [+3.60, +6.54]). B3 has the lowest mean per-file DER in every
  cell. The pooled (dscore) DER of P1 is lower than that of B3 on
  VoxConverse with Resemblyzer (18.95 against 20.34). Table 1 and Fig. 1
  show the pooled DER.
- P2 adds nothing to P1: P2 ties with P1 or loses to P1 in every cell.

Checks against full-v1:

- On the three cells where B4 kept the eigen-gap type "ratio", only the
  deflicker changed. The final DER of B4 did not change (24.09 against 24.1;
  38.03 against 38.0), so the partitions are the same. The causal DER of B4
  fell from 28.0 to 20.9 (VoxConverse, Resemblyzer) and from 55.9 to 37.8
  (AMI, Resemblyzer). This isolates the effect of the deflicker fix.
- B4 needs 73 to 77 CPU ms per step in full-v2 and 62 to 67 in full-v1.
  So the full-v2 CPU is 10% to 19% slower, or the new deflicker costs more.
  The B3 times come from full-v1. Thus the ratios against B3 favour B3 by
  10% to 19%. This does not change any conclusion.

The cause of the gap between P1 and B3 (`analysis/speaker_count.txt`, from
`tools/speaker_count_analysis.py`): on VoxConverse with ECAPA, P1 finds fewer
speakers than the reference in 55% of the files, B4 in 47% and B3 in 8%.
The difference P1 - B3 grows with the number of reference speakers
(Spearman rho 0.38, p < 0.001). Thus P1 inherits the speaker merges of the
B4 back end (section 4.2).

The kNN vote threshold changes the re-cluster rate only a little (for
example 10.0% to 12.5% on the VoxConverse dev subset with ECAPA). Most
expensive steps come from the `min_similarity` test. The vote thresholds
0.0 and 0.15 give the same result. P3 must show whether the vote matters.

### Run full-v2b (P3 only)

Kaggle does not attach the output of version 9 as an input. It attached
version 6 instead. Kaggle staff say that a notebook source always "floats to
the latest version" and cannot be pinned (Kaggle forum, product-feedback
thread 429011, 2023). A user report says that only the last successful run
is offered (thread 599352, 2025). Version 9 ended with an error, so the
input falls back to version 6. No official documentation page states this
rule.

Thus full-v2b runs on the cache of version 6:

- With `EXTRAS_ONLY = True`, the run first runs the B4 dev subset
  (`experiment.run_b4_dev`, about 70 minutes), because the cache of
  version 6 has no B4 dev runs of the fixed B4. Cached jobs do not run
  again, so this costs nothing on a cache that has them.
- `ENABLE_P2 = False`: P2 is complete in full-v2.
- A failed P2 or P3 selection no longer fails the version. The log shows an
  "EXTRAS INCOMPLETE" block, and `failures.csv` keeps the rows. A failed
  selection of B1, B3, B4 or P1 still fails the version.
- `tools/merge_results.py` puts the P3 rows of full-v2b into the results of
  full-v2. It stops if the B1, B3 or B4 selections differ, or if a P3 tag
  does not have the `_up` hash of the full-v2 selection.

Procedure:

1. Run `python3 tools/build_notebook.py`.
2. In the Kaggle editor, select **File** > **Import Notebook**. Upload
   `kaggle/run_all.ipynb`.
3. Remove all inputs. Select **Add Input** > **Your Work**. Attach this
   notebook. Kaggle attaches version 6.
4. Set **Accelerator** to **None** and **Internet** to **On**. Attach the
   `HF_TOKEN` secret.
5. Run cells 1 to 5. Cell 4 must print "964 embedding files". Cell 5 must
   print "preflight OK" and the CPU model.
6. Select **Save Version** > **Save & Run All (Commit)**.
7. In the log, compare the four "B4 selected on" lines with version 9. The
   tags and the dev DERs must be the same (12.89, 28.27, 9.60, 18.88).
   Then find four "P3 selected on" lines and "P3 test: finished in ...,
   0 not started".
8. Copy the outputs to `kaggle/runs/full-v2b/`.
9. Merge and analyse:

   ```bash
   python3 tools/merge_results.py kaggle/runs/full-v2/results \
       kaggle/runs/full-v2b/results --out kaggle/runs/full-v2-merged/results
   python3 tools/analyze_results.py kaggle/runs/full-v2-merged/results \
       --out kaggle/runs/full-v2-merged/analysis
   ```

Estimate: about 35 minutes for the cache restore, 70 minutes for the B4 dev
subset, 40 minutes for the P3 dev subset and 45 minutes for P3 test. Total:
about 3.5 hours. Compare P3 with P1 by causal DER and re-cluster rate. The
CPU times of P3 come from another session (`merged.extra_environment` in
`results.json`).

An alternative: open the viewer of version 9, select **Output** >
**New Dataset**, and attach that dataset. Kaggle staff describe this route
(thread 207936, 2021). It needs more manual steps, so it is not the default.

### Outcome of full-v2b (version 10)

Version 10 ended COMPLETE (197 minutes, the same CPU model as version 9).
The B4 dev selections and DERs are the same as in version 9, so B4 gives
the same result in each run. The P3 selections on Resemblyzer are also the
same as in version 9. `kaggle/runs/full-v2-merged` holds the merged results
and the analysis.

P3 answers the ablation question. P1 beats P3 on VoxConverse with
Resemblyzer (-1.07 [-1.72, -0.46]), on VoxConverse with ECAPA
(-1.72 [-2.54, -1.00]) and on AMI with ECAPA (-1.60 [-3.21, -0.55]). P1 ties
with P3 on AMI with Resemblyzer. Thus the kNN vote matters. P3 needs less CPU
time than P1 in three cells (P1/P3 = 1.8 to 2.9), because its dev-selected
gate re-clusters less often. On the dev subset (Tables 7 and 9), P1 has a
lower DER than P3 at a similar re-cluster rate with ECAPA. With Resemblyzer,
the two curves overlap, and on AMI P3 at a re-cluster rate of 4.6% has a
lower dev DER (26.67) than every P1 value (27.02 to 27.57). Thus the test
result, not a matched-compute argument, is the evidence for the vote.

### Run full-v2c (P3 with a wider gate grid)

On VoxConverse with ECAPA, the dev-selected P3 gate 0.55 is the highest
value of its grid. The rule of section 2 says: extend the grid. The margins
are now 0.0 to 0.6 (`DEFAULT_P3_MARGINS`), so the grid is the same for every
cell, with new high values. The old values stay in the cache.

1. Use the procedure of full-v2b with one change: attach the output of
   version 10. It ended COMPLETE, so Kaggle attaches it.
2. In the log, check that the four "B4 selected on" lines come at once (from
   the cache) and that four "P3 selected on" lines follow.
3. Copy the outputs to `kaggle/runs/full-v2c/`. Then merge with
   `tools/merge_results.py kaggle/runs/full-v2/results
   kaggle/runs/full-v2c/results --out kaggle/runs/full-v2-merged/results`.

Estimate: about 40 minutes for the cache restore and 1 to 1.5 hours for the
new P3 jobs. If the selection does not change, P3 test does not run again.

### Outcome of full-v2c (version 11): experiments frozen

Version 11 ended COMPLETE. The wider grid did not change any P3 selection.
On VoxConverse with ECAPA, the dev DER rises above the selected gate 0.55
(9.55 at 0.65, 9.61 at 0.75 and 0.85), so 0.55 is now an inner point of the
grid. The P3 test results and the verdict are the same as after full-v2b.
Only the grid-edge warning of P3 is gone. `kaggle/runs/full-v2-merged`
holds the final merged results (full-v2 with the P3 of full-v2c).

The experiments are frozen on 2026-11-30. The paper uses only these results.
The P2 vote threshold of 0.8 is on the edge of its grid on AMI. P2 is not
part of the main claim, so the paper mentions this with P2 or drops P2.

### Note on 4.2 after full-v2

The eigen-gap selection did not fix the under-count. The final output of B4
still has 2 speakers in 101 VoxConverse test files with ECAPA (full-v1: 96)
and in 114 files with Resemblyzer (full-v1: 114). Thus the paper must not
call this defect fixed. It can say that the eigen-gap type is a dev-selected
setting, and that the under-count of B4 remains. Section 5.2 of the paper
links this under-count to the gap between P1 and B3.

## 8. Rules for the v3 experiments (written 2026-11-30, before any result)

An external review of draft v2 asked four questions. The experiments below
answer them. These rules are fixed now, before the run.

### 8.1 Experiments

- **E1, gated AHC.** New method P4: the gate of P1 in front of a window AHC
  back end (`WindowBackend`: average-linkage AHC on the most recent
  `ahc_window` embeddings, Hungarian matching to the emitted labels). New
  reference B5: the same AHC back end at every step, with no gate.
- **E2, embedding rate.** Hop factors 1, 4 and 8: the mean of each group of
  1, 4 or 8 consecutive cached embeddings (hop 0.4 s, 1.6 s and 3.2 s).
  Every method runs at every hop. All thresholds are selected again on dev
  for each hop.
- **E3, fixed schedule.** New baseline P5: one full step every n-th
  embedding and the vote label in between. n is fixed from the dev data
  before the test run: n = round(1 / r), where r is the dev re-cluster rate
  of the dev-selected P1 in the same cell and hop.
- **E5, label stability.** For every streaming output: label changes per
  minute of speech, and spurious changes (the label changes, the reference
  speaker does not).

### 8.2 Claims

The statistics are those of section 2 (paired per-file differences, 95%
bootstrap CI, causal DER on test, collar 0.25 s).

- **CLAIM-C (headline candidate).** P4 beats B3 at a hop if the CI of
  P4 - B3 is below 0 on both datasets for one embedding. Report every hop
  and embedding.
- **CLAIM-D.** P4 matches B5 if the upper CI bound of P4 - B5 is at most
  +0.5 points, and B5 needs at least 4 times the CPU time of P4.
- **CLAIM-E.** P1 beats the fixed schedule P5 if the CI of P1 - P5 is
  below 0.
- **Regime.** Multi-stage clustering "recovers" at a hop if the CI of
  B4 - B3 is below 0 on both datasets for one embedding.

### 8.3 Headline rule

- If CLAIM-C holds at some hop for some embedding, the paper leads with
  gated AHC and reports the hop as a dev-selectable setting (the hop with
  the lowest dev DER of P4 is the main setting; the other hops are the
  regime analysis).
- If CLAIM-C fails everywhere, the paper keeps the present framing (F3),
  adds E2, E3 and E5 as robustness results, and states the regime results
  as they are.
- No hop, threshold or method is selected on test.

### 8.4 Amendment (2026-11-30, before any result)

- The AHC back end of P4 and B5 uses a window of 600 embeddings (the same
  as the P1 memory W and U2), with the dev-selected B1 threshold of the
  same cell and hop.
- B5 runs at hop factors 4 and 8 only. At hop factor 1 it would need about
  13 CPU hours (600-row AHC at every one of about 840,000 steps). Thus
  CLAIM-D is tested at hop factors 4 and 8.
- Each hop factor is a separate embedding set in the code (for example
  `ecapa_h4`), so the selections, the caches and the analysis stay separate.

### 8.5 Amendment after the novelty search (2026-11-30, before any result)

Zhang et al. 2022 (checkpoint AHC, Odyssey) already show that streaming AHC
at every step is much more accurate than naive online clustering
(VoxConverse eval 6.28 against 14.65 DER), and they make each AHC step about
2.8 times cheaper. Thus "P4 beats B3" (CLAIM-C) is not a new finding by
itself. The headline rule changes as follows:

- The headline candidate is CLAIM-D: the gate keeps the accuracy of AHC at
  every step (B5) while it runs AHC on a fraction of the steps.
- CLAIM-C stays as a reported result, with a citation of Zhang et al. 2022.
- The paper presents the gate as complementary to checkpoint AHC: the gate
  reduces the number of steps; checkpoint AHC reduces the cost of each step.

### 8.6 Amendment: timers and WeSpeaker (2026-11-30, before any result)

See `docs/v3-plan.md` for the reasons (a survey of the state of the art).

- **E3b, fixed timers.** New baseline P6: one full step every T seconds of
  audio (T = 60, 120 and 300 s), the kNN vote label in between, with the
  same back ends as P1 (multi-stage) and P4 (AHC). T is not tuned.
- **CLAIM-F.** The gate beats a timer if the CI of (gated method) - P6 is
  below 0 for a timer whose re-cluster rate is at least that of the gated
  method on test. A comparison against a timer with a lower rate reports
  both the DER difference and the CPU ratio, and no claim follows from it.
- **E6, WeSpeaker.** A third base embedding set `wespeaker` (WeSpeaker
  ResNet34, 1.5 s windows, 0.4 s hop), with its derived sets `wespeaker_h4`
  and `wespeaker_h8`. All rules of section 8 apply to it as to the others.

### 8.7 Amendment: the trade-off figure (2026-11-30, before any result)

At the base hop, the timers of P6 re-cluster on less than 1% of the steps,
against 10 to 20% for P1 and P4. Thus CLAIM-F gives "no claim" for most
timers, by its own rule. The equal-compute test is CLAIM-E (P5 at the
matched rate). In addition, the paper reports one descriptive figure for
each embedding set and hop: causal DER on test against the re-cluster rate,
for the gated method, P5, the three timers of P6 and the method that
re-clusters at every step (B4 or B5). No claim follows from the figure
alone.

### 8.8 Amendment: the P3 grid of the derived sets (2026-12-01)

In S2, the dev-selected P3 gate on AMI with `ecapa_h4` is the lowest value
of its grid (0.35, the B3 threshold). The rule of section 2 says: extend the
grid. S3 adds the margins -0.15, -0.1 and -0.05 below the B3 threshold
(`P3_LOW_MARGINS`) for every set in which P3 runs. The selection of P3 can
change only on dev; the test run follows the new dev selection. The
earlier hop-1 grids do not change.

