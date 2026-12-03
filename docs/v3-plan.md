# Plan for the v3 study (written 2026-11-30)

## 1. Goal

Raise the paper from a 2/5 review score to at least 4/5, at the level of
Interspeech 2027. The pre-registered rules in `docs/framing.md`, section 8,
decide the claims and the headline. This plan gives the work, the order and
the time.

## 2. Why the study changes

Three inputs changed the plan:

1. An adversarial review of draft v2 (`paper/prep/review-content-v2.md`,
   score 2/5). Its main points:
   - The multi-stage baseline ran outside its design regime (one embedding
     every 0.4 s against one per speaker turn).
   - There is no fixed-schedule re-clustering baseline.
   - Online centroid clustering ties with or beats our gate.
   - Some claims go beyond the evidence (corrected in the text of v3).
2. A novelty search on gated AHC (`novelty-search-gated-ahc-2026-11-30.md`).
   Checkpoint AHC (Zhang et al. 2022) already shows that streaming AHC
   beats naive online clustering, and it makes each step cheaper. No work
   decides per embedding whether to re-cluster.
3. A survey of the state of the art (`sota-survey-2026-11-30.md`). Modern
   embeddings (WeSpeaker ResNet34) are much stronger. Recent systems
   re-cluster on fixed timers (Surprise-Gated Memory: VBx every 60 s), and
   the renumbering at each re-cluster ruins their causal error. No system
   gates a global re-cluster with a per-embedding test.

## 3. Research question and headline candidate

Question: when must a streaming diarization system re-cluster?

Headline candidate (CLAIM-D): a local-memory gate keeps the accuracy of
re-clustering at every step while it re-clusters on only a fraction of the
steps. It does better than fixed re-clustering timers at the same compute
(CLAIM-E, CLAIM-F).

The method description changes to what the data supports. The kNN vote
selects the label. The system re-clusters when the new embedding does not
match the recent embeddings of the voted speaker. The vote-share threshold
is optional.

## 4. Experiments

| ID | Experiment | Answers |
|---|---|---|
| E1 | Gated AHC (P4) against AHC at every step (B5) | Does the gate keep the accuracy of a strong back end at a fraction of the cost? |
| E2 | Hop factors 1, 4 and 8 (0.4, 1.6 and 3.2 s), from the cached embeddings | Does the result hold in the design regime of multi-stage clustering? |
| E3 | Fixed schedule at the matched rate (P5) | Is a data-driven gate better than a counter? |
| E3b | Fixed timers: one full step every 60, 120 and 300 s of audio (P6) | Is the gate better than what a 2026 system does? |
| E5 | Label stability: label changes per minute, spurious changes | Why does the gate improve the causal output? |
| E6 | WeSpeaker ResNet34 embeddings as a third encoder | Does the result hold with a modern, strong embedding? |

Every method runs on every embedding set, with the exceptions of
`docs/framing.md` 8.4 (no B5 at hop factor 1).

Later, optional (decided after the v3 results): a condition with a system
voice activity detector (pyannote segmentation-3.0), scored at collar 0,
and a faithful checkpoint-AHC baseline if the target is Interspeech.

## 5. Methods in the v3 run

| Code | Name in the paper | Re-clusters | Back end |
|---|---|---|---|
| B1 | Offline AHC | once, offline | AHC |
| B3 | Online centroid | never | none |
| B4 | Multi-stage | every step | multi-stage (Wang et al. 2022) |
| B5 | Streaming AHC | every step | AHC, window of 600 |
| P1 | kNN-gated multi-stage | when the gate fails | multi-stage |
| P3 | Similarity-gated multi-stage (ablation) | when the gate fails | multi-stage |
| P4 | kNN-gated AHC | when the gate fails | AHC, window of 600 |
| P5 | Fixed schedule, matched rate | every n-th step | multi-stage |
| P6 | Fixed timer (60, 120, 300 s) | on a timer | multi-stage and AHC |

P5 uses the multi-stage back end only, as `docs/framing.md` 8.1 defines it:
n = round(1 / r), where r is the dev re-cluster rate of the dev-selected P1
(a multi-stage method). There is no AHC form of P5 in the code. P6 has both
back ends: P1 is compared with the multi-stage timers and P4 with the AHC
timers (CLAIM-F). A timer counts seconds of speech: T / hop steps (for
example 150 steps for T = 60 s at the hop 0.4 s).

## 6. Compute and Kaggle sessions

The sessions run in the order S2, S1, S3 (S2 started first, on version 11).

| Session | Hardware | Content | Estimate |
|---|---|---|---|
| S2 | CPU | On version 11: the derived sets of Resemblyzer and ECAPA with all v3 methods; P4 and P5 at hop 1 | about 7.6 h |
| S1 | GPU T4 | On the output of S2: download the audio again; extract the WeSpeaker embeddings (482 files) and their derived sets; no other job | 1.5 to 2.5 h |
| S3 | CPU | On the output of S1: the full flow for `wespeaker`, `wespeaker_h4` and `wespeaker_h8`; P6 for every set | about 9.5 h |
| S4 | CPU (if needed) | Continue S3 from its output (jobs that did not start, for example P3) | 1 to 2 h |

README.md, "v3 sessions S1 and S3", gives the cell-1 settings, the
estimates per stage and the log lines to check.

Each session continues from the output of the previous one. Kaggle
attaches only the latest COMPLETE version, and a failed P2 to P6 selection
does not fail a version. The coder gives the exact estimate per stage.

## 7. Timeline

| Dates | Work | Who |
|---|---|---|
| Dec 1 to 3 | Code for E1, E2, E3, E5 (running); then E3b and E6; tests on synthetic data | Coder sub-agent, review by me |
| Dec 3 to 4 | S1 (GPU) | You start it from the Kaggle editor (about 20 min of your time) |
| Dec 4 to 7 | S2 and S3 (CPU) | You start them (about 20 min each) |
| Dec 7 to 8 | Merge, analysis, verdict by the rules of section 8 | Me |
| Dec 8 to 12 | Draft v3; content and presentation reviews again | Me, with sub-agents |
| From Dec 13 | Your review of v3; then the co-authors and Dr. Maheshkar | You |
| Jan 15 | Venue decision by the headline rule (Interspeech, EUSIPCO or SSP) | You |

## 8. Risks and what we do

| Risk | What we do |
|---|---|
| CLAIM-D fails (the gate loses accuracy against AHC at every step) | Report it. The paper keeps the regime analysis, the timers comparison and the defect fixes. Target EUSIPCO or SSP. |
| The run does not fit into 11 h | The most important jobs run first. S3 continues the rest. |
| The WeSpeaker model does not install on Kaggle | Fall back to the ECAPA and Resemblyzer results; state E6 as future work. |
| Results disagree across embeddings or hops | Report every cell; the rules of section 8 decide the headline. |
| Multiple comparisons inflate false wins | Claims need the CI on both datasets; no selection on test. State the number of comparisons in the paper. |
