# Verdict (rule-based)

Source: `kaggle/runs/v3-merged/results`

Rules (fixed before the full results; see docs/framing.md):

- **CLAIM-A** (per dataset and embedding): the paired per-file causal DER difference P1 - B4 on test has an upper 95% bootstrap CI bound <= +0.5 points, AND B4 needs >= 4x the CPU time of P1 (point estimate of the ratio of total CPU time). CLAIM-A holds for an embedding if it holds on BOTH datasets.
- **CLAIM-B** (P1 vs B3, causal DER): P1 *beats* B3 if the 95% CI of P1 - B3 is below 0, *loses* if it is above 0, else *ties*.
- Framing: F1 if CLAIM-A holds everywhere and P1 beats or ties B3 everywhere; F2 if, with ECAPA, B3 beats P1 and B4 on both datasets; F4 if CLAIM-A fails everywhere (and not F2); F3 otherwise.
- DER differences are means of per-file differences (each file has the same weight). The pooled (dscore) DER of each method is in tables.md.

## Per dataset and embedding

| Embedding | Dataset | Files | P1 - B4 [95% CI] | p | CPU B4/P1 [95% CI] | CLAIM-A | P1 - B3 [95% CI] | p | CLAIM-B | B3 - B4 [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|
| Resemblyzer | VoxConverse | 232 | -2.23 [-2.96, -1.57] | <0.001 | 4.4x [4.0, 4.8] | holds | +0.33 [-1.39, +2.11] | 0.665 | ties | -2.56 [-4.51, -0.64] |
| Resemblyzer | AMI | 16 | -2.45 [-5.66, +0.16] | 0.025 | 8.2x [7.3, 9.2] | holds | +3.40 [-0.72, +7.63] | 0.193 | ties | -5.85 [-11.94, -0.25] |
| ECAPA | VoxConverse | 232 | -2.36 [-3.20, -1.61] | <0.001 | 7.7x [7.0, 8.5] | holds | +5.05 [+3.60, +6.54] | <0.001 | loses | -7.41 [-9.13, -5.72] |
| ECAPA | AMI | 16 | -3.25 [-6.12, -1.01] | 0.003 | 8.7x [7.2, 10.9] | holds | +1.93 [-0.47, +4.17] | 0.105 | ties | -5.18 [-9.02, -1.70] |

## Claims

- CLAIM-A, Resemblyzer: **HOLDS** (VoxConverse: holds, AMI: holds).
- CLAIM-B, Resemblyzer: VoxConverse: P1 ties with B3, AMI: P1 ties with B3.
- CLAIM-A, ECAPA: **HOLDS** (VoxConverse: holds, AMI: holds).
- CLAIM-B, ECAPA: VoxConverse: P1 loses to B3, AMI: P1 ties with B3.

## Framing

**F3**: the rules give different outcomes for different datasets or embeddings.

Contribution sentence: "Mixed results: the benefit of gated re-clustering depends on the dataset or the embedding."

See docs/framing.md for the main table, the main figure and the venue of F3.

B3 beats P1 in at least one cell. Consider the contingency method P2 (docs/framing.md, "Second run: P2 and P3").

## P3 (ablation: does the kNN vote matter?)

P3 has the structure of P1 (cheap step or B4 re-cluster) with a plain nearest-centroid similarity gate instead of the kNN vote. P1 beats P3: the vote matters. P1 ties with P3: no evidence that the vote matters (say so in the paper). P1 loses to P3: the simpler gate is better.

- Resemblyzer, VoxConverse: P1 - P3 = -1.07 [-1.72, -0.46] (p <0.001, n 232): P1 beats P3; CPU P1/P3 = 1.9 [1.8, 1.9]
- Resemblyzer, VoxConverse: P3 - B4 = -1.16 [-1.76, -0.55] (p <0.001, n 232): P3 beats B4; CPU B4/P3 = 8.2 [7.6, 8.8]
- Resemblyzer, AMI: P1 - P3 = -0.55 [-2.73, +1.66] (p 0.211, n 16): P1 ties with P3; CPU P1/P3 = 2.9 [2.5, 3.4]
- Resemblyzer, AMI: P3 - B4 = -1.90 [-5.40, +1.19] (p 0.433, n 16): P3 ties with B4; CPU B4/P3 = 24.0 [21.4, 26.6]
- ECAPA, VoxConverse: P1 - P3 = -1.72 [-2.54, -1.00] (p <0.001, n 232): P1 beats P3; CPU P3/P1 = 2.2 [2.1, 2.3]
- ECAPA, VoxConverse: P3 - B4 = -0.64 [-0.91, -0.39] (p <0.001, n 232): P3 beats B4; CPU B4/P3 = 3.5 [3.3, 3.7]
- ECAPA, AMI: P1 - P3 = -1.60 [-3.21, -0.55] (p <0.001, n 16): P1 beats P3; CPU P1/P3 = 1.8 [1.6, 2.1]
- ECAPA, AMI: P3 - B4 = -1.65 [-4.72, +0.95] (p 0.404, n 16): P3 ties with B4; CPU B4/P3 = 16.1 [14.4, 18.5]

## P2 (contingency method)

- Resemblyzer, VoxConverse: P2 - B4 = -1.30 [-1.82, -0.80] (p <0.001, n 232): P2 beats B4; CPU B4/P2 = 4.3 [4.0, 4.7]
- Resemblyzer, VoxConverse: P2 - B3 = +1.26 [-0.53, +3.07] (p 0.240, n 232): P2 ties with B3; CPU P2/B3 = 330 [306, 354]
- Resemblyzer, VoxConverse: P2 - P1 = +0.93 [+0.49, +1.41] (p <0.001, n 232): P2 loses to P1; CPU P2/P1 = 1.0 [1.0, 1.0]
- Resemblyzer, AMI: P2 - B4 = -1.77 [-4.89, +0.67] (p 0.117, n 16): P2 ties with B4; CPU B4/P2 = 4.4 [3.8, 5.0]
- Resemblyzer, AMI: P2 - B3 = +4.08 [-0.72, +9.29] (p 0.163, n 16): P2 ties with B3; CPU P2/B3 = 418 [356, 476]
- Resemblyzer, AMI: P2 - P1 = +0.68 [-0.59, +2.06] (p 0.433, n 16): P2 ties with P1; CPU P2/P1 = 1.9 [1.7, 2.0]
- ECAPA, VoxConverse: P2 - B4 = -2.10 [-2.85, -1.44] (p <0.001, n 232): P2 beats B4; CPU B4/P2 = 7.7 [7.0, 8.5]
- ECAPA, VoxConverse: P2 - B3 = +5.31 [+3.83, +6.83] (p <0.001, n 232): P2 loses to B3; CPU P2/B3 = 191 [175, 209]
- ECAPA, VoxConverse: P2 - P1 = +0.26 [-0.06, +0.61] (p 0.154, n 232): P2 ties with P1; CPU P1/P2 = 1.0 [0.985, 1.0]
- ECAPA, AMI: P2 - B4 = -2.54 [-5.38, -0.36] (p 0.005, n 16): P2 beats B4; CPU B4/P2 = 7.0 [5.8, 8.4]
- ECAPA, AMI: P2 - B3 = +2.64 [+0.12, +4.99] (p 0.051, n 16): P2 loses to B3; CPU P2/B3 = 275 [223, 338]
- ECAPA, AMI: P2 - P1 = +0.72 [+0.08, +1.53] (p 0.029, n 16): P2 loses to P1; CPU P2/P1 = 1.3 [1.2, 1.3]

## v3: gated AHC, embedding rate, fixed schedule (docs/framing.md, section 8)

Rules (fixed before the v3 results):

- **CLAIM-C**: P4 beats B3 at a hop if the 95% CI of P4 - B3 is below 0 on both datasets for one embedding.
- **CLAIM-D**: P4 matches B5 if the upper CI bound of P4 - B5 is at most +0.5 points and B5 needs at least 4 times the CPU time of P4 (the rule of CLAIM-A). It holds for an embedding and a hop if it holds on both datasets. B5 runs at hop factors 4 and 8 only (8.4).
- **CLAIM-E**: P1 beats the fixed schedule P5 if the CI of P1 - P5 is below 0.
- **Regime**: multi-stage clustering recovers at a hop if the CI of B4 - B3 is below 0 on both datasets for one embedding.
- **Headline (8.3 with 8.5)**: the headline candidate is CLAIM-D. If CLAIM-D holds at some hop for some embedding, the paper leads with gated AHC, and the main setting is the hop with the lowest dev DER of P4 (mean of the dev-selected P4 over the datasets); the other hops are the regime analysis. CLAIM-C is a reported result with a citation of Zhang et al. 2022 (checkpoint AHC). If CLAIM-D fails everywhere, the paper keeps the present framing (F3), adds E2, E3 and E5 as robustness results, and states the regime results as they are. Nothing is selected on test.

| Embedding | Dataset | P4 - B3 [95% CI] | C | P4 - B5 [95% CI] | CPU B5/P4 | D | P1 - P5 [95% CI] | P5 n | P5 re-cl. % (dev, test) | E | B4 - B3 [95% CI] | Regime |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Resemblyzer | VoxConverse | -3.91 [-5.31, -2.49] | beats | - | - | no data | -2.10 [-2.74, -1.51] | 6 | 16.8, 17.3 | beats | +2.56 [+0.64, +4.51] | B3 better |
| Resemblyzer | AMI | +6.05 [+1.30, +11.42] | loses to | - | - | no data | -2.85 [-6.16, +0.01] | 7 | 14.0, 14.6 | ties with | +5.85 [+0.25, +11.94] | B3 better |
| Resemblyzer, 1.6 s hop | VoxConverse | -1.58 [-2.57, -0.59] | beats | -0.75 [-1.04, -0.45] | 7.4x | holds | -3.71 [-4.55, -2.91] | 6 | 17.4, 18.7 | beats | +5.38 [+4.00, +6.84] | B3 better |
| Resemblyzer, 1.6 s hop | AMI | -3.52 [-7.25, +0.00] | ties with | -0.53 [-1.03, +0.03] | 6.0x | holds | -1.53 [-2.60, -0.62] | 4 | 24.6, 25.7 | beats | -0.28 [-4.30, +3.79] | ties |
| Resemblyzer, 3.2 s hop | VoxConverse | -1.08 [-1.92, -0.28] | beats | -0.49 [-0.85, -0.16] | 6.7x | holds | -4.87 [-5.75, -4.03] | 4 | 24.8, 28.5 | beats | +5.30 [+3.99, +6.62] | B3 better |
| Resemblyzer, 3.2 s hop | AMI | -5.42 [-8.33, -2.68] | beats | -0.80 [-1.40, -0.21] | 6.7x | holds | -0.84 [-2.19, +0.61] | 4 | 24.5, 26.2 | ties with | +0.44 [-3.65, +4.38] | ties |
| ECAPA | VoxConverse | -1.57 [-2.59, -0.56] | beats | - | - | no data | -2.57 [-3.36, -1.88] | 10 | 10.4, 10.6 | beats | +7.41 [+5.72, +9.13] | B3 better |
| ECAPA | AMI | +4.80 [+1.12, +8.84] | loses to | - | - | no data | -2.61 [-5.48, -0.50] | 7 | 13.9, 14.6 | beats | +5.18 [+1.70, +9.02] | B3 better |
| ECAPA, 1.6 s hop | VoxConverse | +0.34 [+0.02, +0.67] | loses to | -0.33 [-0.41, -0.25] | 6.7x | holds | -3.19 [-3.92, -2.53] | 5 | 19.6, 21.9 | beats | +7.91 [+6.57, +9.27] | B3 better |
| ECAPA, 1.6 s hop | AMI | -1.40 [-3.11, +0.01] | ties with | -1.32 [-1.80, -0.87] | 9.1x | holds | -0.62 [-1.23, +0.01] | 4 | 24.1, 25.7 | ties with | +0.26 [-2.83, +3.31] | ties |
| ECAPA, 3.2 s hop | VoxConverse | -0.28 [-0.83, +0.31] | ties with | -0.06 [-0.24, +0.15] | 7.0x | holds | -3.98 [-4.79, -3.19] | 6 | 17.6, 20.5 | beats | +6.04 [+4.81, +7.27] | B3 better |
| ECAPA, 3.2 s hop | AMI | -1.95 [-2.69, -1.21] | beats | -0.73 [-1.12, -0.36] | 14.6x | holds | -1.60 [-2.44, -0.97] | 7 | 13.7, 15.7 | beats | +2.46 [-0.35, +5.79] | ties |
| WeSpeaker | VoxConverse | +0.95 [+0.11, +1.84] | loses to | - | - | no data | -2.67 [-3.20, -2.15] | 8 | 12.5, 13.1 | beats | +8.35 [+6.85, +9.87] | B3 better |
| WeSpeaker | AMI | +5.03 [+1.27, +9.04] | loses to | - | - | no data | -2.05 [-5.02, -0.44] | 5 | 20.6, 20.2 | beats | +0.79 [-2.59, +5.28] | ties |
| WeSpeaker, 1.6 s hop | VoxConverse | +0.07 [-0.26, +0.42] | ties with | -0.11 [-0.22, +0.02] | 8.3x | holds | -3.49 [-4.21, -2.82] | 7 | 14.4, 16.4 | beats | +7.89 [+6.62, +9.19] | B3 better |
| WeSpeaker, 1.6 s hop | AMI | -4.01 [-5.17, -2.75] | beats | -0.52 [-0.76, -0.29] | 21.9x | holds | -1.25 [-2.07, -0.48] | 8 | 13.3, 13.3 | beats | +0.01 [-3.12, +3.35] | ties |
| WeSpeaker, 3.2 s hop | VoxConverse | +0.45 [+0.23, +0.68] | loses to | -0.04 [-0.17, +0.11] | 6.2x | holds | -5.19 [-6.21, -4.27] | 5 | 19.1, 23.7 | beats | +7.48 [+6.25, +8.77] | B3 better |
| WeSpeaker, 3.2 s hop | AMI | -0.27 [-0.62, +0.04] | ties with | -0.72 [-0.97, -0.48] | 10.1x | holds | -1.06 [-1.53, -0.65] | 5 | 21.5, 21.3 | beats | +2.79 [+0.41, +5.48] | B3 better |

C, E: the outcome of P4 against B3 and of P1 against P5 (beats, ties with, loses to). P5 n: the period of P5 = round(1 / r), r = the dev re-cluster rate of the dev-selected P1 of the same cell. P5 re-cl.: r on the dev subset and the re-cluster rate of P5 on test.

### Claims for each embedding and hop

- Resemblyzer, 0.4 s hop: CLAIM-C **fails**; CLAIM-D **not tested (no B5 at this hop)**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 ties with P5; regime: multi-stage clustering **does not recover**.
- Resemblyzer, 1.6 s hop: CLAIM-C **fails**; CLAIM-D **holds**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 beats P5; regime: multi-stage clustering **does not recover**.
- Resemblyzer, 3.2 s hop: CLAIM-C **holds**; CLAIM-D **holds**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 ties with P5; regime: multi-stage clustering **does not recover**.
- ECAPA, 0.4 s hop: CLAIM-C **fails**; CLAIM-D **not tested (no B5 at this hop)**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 beats P5; regime: multi-stage clustering **does not recover**.
- ECAPA, 1.6 s hop: CLAIM-C **fails**; CLAIM-D **holds**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 ties with P5; regime: multi-stage clustering **does not recover**.
- ECAPA, 3.2 s hop: CLAIM-C **fails**; CLAIM-D **holds**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 beats P5; regime: multi-stage clustering **does not recover**.
- WeSpeaker, 0.4 s hop: CLAIM-C **fails**; CLAIM-D **not tested (no B5 at this hop)**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 beats P5; regime: multi-stage clustering **does not recover**.
- WeSpeaker, 1.6 s hop: CLAIM-C **fails**; CLAIM-D **holds**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 beats P5; regime: multi-stage clustering **does not recover**.
- WeSpeaker, 3.2 s hop: CLAIM-C **fails**; CLAIM-D **holds**; CLAIM-E: VoxConverse: P1 beats P5, AMI: P1 beats P5; regime: multi-stage clustering **does not recover**.

### Headline (8.3 with 8.5)

**Lead with gated AHC (CLAIM-D).** CLAIM-D holds for: ECAPA, 1.6 s hop; ECAPA, 3.2 s hop; Resemblyzer, 1.6 s hop; Resemblyzer, 3.2 s hop; WeSpeaker, 1.6 s hop; WeSpeaker, 3.2 s hop. The gate keeps the accuracy of AHC at every step (B5) with a fraction of its compute. Present the gate as complementary to checkpoint AHC (Zhang et al. 2022): the gate reduces the number of AHC steps, checkpoint AHC the cost of each step.

- Main setting for ECAPA: hop 3.2 s (lowest mean dev DER of the dev-selected P4: 0.4 s: 10.52, 1.6 s: 10.87, 3.2 s: 10.46).
- Main setting for Resemblyzer: hop 1.6 s (lowest mean dev DER of the dev-selected P4: 0.4 s: 16.63, 1.6 s: 15.13, 3.2 s: 15.68).
- Main setting for WeSpeaker: hop 1.6 s (lowest mean dev DER of the dev-selected P4: 0.4 s: 12.20, 1.6 s: 9.05, 3.2 s: 11.45).
- CLAIM-C (a reported result; cite Zhang et al. 2022): holds for Resemblyzer, 3.2 s hop.

## CLAIM-F: the gate against fixed timers (docs/framing.md, 8.6)

Rule (fixed before the results): the gate beats a timer if the 95% CI of (gated method) - P6 is below 0 for a timer whose re-cluster rate is at least that of the gated method on test. A comparison against a timer with a lower rate reports the DER difference and the CPU ratio, and no claim follows from it. P1 is compared with the multi-stage timers (MS), P4 with the AHC timers.

| Embedding | Dataset | Gate - timer | Period (steps) | Re-cl. % gate, timer | Gate - timer [95% CI] | CPU | Result |
|---|---|---|---|---|---|---|---|
| Resemblyzer | VoxConverse | P1 - P6 60 s MS | 150 | 21.5, 1.37 | -7.06 [-8.56, -5.63] | P1/P6 60 s MS = 14.8 [13.6, 16.1] | no claim (the timer re-clusters less) |
| Resemblyzer | VoxConverse | P1 - P6 120 s MS | 300 | 21.5, 1.00 | -10.04 [-11.94, -8.18] | P1/P6 120 s MS = 19.9 [18.3, 21.6] | no claim (the timer re-clusters less) |
| Resemblyzer | VoxConverse | P1 - P6 300 s MS | 750 | 21.5, 0.82 | -14.28 [-16.49, -12.12] | P1/P6 300 s MS = 23.7 [21.7, 25.8] | no claim (the timer re-clusters less) |
| Resemblyzer | VoxConverse | P4 - P6 60 s AHC | 150 | 9.6, 1.29 | -7.93 [-9.56, -6.35] | P4/P6 60 s AHC = 7.3 [6.8, 7.8] | no claim (the timer re-clusters less) |
| Resemblyzer | VoxConverse | P4 - P6 120 s AHC | 300 | 9.6, 0.96 | -12.80 [-14.88, -10.74] | P4/P6 120 s AHC = 9.8 [9.1, 10.4] | no claim (the timer re-clusters less) |
| Resemblyzer | VoxConverse | P4 - P6 300 s AHC | 750 | 9.6, 0.76 | -19.70 [-22.23, -17.18] | P4/P6 300 s AHC = 12.4 [11.5, 13.2] | no claim (the timer re-clusters less) |
| Resemblyzer | AMI | P1 - P6 60 s MS | 150 | 11.6, 1.00 | -7.03 [-11.24, -2.87] | P1/P6 60 s MS = 6.6 [5.7, 7.5] | no claim (the timer re-clusters less) |
| Resemblyzer | AMI | P1 - P6 120 s MS | 300 | 11.6, 0.62 | -7.49 [-11.24, -3.61] | P1/P6 120 s MS = 8.4 [7.3, 9.7] | no claim (the timer re-clusters less) |
| Resemblyzer | AMI | P1 - P6 300 s MS | 750 | 11.6, 0.42 | -7.21 [-11.76, -2.79] | P1/P6 300 s MS = 9.6 [8.3, 11.1] | no claim (the timer re-clusters less) |
| Resemblyzer | AMI | P4 - P6 60 s AHC | 150 | 6.4, 0.90 | -0.71 [-2.91, +1.31] | P4/P6 60 s AHC = 5.5 [4.8, 6.2] | no claim (the timer re-clusters less) |
| Resemblyzer | AMI | P4 - P6 120 s AHC | 300 | 6.4, 0.56 | -0.95 [-3.72, +1.66] | P4/P6 120 s AHC = 7.4 [6.6, 8.5] | no claim (the timer re-clusters less) |
| Resemblyzer | AMI | P4 - P6 300 s AHC | 750 | 6.4, 0.36 | -4.70 [-8.82, -0.82] | P4/P6 300 s AHC = 9.6 [8.5, 11.0] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | VoxConverse | P1 - P6 60 s MS | 38 | 23.5, 4.96 | -7.71 [-9.13, -6.40] | P1/P6 60 s MS = 7.3 [6.6, 8.0] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | VoxConverse | P1 - P6 120 s MS | 75 | 23.5, 3.66 | -11.10 [-12.83, -9.50] | P1/P6 120 s MS = 12.3 [11.1, 13.5] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | VoxConverse | P1 - P6 300 s MS | 188 | 23.5, 2.94 | -15.79 [-17.85, -13.70] | P1/P6 300 s MS = 19.8 [17.8, 21.7] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | VoxConverse | P4 - P6 60 s AHC | 38 | 14.9, 4.92 | -9.53 [-11.00, -8.17] | P4/P6 60 s AHC = 3.7 [3.4, 4.0] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | VoxConverse | P4 - P6 120 s AHC | 75 | 14.9, 3.66 | -13.38 [-15.24, -11.62] | P4/P6 120 s AHC = 5.6 [5.1, 6.1] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | VoxConverse | P4 - P6 300 s AHC | 188 | 14.9, 2.85 | -19.40 [-21.65, -17.20] | P4/P6 300 s AHC = 8.1 [7.3, 8.9] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | AMI | P1 - P6 60 s MS | 38 | 19.7, 3.54 | -0.77 [-2.95, +2.11] | P1/P6 60 s MS = 6.0 [4.8, 7.2] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | AMI | P1 - P6 120 s MS | 75 | 19.7, 2.20 | -2.82 [-5.32, +0.03] | P1/P6 120 s MS = 10.0 [8.0, 12.0] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | AMI | P1 - P6 300 s MS | 188 | 19.7, 1.46 | -4.63 [-7.73, -1.91] | P1/P6 300 s MS = 15.6 [12.4, 18.8] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | AMI | P4 - P6 60 s AHC | 38 | 17.1, 3.44 | -1.17 [-2.66, +0.25] | P4/P6 60 s AHC = 5.1 [4.4, 5.9] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | AMI | P4 - P6 120 s AHC | 75 | 17.1, 2.17 | -2.08 [-4.61, +0.48] | P4/P6 120 s AHC = 8.3 [7.1, 9.5] | no claim (the timer re-clusters less) |
| Resemblyzer, 1.6 s hop | AMI | P4 - P6 300 s AHC | 188 | 17.1, 1.38 | -2.54 [-5.15, +0.34] | P4/P6 300 s AHC = 13.7 [11.5, 15.9] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | VoxConverse | P1 - P6 60 s MS | 19 | 27.3, 9.64 | -8.22 [-9.60, -6.92] | P1/P6 60 s MS = 4.2 [3.8, 4.6] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | VoxConverse | P1 - P6 120 s MS | 38 | 27.3, 7.14 | -10.66 [-12.39, -8.97] | P1/P6 120 s MS = 7.8 [7.0, 8.5] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | VoxConverse | P1 - P6 300 s MS | 94 | 27.3, 5.60 | -15.39 [-17.40, -13.41] | P1/P6 300 s MS = 14.7 [13.3, 16.2] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | VoxConverse | P4 - P6 60 s AHC | 19 | 17.0, 9.64 | -10.14 [-11.58, -8.80] | P4/P6 60 s AHC = 1.8 [1.7, 1.9] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | VoxConverse | P4 - P6 120 s AHC | 38 | 17.0, 7.14 | -13.64 [-15.44, -11.90] | P4/P6 120 s AHC = 2.6 [2.4, 2.8] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | VoxConverse | P4 - P6 300 s AHC | 94 | 17.0, 5.60 | -18.81 [-20.91, -16.72] | P4/P6 300 s AHC = 3.6 [3.3, 3.9] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | AMI | P1 - P6 60 s MS | 19 | 22.5, 6.87 | -2.41 [-4.42, -0.45] | P1/P6 60 s MS = 3.5 [3.0, 4.1] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | AMI | P1 - P6 120 s MS | 38 | 22.5, 4.24 | -4.21 [-7.75, -0.88] | P1/P6 120 s MS = 6.9 [6.0, 7.9] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | AMI | P1 - P6 300 s MS | 94 | 22.5, 2.75 | -3.83 [-7.42, -0.52] | P1/P6 300 s MS = 12.7 [10.9, 14.4] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | AMI | P4 - P6 60 s AHC | 19 | 16.1, 6.79 | -2.59 [-4.00, -1.16] | P4/P6 60 s AHC = 2.4 [2.0, 2.7] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | AMI | P4 - P6 120 s AHC | 38 | 16.1, 4.21 | -4.91 [-7.03, -2.67] | P4/P6 120 s AHC = 4.0 [3.4, 4.6] | no claim (the timer re-clusters less) |
| Resemblyzer, 3.2 s hop | AMI | P4 - P6 300 s AHC | 94 | 16.1, 2.66 | -6.54 [-10.29, -3.04] | P4/P6 300 s AHC = 7.2 [6.0, 8.2] | no claim (the timer re-clusters less) |
| ECAPA | VoxConverse | P1 - P6 60 s MS | 150 | 12.3, 1.37 | -9.09 [-10.52, -7.74] | P1/P6 60 s MS = 9.0 [8.1, 9.9] | no claim (the timer re-clusters less) |
| ECAPA | VoxConverse | P1 - P6 120 s MS | 300 | 12.3, 1.00 | -12.55 [-14.24, -10.92] | P1/P6 120 s MS = 12.2 [11.0, 13.4] | no claim (the timer re-clusters less) |
| ECAPA | VoxConverse | P1 - P6 300 s MS | 750 | 12.3, 0.82 | -17.92 [-19.99, -15.89] | P1/P6 300 s MS = 14.8 [13.4, 16.3] | no claim (the timer re-clusters less) |
| ECAPA | VoxConverse | P4 - P6 60 s AHC | 150 | 5.0, 1.29 | -11.93 [-13.50, -10.44] | P4/P6 60 s AHC = 3.6 [3.2, 4.0] | no claim (the timer re-clusters less) |
| ECAPA | VoxConverse | P4 - P6 120 s AHC | 300 | 5.0, 0.96 | -17.28 [-19.26, -15.40] | P4/P6 120 s AHC = 4.7 [4.2, 5.2] | no claim (the timer re-clusters less) |
| ECAPA | VoxConverse | P4 - P6 300 s AHC | 750 | 5.0, 0.76 | -25.60 [-28.08, -23.24] | P4/P6 300 s AHC = 5.8 [5.2, 6.5] | no claim (the timer re-clusters less) |
| ECAPA | AMI | P1 - P6 60 s MS | 150 | 11.2, 1.00 | -5.07 [-8.32, -2.20] | P1/P6 60 s MS = 6.6 [5.3, 8.0] | no claim (the timer re-clusters less) |
| ECAPA | AMI | P1 - P6 120 s MS | 300 | 11.2, 0.62 | -4.56 [-6.99, -2.26] | P1/P6 120 s MS = 8.5 [6.8, 10.5] | no claim (the timer re-clusters less) |
| ECAPA | AMI | P1 - P6 300 s MS | 750 | 11.2, 0.43 | -6.50 [-10.09, -3.14] | P1/P6 300 s MS = 10.0 [8.1, 12.3] | no claim (the timer re-clusters less) |
| ECAPA | AMI | P4 - P6 60 s AHC | 150 | 5.7, 0.90 | -0.42 [-1.77, +0.84] | P4/P6 60 s AHC = 4.7 [3.7, 5.7] | no claim (the timer re-clusters less) |
| ECAPA | AMI | P4 - P6 120 s AHC | 300 | 5.7, 0.56 | -3.35 [-6.02, -0.90] | P4/P6 120 s AHC = 6.2 [4.9, 7.5] | no claim (the timer re-clusters less) |
| ECAPA | AMI | P4 - P6 300 s AHC | 750 | 5.7, 0.36 | -9.73 [-14.54, -5.48] | P4/P6 300 s AHC = 8.0 [6.3, 9.7] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | VoxConverse | P1 - P6 60 s MS | 38 | 23.2, 4.96 | -8.16 [-9.37, -7.02] | P1/P6 60 s MS = 6.9 [6.3, 7.5] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | VoxConverse | P1 - P6 120 s MS | 75 | 23.2, 3.67 | -11.77 [-13.37, -10.26] | P1/P6 120 s MS = 11.6 [10.6, 12.7] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | VoxConverse | P1 - P6 300 s MS | 188 | 23.2, 2.95 | -16.70 [-18.71, -14.76] | P1/P6 300 s MS = 18.9 [17.3, 20.7] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | VoxConverse | P4 - P6 60 s AHC | 38 | 16.7, 4.92 | -9.98 [-11.46, -8.53] | P4/P6 60 s AHC = 3.8 [3.5, 4.2] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | VoxConverse | P4 - P6 120 s AHC | 75 | 16.7, 3.66 | -14.33 [-16.20, -12.51] | P4/P6 120 s AHC = 5.4 [4.9, 5.9] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | VoxConverse | P4 - P6 300 s AHC | 188 | 16.7, 2.86 | -21.19 [-23.58, -18.89] | P4/P6 300 s AHC = 8.2 [7.4, 9.0] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | AMI | P1 - P6 60 s MS | 38 | 18.9, 3.53 | -2.61 [-4.05, -1.26] | P1/P6 60 s MS = 5.5 [4.5, 6.6] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | AMI | P1 - P6 120 s MS | 75 | 18.9, 2.20 | -3.99 [-6.34, -1.91] | P1/P6 120 s MS = 9.3 [7.6, 11.2] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | AMI | P1 - P6 300 s MS | 188 | 18.9, 1.46 | -5.80 [-8.02, -3.67] | P1/P6 300 s MS = 14.7 [12.0, 17.7] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | AMI | P4 - P6 60 s AHC | 38 | 10.9, 3.45 | +0.48 [-0.92, +1.87] | P4/P6 60 s AHC = 3.3 [2.5, 3.9] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | AMI | P4 - P6 120 s AHC | 75 | 10.9, 2.17 | -1.99 [-4.49, +0.48] | P4/P6 120 s AHC = 5.2 [4.1, 6.2] | no claim (the timer re-clusters less) |
| ECAPA, 1.6 s hop | AMI | P4 - P6 300 s AHC | 188 | 10.9, 1.38 | -5.26 [-8.94, -1.84] | P4/P6 300 s AHC = 8.5 [6.5, 10.3] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | VoxConverse | P1 - P6 60 s MS | 19 | 18.6, 9.64 | -7.47 [-8.59, -6.40] | P1/P6 60 s MS = 2.9 [2.6, 3.2] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | VoxConverse | P1 - P6 120 s MS | 38 | 18.6, 7.15 | -10.64 [-12.11, -9.23] | P1/P6 120 s MS = 5.4 [4.9, 6.0] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | VoxConverse | P1 - P6 300 s MS | 94 | 18.6, 5.60 | -15.37 [-17.20, -13.57] | P1/P6 300 s MS = 9.8 [8.7, 10.9] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | VoxConverse | P4 - P6 60 s AHC | 19 | 15.3, 9.64 | -9.80 [-11.02, -8.62] | P4/P6 60 s AHC = 1.7 [1.5, 1.8] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | VoxConverse | P4 - P6 120 s AHC | 38 | 15.3, 7.15 | -14.01 [-15.66, -12.45] | P4/P6 120 s AHC = 2.3 [2.1, 2.5] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | VoxConverse | P4 - P6 300 s AHC | 94 | 15.3, 5.60 | -19.73 [-21.79, -17.73] | P4/P6 300 s AHC = 3.1 [2.9, 3.4] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | AMI | P1 - P6 60 s MS | 19 | 12.4, 6.87 | -2.54 [-3.68, -1.48] | P1/P6 60 s MS = 1.9 [1.6, 2.3] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | AMI | P1 - P6 120 s MS | 38 | 12.4, 4.24 | -3.87 [-5.54, -2.32] | P1/P6 120 s MS = 3.5 [2.9, 4.3] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | AMI | P1 - P6 300 s MS | 94 | 12.4, 2.75 | -5.20 [-7.44, -3.17] | P1/P6 300 s MS = 6.5 [5.2, 8.1] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | AMI | P4 - P6 60 s AHC | 19 | 7.3, 6.78 | -1.64 [-2.67, -0.68] | P4/P6 60 s AHC = 1.0 [0.815, 1.3] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | AMI | P4 - P6 120 s AHC | 38 | 7.3, 4.21 | -3.46 [-5.34, -1.71] | P4/P6 120 s AHC = 1.8 [1.4, 2.1] | no claim (the timer re-clusters less) |
| ECAPA, 3.2 s hop | AMI | P4 - P6 300 s AHC | 94 | 7.3, 2.66 | -7.09 [-10.14, -4.27] | P4/P6 300 s AHC = 3.0 [2.3, 3.6] | no claim (the timer re-clusters less) |
| WeSpeaker | VoxConverse | P1 - P6 60 s MS | 150 | 15.2, 1.37 | -9.79 [-11.18, -8.46] | P1/P6 60 s MS = 10.3 [9.5, 11.2] | no claim (the timer re-clusters less) |
| WeSpeaker | VoxConverse | P1 - P6 120 s MS | 300 | 15.2, 1.00 | -13.77 [-15.60, -11.97] | P1/P6 120 s MS = 13.8 [12.7, 15.1] | no claim (the timer re-clusters less) |
| WeSpeaker | VoxConverse | P1 - P6 300 s MS | 750 | 15.2, 0.82 | -18.93 [-21.11, -16.77] | P1/P6 300 s MS = 16.7 [15.3, 18.2] | no claim (the timer re-clusters less) |
| WeSpeaker | VoxConverse | P4 - P6 60 s AHC | 150 | 6.1, 1.29 | -10.50 [-12.10, -8.96] | P4/P6 60 s AHC = 4.8 [4.3, 5.4] | no claim (the timer re-clusters less) |
| WeSpeaker | VoxConverse | P4 - P6 120 s AHC | 300 | 6.1, 0.96 | -16.30 [-18.36, -14.33] | P4/P6 120 s AHC = 6.4 [5.7, 7.1] | no claim (the timer re-clusters less) |
| WeSpeaker | VoxConverse | P4 - P6 300 s AHC | 750 | 6.1, 0.76 | -24.90 [-27.45, -22.44] | P4/P6 300 s AHC = 8.0 [7.1, 8.9] | no claim (the timer re-clusters less) |
| WeSpeaker | AMI | P1 - P6 60 s MS | 150 | 14.9, 1.00 | -3.64 [-5.55, -1.86] | P1/P6 60 s MS = 8.7 [7.3, 10.2] | no claim (the timer re-clusters less) |
| WeSpeaker | AMI | P1 - P6 120 s MS | 300 | 14.9, 0.62 | -4.45 [-7.14, -2.09] | P1/P6 120 s MS = 11.2 [9.4, 13.3] | no claim (the timer re-clusters less) |
| WeSpeaker | AMI | P1 - P6 300 s MS | 750 | 14.9, 0.43 | -6.62 [-9.13, -4.22] | P1/P6 300 s MS = 13.2 [11.0, 15.6] | no claim (the timer re-clusters less) |
| WeSpeaker | AMI | P4 - P6 60 s AHC | 150 | 8.4, 0.90 | +1.05 [-0.43, +2.44] | P4/P6 60 s AHC = 7.2 [5.8, 8.6] | no claim (the timer re-clusters less) |
| WeSpeaker | AMI | P4 - P6 120 s AHC | 300 | 8.4, 0.56 | -0.83 [-3.73, +1.78] | P4/P6 120 s AHC = 9.8 [7.9, 11.7] | no claim (the timer re-clusters less) |
| WeSpeaker | AMI | P4 - P6 300 s AHC | 750 | 8.4, 0.36 | -5.89 [-9.52, -2.35] | P4/P6 300 s AHC = 12.9 [10.4, 15.5] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | VoxConverse | P1 - P6 60 s MS | 38 | 17.1, 4.96 | -8.49 [-9.67, -7.33] | P1/P6 60 s MS = 5.1 [4.6, 5.5] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | VoxConverse | P1 - P6 120 s MS | 75 | 17.1, 3.67 | -12.26 [-13.86, -10.68] | P1/P6 120 s MS = 8.5 [7.7, 9.3] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | VoxConverse | P1 - P6 300 s MS | 188 | 17.1, 2.95 | -16.75 [-18.77, -14.76] | P1/P6 300 s MS = 13.7 [12.4, 15.0] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | VoxConverse | P4 - P6 60 s AHC | 38 | 13.9, 4.92 | -10.90 [-12.23, -9.64] | P4/P6 60 s AHC = 3.1 [2.8, 3.5] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | VoxConverse | P4 - P6 120 s AHC | 75 | 13.9, 3.66 | -15.02 [-16.81, -13.30] | P4/P6 120 s AHC = 4.8 [4.3, 5.2] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | VoxConverse | P4 - P6 300 s AHC | 188 | 13.9, 2.86 | -21.68 [-23.95, -19.48] | P4/P6 300 s AHC = 7.1 [6.4, 7.9] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | AMI | P1 - P6 60 s MS | 38 | 9.7, 3.53 | -2.07 [-3.33, -0.83] | P1/P6 60 s MS = 2.8 [2.4, 3.3] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | AMI | P1 - P6 120 s MS | 75 | 9.7, 2.20 | -3.24 [-5.20, -1.49] | P1/P6 120 s MS = 4.6 [3.9, 5.5] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | AMI | P1 - P6 300 s MS | 188 | 9.7, 1.46 | -6.90 [-9.89, -4.08] | P1/P6 300 s MS = 7.2 [6.1, 8.5] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | AMI | P4 - P6 60 s AHC | 38 | 5.1, 3.45 | -1.33 [-2.30, -0.49] | P4/P6 60 s AHC = 1.4 [1.1, 1.6] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | AMI | P4 - P6 120 s AHC | 75 | 5.1, 2.17 | -3.16 [-5.34, -1.19] | P4/P6 120 s AHC = 2.2 [1.8, 2.6] | no claim (the timer re-clusters less) |
| WeSpeaker, 1.6 s hop | AMI | P4 - P6 300 s AHC | 188 | 5.1, 1.38 | -7.25 [-10.60, -4.27] | P4/P6 300 s AHC = 3.6 [3.0, 4.3] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | VoxConverse | P1 - P6 60 s MS | 19 | 21.6, 9.64 | -8.22 [-9.42, -7.10] | P1/P6 60 s MS = 3.5 [3.2, 3.9] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | VoxConverse | P1 - P6 120 s MS | 38 | 21.6, 7.14 | -11.16 [-12.70, -9.72] | P1/P6 120 s MS = 6.5 [5.9, 7.1] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | VoxConverse | P1 - P6 300 s MS | 94 | 21.6, 5.60 | -15.87 [-17.76, -14.02] | P1/P6 300 s MS = 12.4 [11.1, 13.6] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | VoxConverse | P4 - P6 60 s AHC | 19 | 16.6, 9.64 | -9.72 [-11.07, -8.46] | P4/P6 60 s AHC = 1.6 [1.4, 1.8] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | VoxConverse | P4 - P6 120 s AHC | 38 | 16.6, 7.14 | -13.84 [-15.60, -12.18] | P4/P6 120 s AHC = 2.7 [2.4, 2.9] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | VoxConverse | P4 - P6 300 s AHC | 94 | 16.6, 5.60 | -19.54 [-21.71, -17.45] | P4/P6 300 s AHC = 3.7 [3.4, 4.1] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | AMI | P1 - P6 60 s MS | 19 | 15.9, 6.87 | -2.03 [-3.15, -0.88] | P1/P6 60 s MS = 2.4 [2.1, 2.8] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | AMI | P1 - P6 120 s MS | 38 | 15.9, 4.24 | -3.63 [-5.58, -1.76] | P1/P6 120 s MS = 4.5 [3.8, 5.2] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | AMI | P1 - P6 300 s MS | 94 | 15.9, 2.75 | -6.91 [-10.02, -4.11] | P1/P6 300 s MS = 8.1 [6.9, 9.5] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | AMI | P4 - P6 60 s AHC | 19 | 9.5, 6.78 | -1.30 [-2.41, -0.26] | P4/P6 60 s AHC = 1.5 [1.2, 1.7] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | AMI | P4 - P6 120 s AHC | 38 | 9.5, 4.21 | -3.15 [-5.16, -1.29] | P4/P6 120 s AHC = 2.5 [2.1, 2.9] | no claim (the timer re-clusters less) |
| WeSpeaker, 3.2 s hop | AMI | P4 - P6 300 s AHC | 94 | 9.5, 2.66 | -6.67 [-10.48, -3.32] | P4/P6 300 s AHC = 4.5 [3.7, 5.3] | no claim (the timer re-clusters less) |

- CLAIM-F holds for: no embedding set (0 of 108 comparisons have an eligible timer).

## Caveats

- resemblyzer/voxconverse: the dev-selected P4 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- resemblyzer/ami: the dev-selected P2 vote threshold 0.8 is on the high edge of its grid. The best value can be outside the grid.
- resemblyzer_h4/voxconverse: the dev-selected P1 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- resemblyzer_h4/ami: the dev-selected P1 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- ecapa/ami: the dev-selected P2 vote threshold 0.8 is on the high edge of its grid. The best value can be outside the grid.
- ecapa/ami: the dev-selected P4 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- ecapa_h4/ami: the dev-selected P4 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- ecapa_h8/voxconverse: the dev-selected P1 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- ecapa_h8/ami: the dev-selected P1 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- ecapa_h8/ami: the dev-selected P4 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- wespeaker/voxconverse: the dev-selected P4 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- wespeaker_h4/ami: the dev-selected P1 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- wespeaker_h4/ami: the dev-selected P4 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- wespeaker_h8/voxconverse: the dev-selected P1 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
- wespeaker_h8/ami: the dev-selected P4 vote threshold 0.0 is on the low edge of its grid. The best value can be outside the grid.
