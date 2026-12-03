# Results summary

**QUICK run** (a few files, first part of each file only). Use these numbers only to check that the pipeline works.

Oracle VAD. DER in percent, overlapped speech scored. 
Thresholds were selected on the dev split; the P1 row marked * has the vote threshold with the lowest causal DER on the dev subset.

## voxconverse test, resemblyzer embeddings

| Method | Tag | DER final | DER causal | CPU ms/step | Re-cluster % | CPU s / audio h | Spk count OK % | Files |
|---|---|---|---|---|---|---|---|---|
| B1 AHC (offline) | `B1_thr0.35` | 13.66 | - | - | - | 1.3 | 0 | 3 |
| B2 spectral (offline) | `B2_fb0.35` | 28.18 | - | - | - | 93.3 | 0 | 3 |
| B3 naive online | `B3_thr0.75` | 35.34 | 35.34 | 0.050 | 0.0 | 0.4 | 0 | 3 |
| B4 multi-stage (streaming) | `B4_fb0.35_L50_U1100_U2600` | 8.35 | 19.47 | 55.941 | 100.0 | 476.2 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) * | `P1_thr0.6_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600` | 8.35 | 19.94 | 8.386 | 14.9 | 71.4 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) | `P1_thr0.8_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600` | 8.35 | 20.91 | 9.433 | 17.6 | 80.3 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) | `P1_thr0.9_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600` | 8.35 | 20.23 | 10.007 | 18.8 | 85.2 | 33 | 3 |

## ami test, resemblyzer embeddings

| Method | Tag | DER final | DER causal | DER final (collar 0) | DER causal (collar 0) | CPU ms/step | Re-cluster % | CPU s / audio h | Spk count OK % | Files |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 AHC (offline) | `B1_thr0.4` | 34.25 | - | 39.09 | - | - | - | 0.5 | 0 | 3 |
| B2 spectral (offline) | `B2_fb0.4` | 33.63 | - | 37.02 | - | - | - | 46.6 | 0 | 3 |
| B3 naive online | `B3_thr0.7` | 39.93 | 39.93 | 44.90 | 44.90 | 0.049 | 0.0 | 0.3 | 33 | 3 |
| B4 multi-stage (streaming) | `B4_fb0.4_L50_U1100_U2600` | 20.42 | 36.56 | 25.60 | 41.33 | 54.838 | 100.0 | 342.6 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) | `P1_thr0.6_fb0.4_sim0.6_RNone_W600_k10_L50_U1100_U2600` | 20.62 | 39.12 | 25.79 | 44.14 | 9.192 | 17.2 | 57.4 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) * | `P1_thr0.8_fb0.4_sim0.6_RNone_W600_k10_L50_U1100_U2600` | 20.62 | 36.74 | 25.79 | 41.62 | 14.238 | 25.8 | 89.0 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) | `P1_thr0.9_fb0.4_sim0.6_RNone_W600_k10_L50_U1100_U2600` | 20.62 | 36.24 | 25.76 | 41.05 | 18.807 | 32.7 | 117.5 | 33 | 3 |

## voxconverse test, ecapa embeddings

| Method | Tag | DER final | DER causal | CPU ms/step | Re-cluster % | CPU s / audio h | Spk count OK % | Files |
|---|---|---|---|---|---|---|---|---|
| B1 AHC (offline) | `B1_thr0.8` | 1.01 | - | - | - | 0.8 | 0 | 3 |
| B2 spectral (offline) | `B2_fb0.8` | 28.18 | - | - | - | 95.8 | 0 | 3 |
| B3 naive online | `B3_thr0.25` | 1.87 | 1.87 | 0.042 | 0.0 | 0.4 | 0 | 3 |
| B4 multi-stage (streaming) | `B4_fb0.8_L50_U1100_U2600` | 3.72 | 21.80 | 58.799 | 100.0 | 500.3 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) * | `P1_thr0.6_fb0.8_sim0.2_RNone_W600_k10_L50_U1100_U2600` | 3.67 | 12.45 | 4.723 | 8.5 | 40.2 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) | `P1_thr0.8_fb0.8_sim0.2_RNone_W600_k10_L50_U1100_U2600` | 3.67 | 20.95 | 7.072 | 12.2 | 60.2 | 33 | 3 |
| P1 kNN-gated multi-stage (streaming) | `P1_thr0.9_fb0.8_sim0.2_RNone_W600_k10_L50_U1100_U2600` | 3.67 | 18.11 | 9.590 | 15.4 | 81.6 | 33 | 3 |

## ami test, ecapa embeddings

| Method | Tag | DER final | DER causal | DER final (collar 0) | DER causal (collar 0) | CPU ms/step | Re-cluster % | CPU s / audio h | Spk count OK % | Files |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 AHC (offline) | `B1_thr0.8` | 22.73 | - | 28.81 | - | - | - | 0.5 | 0 | 3 |
| B2 spectral (offline) | `B2_fb0.8` | 33.63 | - | 37.02 | - | - | - | 34.2 | 0 | 3 |
| B3 naive online | `B3_thr0.15` | 16.48 | 16.48 | 21.26 | 21.26 | 0.042 | 0.0 | 0.3 | 33 | 3 |
| B4 multi-stage (streaming) | `B4_fb0.8_L50_U1100_U2600` | 19.10 | 27.08 | 23.85 | 32.47 | 56.635 | 100.0 | 352.9 | 0 | 3 |
| P1 kNN-gated multi-stage (streaming) * | `P1_thr0.6_fb0.8_sim0.2_RNone_W600_k10_L50_U1100_U2600` | 18.68 | 21.62 | 23.46 | 27.35 | 8.440 | 16.5 | 52.6 | 0 | 3 |
| P1 kNN-gated multi-stage (streaming) | `P1_thr0.8_fb0.8_sim0.2_RNone_W600_k10_L50_U1100_U2600` | 18.68 | 23.51 | 23.46 | 29.17 | 9.495 | 19.6 | 59.2 | 0 | 3 |
| P1 kNN-gated multi-stage (streaming) | `P1_thr0.9_fb0.8_sim0.2_RNone_W600_k10_L50_U1100_U2600` | 18.68 | 23.46 | 23.46 | 29.05 | 10.011 | 23.4 | 62.4 | 0 | 3 |

CPU time: `time.process_time`, one thread per worker. CPU ms/step is for streaming methods only. Offline methods report CPU seconds per audio hour.
