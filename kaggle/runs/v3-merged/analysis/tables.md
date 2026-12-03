# Paper tables

Source: `kaggle/runs/v3-merged/results`. Bootstrap: 10000 resamples, seed 0.

Warnings:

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

### Table 1: Streaming methods, causal DER and compute

| Set | Emb. | Method | DER | ms/step | Saving | Re-cl. % |
|---|---|---|---:|---:|---:|---:|
| VoxC. | Res. | B3 online | 20.34 | 0.051 | 1432× | 0.0 |
| VoxC. | Res. | B4 multi-st. | 20.90 | 73.6 | 1.0× | 100.0 |
| VoxC. | Res. | P1 (ours)* | 18.95 | 16.8 | 4.4× | 21.5 |
| VoxC. | Res. | P2* | 19.78 | 16.9 | 4.3× | 21.4 |
| VoxC. | Res. | P3* | 19.76 | 8.97 | 8.2× | 12.4 |
| VoxC. | Res. | P4 gated AHC* | 14.93 | 3.54 | 20.8× | 9.6 |
| VoxC. | Res. | P5 fixed | 20.71 | 12.4 | 5.9× | 17.3 |
| -- |
| VoxC. | ECAPA | B3 online | 9.85 | 0.050 | 1478× | 0.0 |
| VoxC. | ECAPA | B4 multi-st. | 16.89 | 73.9 | 1.0× | 100.0 |
| VoxC. | ECAPA | P1 (ours)* | 14.97 | 9.59 | 7.7× | 12.3 |
| VoxC. | ECAPA | P2* | 15.02 | 9.56 | 7.7× | 12.0 |
| VoxC. | ECAPA | P3* | 16.19 | 20.9 | 3.5× | 30.9 |
| VoxC. | ECAPA | P4 gated AHC* | 8.25 | 1.49 | 49.8× | 5.0 |
| VoxC. | ECAPA | P5 fixed | 16.83 | 7.42 | 10.0× | 10.6 |
| -- |
| VoxC. | WeSp. | B3 online | 6.87 | 0.051 | 1411× | 0.0 |
| VoxC. | WeSp. | B4 multi-st. | 16.33 | 72.1 | 1.0× | 100.0 |
| VoxC. | WeSp. | P1 (ours)* | 14.02 | 11.7 | 6.2× | 15.2 |
| VoxC. | WeSp. | P3* | 14.56 | 16.5 | 4.4× | 21.2 |
| VoxC. | WeSp. | P4 gated AHC* | 8.80 | 2.31 | 31.2× | 6.1 |
| VoxC. | WeSp. | P5 fixed | 16.23 | 9.62 | 7.5× | 13.1 |
| -- |
| AMI | Res. | B3 online | 31.81 | 0.040 | 1822× | 0.0 |
| AMI | Res. | B4 multi-st. | 37.80 | 73.0 | 1.0× | 100.0 |
| AMI | Res. | P1 (ours)* | 35.50 | 8.92 | 8.2× | 11.6 |
| AMI | Res. | P2* | 35.99 | 16.7 | 4.4× | 21.7 |
| AMI | Res. | P3* | 35.53 | 3.04 | 24.0× | 3.8 |
| AMI | Res. | P4 gated AHC* | 38.25 | 2.96 | 24.6× | 6.4 |
| AMI | Res. | P5 fixed | 38.22 | 10.7 | 6.8× | 14.6 |
| -- |
| AMI | ECAPA | B3 online | 15.26 | 0.040 | 1917× | 0.0 |
| AMI | ECAPA | B4 multi-st. | 20.10 | 76.5 | 1.0× | 100.0 |
| AMI | ECAPA | P1 (ours)* | 17.13 | 8.78 | 8.7× | 11.2 |
| AMI | ECAPA | P2* | 17.71 | 11.0 | 7.0× | 14.3 |
| AMI | ECAPA | P3* | 18.42 | 4.75 | 16.1× | 6.4 |
| AMI | ECAPA | P4 gated AHC* | 20.37 | 2.13 | 35.9× | 5.7 |
| AMI | ECAPA | P5 fixed | 19.70 | 10.8 | 7.1× | 14.6 |
| -- |
| AMI | WeSp. | B3 online | 17.40 | 0.045 | 1735× | 0.0 |
| AMI | WeSp. | B4 multi-st. | 18.24 | 78.6 | 1.0× | 100.0 |
| AMI | WeSp. | P1 (ours)* | 15.78 | 12.3 | 6.4× | 14.9 |
| AMI | WeSp. | P3* | 17.32 | 10.2 | 7.7× | 12.1 |
| AMI | WeSp. | P4 gated AHC* | 23.10 | 3.90 | 20.2× | 8.4 |
| AMI | WeSp. | P5 fixed | 17.93 | 16.4 | 4.8× | 20.2 |

Test sets. DER: causal (online) DER in %, collar 0.25 s. ms/step: CPU ms per embedding. Saving: CPU time of B4 divided by that of the method. Re-cl.: share of steps with a full re-cluster. * dev-selected vote threshold. VoxC.: VoxConverse; Res.: Resemblyzer.

### Table 2: VoxConverse test, Resemblyzer embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 12.65 | n/a | n/a | 2.2 | 12 | 232 |
| B2 spectral | n/a | 17.03 | n/a | n/a | 46.2 | 23 | 232 |
| B3 online | 20.34 | 20.34 | 0.0 | 0.051 | 0.4 | 14 | 232 |
| B4 multi-st. | 20.90 | 24.09† | 100.0 | 73.6 | 593.1 | 18 | 232 |
| P1 (ours)* | 18.95 | 23.88† | 21.5 | 16.8 | 135.2 | 22 | 232 |
| P2* | 19.78 | 23.66† | 21.4 | 16.9 | 136.5 | 21 | 232 |
| P3* | 19.76 | 24.01† | 12.4 | 8.97 | 72.3 | 20 | 232 |
| P4 gated AHC* | 14.93 | 15.28† | 9.6 | 3.54 | 28.5 | 14 | 232 |
| P5 fixed | 20.71 | 23.97† | 17.3 | 12.4 | 99.8 | 20 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P2: kNN-gated B3 + B4; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.4, P2 vote threshold 0.3, P3 gate similarity 0.75, P4 vote threshold 0.0).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 3: VoxConverse test, Resemblyzer, 1.6 s hop embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 10.58 | n/a | n/a | 0.2 | 20 | 232 |
| B3 online | 13.95 | 13.95 | 0.0 | 0.055 | 0.1 | 23 | 232 |
| B4 multi-st. | 20.21 | 22.72† | 100.0 | 61.2 | 131.8 | 22 | 232 |
| P1 (ours)* | 18.59 | 21.80† | 23.5 | 13.9 | 30.0 | 24 | 232 |
| P3* | 19.42 | 22.66† | 33.8 | 21.0 | 45.1 | 22 | 232 |
| P4 gated AHC* | 10.79 | 10.66† | 14.9 | 2.44 | 5.3 | 20 | 232 |
| B5 str. AHC | 11.87 | 10.70† | 100.0 | 18.0 | 38.7 | 19 | 232 |
| P5 fixed | 21.01 | 22.65† | 18.7 | 10.4 | 22.3 | 21 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.0, P3 gate similarity 0.85, P4 vote threshold 0.5).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 4: VoxConverse test, Resemblyzer, 3.2 s hop embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 10.71 | n/a | n/a | 0.1 | 26 | 232 |
| B3 online | 12.93 | 12.93 | 0.0 | 0.053 | 0.1 | 21 | 232 |
| B4 multi-st. | 20.53 | 19.13† | 100.0 | 43.8 | 48.0 | 23 | 232 |
| P1 (ours)* | 19.35 | 18.84† | 27.3 | 10.7 | 11.7 | 22 | 232 |
| P3* | 19.80 | 19.32† | 20.9 | 9.91 | 10.9 | 21 | 232 |
| P4 gated AHC* | 11.17 | 10.76† | 17.0 | 0.918 | 1.0 | 23 | 232 |
| B5 str. AHC | 11.53 | 10.71† | 100.0 | 6.17 | 6.8 | 23 | 232 |
| P5 fixed | 22.66 | 19.11† | 28.5 | 11.5 | 12.6 | 22 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.6, P3 gate similarity 0.85, P4 vote threshold 0.3).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 5: VoxConverse test, ECAPA embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 5.97 | n/a | n/a | 1.8 | 31 | 232 |
| B2 spectral | n/a | 12.46 | n/a | n/a | 46.3 | 31 | 232 |
| B3 online | 9.85 | 9.85 | 0.0 | 0.050 | 0.4 | 25 | 232 |
| B4 multi-st. | 16.89 | 18.86† | 100.0 | 73.9 | 595.3 | 28 | 232 |
| P1 (ours)* | 14.97 | 17.33† | 12.3 | 9.59 | 77.3 | 29 | 232 |
| P2* | 15.02 | 17.44† | 12.0 | 9.56 | 77.0 | 25 | 232 |
| P3* | 16.19 | 18.76† | 30.9 | 20.9 | 168.7 | 27 | 232 |
| P4 gated AHC* | 8.25 | 8.52† | 5.0 | 1.49 | 12.0 | 33 | 232 |
| P5 fixed | 16.83 | 18.65† | 10.6 | 7.42 | 59.8 | 31 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P2: kNN-gated B3 + B4; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.6, P2 vote threshold 0.5, P3 gate similarity 0.55, P4 vote threshold 0.5).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 6: VoxConverse test, ECAPA, 1.6 s hop embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 6.29 | n/a | n/a | 0.2 | 25 | 232 |
| B3 online | 5.98 | 5.98 | 0.0 | 0.052 | 0.1 | 33 | 232 |
| B4 multi-st. | 15.60 | 14.95† | 100.0 | 56.4 | 121.3 | 30 | 232 |
| P1 (ours)* | 14.09 | 14.23† | 23.2 | 12.3 | 26.5 | 29 | 232 |
| P3* | 14.76 | 14.62† | 23.5 | 14.0 | 30.2 | 29 | 232 |
| P4 gated AHC* | 6.02 | 6.24† | 16.7 | 2.15 | 4.6 | 31 | 232 |
| B5 str. AHC | 6.41 | 6.35† | 100.0 | 14.5 | 31.2 | 29 | 232 |
| P5 fixed | 16.57 | 15.04† | 21.9 | 11.8 | 25.4 | 29 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.8, P3 gate similarity 0.55, P4 vote threshold 0.8).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 7: VoxConverse test, ECAPA, 3.2 s hop embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 6.66 | n/a | n/a | 0.0 | 34 | 232 |
| B3 online | 6.62 | 6.62 | 0.0 | 0.053 | 0.1 | 22 | 232 |
| B4 multi-st. | 16.07 | 13.39† | 100.0 | 42.8 | 46.9 | 35 | 232 |
| P1 (ours)* | 15.33 | 12.71† | 18.6 | 7.18 | 7.9 | 37 | 232 |
| P3* | 15.27 | 12.99† | 20.0 | 9.43 | 10.3 | 37 | 232 |
| P4 gated AHC* | 6.72 | 6.47† | 15.3 | 0.753 | 0.8 | 38 | 232 |
| B5 str. AHC | 6.80 | 6.66† | 100.0 | 5.26 | 5.8 | 39 | 232 |
| P5 fixed | 18.29 | 13.55† | 20.5 | 7.43 | 8.1 | 28 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.0, P3 gate similarity 0.55, P4 vote threshold 0.6).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 8: VoxConverse test, WeSpeaker embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 6.47 | n/a | n/a | 2.4 | 30 | 232 |
| B3 online | 6.87 | 6.87 | 0.0 | 0.051 | 0.4 | 35 | 232 |
| B4 multi-st. | 16.33 | 18.13† | 100.0 | 72.1 | 580.4 | 28 | 232 |
| P1 (ours)* | 14.02 | 16.53† | 15.2 | 11.7 | 93.9 | 31 | 232 |
| P3* | 14.56 | 17.49† | 21.2 | 16.5 | 132.9 | 26 | 232 |
| P4 gated AHC* | 8.80 | 9.35† | 6.1 | 2.31 | 18.6 | 28 | 232 |
| P5 fixed | 16.23 | 18.13† | 13.1 | 9.62 | 77.5 | 27 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.6, P3 gate similarity 0.55, P4 vote threshold 0.0).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 9: VoxConverse test, WeSpeaker, 1.6 s hop embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 5.53 | n/a | n/a | 0.2 | 41 | 232 |
| B3 online | 5.16 | 5.16 | 0.0 | 0.050 | 0.1 | 41 | 232 |
| B4 multi-st. | 15.08 | 15.40† | 100.0 | 58.6 | 126.1 | 34 | 232 |
| P1 (ours)* | 13.91 | 13.39† | 17.1 | 9.63 | 20.7 | 34 | 232 |
| P3* | 14.03 | 13.74† | 15.9 | 10.4 | 22.3 | 33 | 232 |
| P4 gated AHC* | 5.42 | 5.52† | 13.9 | 2.07 | 4.4 | 43 | 232 |
| B5 str. AHC | 5.60 | 5.68† | 100.0 | 17.1 | 36.7 | 39 | 232 |
| P5 fixed | 16.63 | 15.29† | 16.4 | 8.76 | 18.9 | 30 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.6, P3 gate similarity 0.5, P4 vote threshold 0.8).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 10: VoxConverse test, WeSpeaker, 3.2 s hop embeddings

| Method | Causal DER | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | 6.04 | n/a | n/a | 0.1 | 38 | 232 |
| B3 online | 5.84 | 5.84 | 0.0 | 0.050 | 0.1 | 38 | 232 |
| B4 multi-st. | 16.47 | 14.65† | 100.0 | 43.7 | 47.9 | 31 | 232 |
| P1 (ours)* | 14.74 | 13.19† | 21.6 | 8.99 | 9.9 | 32 | 232 |
| P3* | 15.48 | 14.07† | 24.1 | 11.7 | 12.8 | 31 | 232 |
| P4 gated AHC* | 6.16 | 6.05† | 16.6 | 0.944 | 1.0 | 37 | 232 |
| B5 str. AHC | 6.11 | 6.04† | 100.0 | 5.83 | 6.4 | 35 | 232 |
| P5 fixed | 18.82 | 14.92† | 23.7 | 9.05 | 9.9 | 31 | 232 |

DER in %, collar 0.25 s, overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.0, P3 gate similarity 0.65, P4 vote threshold 0.6).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 11: AMI test, Resemblyzer embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 27.53 | n/a | n/a | 4.7 | 6 | 16 |
| B2 spectral | n/a | n/a | 30.75 | n/a | n/a | 21.8 | 31 | 16 |
| B3 online | 31.81 | 38.31 | 31.81 | 0.0 | 0.040 | 0.3 | 19 | 16 |
| B4 multi-st. | 37.80 | 42.44 | 38.03† | 100.0 | 73.0 | 528.6 | 0 | 16 |
| P1 (ours)* | 35.50 | 40.47 | 36.31† | 11.6 | 8.92 | 64.6 | 6 | 16 |
| P2* | 35.99 | 40.88 | 36.98† | 21.7 | 16.7 | 121.2 | 12 | 16 |
| P3* | 35.53 | 40.64 | 34.50† | 3.8 | 3.04 | 22.0 | 0 | 16 |
| P4 gated AHC* | 38.25 | 43.41 | 38.81† | 6.4 | 2.96 | 21.5 | 0 | 16 |
| P5 fixed | 38.22 | 42.67 | 38.09† | 14.6 | 10.7 | 77.8 | 0 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P2: kNN-gated B3 + B4; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.5, P2 vote threshold 0.8, P3 gate similarity 0.7, P4 vote threshold 0.4).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 12: AMI test, Resemblyzer, 1.6 s hop embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 26.36 | n/a | n/a | 0.4 | 0 | 16 |
| B3 online | 31.91 | 39.13 | 31.91 | 0.0 | 0.053 | 0.1 | 0 | 16 |
| B4 multi-st. | 31.05 | 36.52 | 28.51† | 100.0 | 70.8 | 140.8 | 12 | 16 |
| P1 (ours)* | 29.51 | 35.21 | 28.81† | 19.7 | 14.3 | 28.5 | 12 | 16 |
| P3* | 31.83 | 37.48 | 29.82† | 4.4 | 3.45 | 6.9 | 12 | 16 |
| P4 gated AHC* | 27.93 | 34.89 | 27.78† | 17.1 | 5.60 | 11.1 | 0 | 16 |
| B5 str. AHC | 28.49 | 35.56 | 27.98† | 100.0 | 33.5 | 66.7 | 0 | 16 |
| P5 fixed | 31.40 | 36.93 | 27.57† | 25.7 | 18.7 | 37.1 | 19 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.0, P3 gate similarity 0.75, P4 vote threshold 0.6).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 13: AMI test, Resemblyzer, 3.2 s hop embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 24.01 | n/a | n/a | 0.1 | 0 | 16 |
| B3 online | 30.27 | 37.45 | 30.27 | 0.0 | 0.053 | 0.1 | 0 | 16 |
| B4 multi-st. | 29.61 | 35.42 | 25.33† | 100.0 | 64.1 | 66.4 | 19 | 16 |
| P1 (ours)* | 29.33 | 35.24 | 25.66† | 22.5 | 14.2 | 14.7 | 6 | 16 |
| P3* | 30.57 | 36.22 | 25.87† | 2.5 | 1.82 | 1.9 | 12 | 16 |
| P4 gated AHC* | 24.22 | 31.16 | 25.79† | 16.1 | 2.91 | 3.0 | 0 | 16 |
| B5 str. AHC | 24.89 | 31.90 | 25.90† | 100.0 | 19.5 | 20.2 | 0 | 16 |
| P5 fixed | 30.46 | 36.11 | 25.78† | 26.2 | 16.8 | 17.4 | 19 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.6, P3 gate similarity 0.75, P4 vote threshold 0.6).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 14: AMI test, ECAPA embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 15.18 | n/a | n/a | 3.7 | 0 | 16 |
| B2 spectral | n/a | n/a | 11.81 | n/a | n/a | 24.7 | 88 | 16 |
| B3 online | 15.26 | 21.93 | 15.26 | 0.0 | 0.040 | 0.3 | 12 | 16 |
| B4 multi-st. | 20.10 | 25.83 | 23.11† | 100.0 | 76.5 | 553.3 | 0 | 16 |
| P1 (ours)* | 17.13 | 23.16 | 23.12† | 11.2 | 8.78 | 63.5 | 6 | 16 |
| P2* | 17.71 | 23.66 | 23.12† | 14.3 | 11.0 | 79.5 | 6 | 16 |
| P3* | 18.42 | 24.27 | 22.78† | 6.4 | 4.75 | 34.4 | 6 | 16 |
| P4 gated AHC* | 20.37 | 26.71 | 21.20† | 5.7 | 2.13 | 15.4 | 0 | 16 |
| P5 fixed | 19.70 | 25.42 | 22.99† | 14.6 | 10.8 | 77.8 | 6 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P2: kNN-gated B3 + B4; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.5, P2 vote threshold 0.8, P3 gate similarity 0.3, P4 vote threshold 0.0).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 15: AMI test, ECAPA, 1.6 s hop embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 17.37 | n/a | n/a | 0.3 | 0 | 16 |
| B3 online | 17.61 | 25.13 | 17.61 | 0.0 | 0.058 | 0.1 | 0 | 16 |
| B4 multi-st. | 16.88 | 23.03 | 15.21† | 100.0 | 67.8 | 134.7 | 6 | 16 |
| P1 (ours)* | 16.19 | 22.41 | 15.20† | 18.9 | 12.5 | 24.8 | 19 | 16 |
| P3* | 16.56 | 22.73 | 15.15† | 6.7 | 4.66 | 9.2 | 12 | 16 |
| P4 gated AHC* | 15.90 | 23.44 | 17.17† | 10.9 | 2.96 | 5.9 | 0 | 16 |
| B5 str. AHC | 17.30 | 25.04 | 17.21† | 100.0 | 27.0 | 53.7 | 0 | 16 |
| P5 fixed | 16.75 | 22.84 | 15.84† | 25.7 | 17.6 | 35.0 | 12 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.6, P3 gate similarity 0.35, P4 vote threshold 0.0).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 16: AMI test, ECAPA, 3.2 s hop embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 15.18 | n/a | n/a | 0.1 | 0 | 16 |
| B3 online | 16.43 | 23.95 | 16.43 | 0.0 | 0.056 | 0.1 | 0 | 16 |
| B4 multi-st. | 18.49 | 24.67 | 16.55† | 100.0 | 61.4 | 63.5 | 19 | 16 |
| P1 (ours)* | 17.58 | 23.85 | 15.26† | 12.4 | 6.82 | 7.1 | 25 | 16 |
| P3* | 17.87 | 24.17 | 15.24† | 8.1 | 4.79 | 5.0 | 31 | 16 |
| P4 gated AHC* | 14.34 | 21.50 | 15.04† | 7.3 | 1.07 | 1.1 | 0 | 16 |
| B5 str. AHC | 15.10 | 22.35 | 15.09† | 100.0 | 15.6 | 16.2 | 0 | 16 |
| P5 fixed | 19.15 | 25.14 | 15.30† | 15.7 | 9.14 | 9.5 | 31 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.0, P3 gate similarity 0.4, P4 vote threshold 0.0).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 17: AMI test, WeSpeaker embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 17.69 | n/a | n/a | 5.3 | 0 | 16 |
| B3 online | 17.40 | 24.41 | 17.40 | 0.0 | 0.045 | 0.3 | 0 | 16 |
| B4 multi-st. | 18.24 | 24.28 | 19.92† | 100.0 | 78.6 | 568.4 | 12 | 16 |
| P1 (ours)* | 15.78 | 22.09 | 19.91† | 14.9 | 12.3 | 89.0 | 0 | 16 |
| P3* | 17.32 | 23.45 | 19.92† | 12.1 | 10.2 | 73.5 | 0 | 16 |
| P4 gated AHC* | 23.10 | 29.91 | 24.10† | 8.4 | 3.90 | 28.2 | 0 | 16 |
| P5 fixed | 17.93 | 23.94 | 19.41† | 20.2 | 16.4 | 118.5 | 19 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.5, P3 gate similarity 0.45, P4 vote threshold 0.4).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 18: AMI test, WeSpeaker, 1.6 s hop embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 14.36 | n/a | n/a | 0.3 | 0 | 16 |
| B3 online | 18.17 | 25.90 | 18.17 | 0.0 | 0.063 | 0.1 | 0 | 16 |
| B4 multi-st. | 17.15 | 23.35 | 13.91† | 100.0 | 70.8 | 140.6 | 12 | 16 |
| P1 (ours)* | 15.76 | 22.10 | 14.35† | 9.7 | 6.64 | 13.2 | 31 | 16 |
| P3* | 16.36 | 22.73 | 14.92† | 3.9 | 3.02 | 6.0 | 25 | 16 |
| P4 gated AHC* | 13.68 | 20.70 | 14.28† | 5.1 | 1.48 | 2.9 | 6 | 16 |
| B5 str. AHC | 14.24 | 21.45 | 14.33† | 100.0 | 32.4 | 64.4 | 0 | 16 |
| P5 fixed | 16.91 | 23.07 | 13.95† | 13.3 | 9.35 | 18.6 | 25 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.0, P3 gate similarity 0.35, P4 vote threshold 0.0).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 19: AMI test, WeSpeaker, 3.2 s hop embeddings

| Method | Causal DER | Causal c=0 | Final DER | Re-cl. % | ms/step | CPU s/h | Spk. acc. % | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 AHC | n/a | n/a | 16.30 | n/a | n/a | 0.1 | 0 | 16 |
| B3 online | 15.67 | 23.09 | 15.67 | 0.0 | 0.051 | 0.1 | 0 | 16 |
| B4 multi-st. | 18.04 | 24.51 | 13.99† | 100.0 | 64.3 | 66.6 | 25 | 16 |
| P1 (ours)* | 17.28 | 23.84 | 14.00† | 15.9 | 9.13 | 9.5 | 31 | 16 |
| P3* | 17.65 | 24.19 | 13.99† | 18.2 | 11.1 | 11.5 | 31 | 16 |
| P4 gated AHC* | 15.38 | 22.85 | 16.52† | 9.5 | 1.83 | 1.9 | 0 | 16 |
| B5 str. AHC | 16.18 | 23.76 | 16.52† | 100.0 | 18.4 | 19.1 | 0 | 16 |
| P5 fixed | 18.25 | 24.59 | 13.95† | 21.3 | 13.1 | 13.5 | 38 | 16 |

DER in %, collar 0.25 s (Causal c=0: causal DER with collar 0), overlapped speech scored, oracle VAD. Causal DER: the label emitted when each embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: naive online; B4: multi-stage; P1: kNN-gated multi-stage; P3: P1 with a nearest-centroid gate instead of the kNN vote; P4: the P1 gate in front of AHC on the last 600 embeddings; B5: that AHC at every step; P5: one B4 step on every n-th embedding, the kNN vote label in between.
Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no re-cluster); † labels at the end of the stream (no extra re-cluster; not a streaming output) for B4 and the gated methods.
Settings selected on the dev split only. * gate threshold with the lowest causal DER on the dev subset (P1 vote threshold 0.6, P3 gate similarity 0.6, P4 vote threshold 0.0).
Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding (streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with the correct number of speakers (>= 2 s of speech), causal output for streaming methods. CPU: one core, time.process_time.
Missed speech, false alarm and confusion are not in the results (dscore reports DER and JER only). With oracle VAD, missed speech and false alarm are nearly the same for every method, so the DER differences are mostly speaker confusion.

### Table 20: Paired statistics

| Set | Emb. | c | A - B | Files | Mean diff. [95% CI] | p | Pooled | CPU ratio [95% CI] |
|---|---|---|---|---|---:|---:|---:|---:|
| VoxC. | Res. | 0.25 | P1 - B4 | 232 | -2.23 [-2.96, -1.57] | <0.001 | -1.95 | B4/P1 = 4.4 [4.0, 4.8] |
| VoxC. | Res. | 0.25 | P1 - B3 | 232 | +0.33 [-1.39, +2.11] | 0.665 | -1.39 | P1/B3 = 326 [302, 351] |
| VoxC. | Res. | 0.25 | B3 - B4 | 232 | -2.56 [-4.51, -0.64] | 0.018 | -0.56 | B4/B3 = 1432 [1409, 1455] |
| VoxC. | Res. | 0.25 | P2 - B4 | 232 | -1.30 [-1.82, -0.80] | <0.001 | -1.12 | B4/P2 = 4.3 [4.0, 4.7] |
| VoxC. | Res. | 0.25 | P2 - B3 | 232 | +1.26 [-0.53, +3.07] | 0.240 | -0.56 | P2/B3 = 330 [306, 354] |
| VoxC. | Res. | 0.25 | P2 - P1 | 232 | +0.93 [+0.49, +1.41] | <0.001 | +0.83 | P2/P1 = 1.0 [1.0, 1.0] |
| VoxC. | Res. | 0.25 | P1 - P3 | 232 | -1.07 [-1.72, -0.46] | <0.001 | -0.81 | P1/P3 = 1.9 [1.8, 1.9] |
| VoxC. | Res. | 0.25 | P3 - B4 | 232 | -1.16 [-1.76, -0.55] | <0.001 | -1.14 | B4/P3 = 8.2 [7.6, 8.8] |
| VoxC. | Res. | 0.25 | P4 - B3 | 232 | -3.91 [-5.31, -2.49] | <0.001 | -5.41 | P4/B3 = 68.9 [64.5, 73.2] |
| VoxC. | Res. | 0.25 | P1 - P5 | 232 | -2.10 [-2.74, -1.51] | <0.001 | -1.76 | P1/P5 = 1.4 [1.2, 1.5] |
| VoxC. | Res. | 0.25 | P4 - P1 | 232 | -4.24 [-5.58, -2.88] | <0.001 | -4.02 | P1/P4 = 4.7 [4.5, 5.0] |
| AMI | Res. | 0.25 | P1 - B4 | 16 | -2.45 [-5.66, +0.16] | 0.025 | -2.30 | B4/P1 = 8.2 [7.3, 9.2] |
| AMI | Res. | 0 | P1 - B4 | 16 | -2.24 [-5.11, +0.00] | 0.032 | -1.97 | B4/P1 = 8.2 [7.3, 9.2] |
| AMI | Res. | 0.25 | P1 - B3 | 16 | +3.40 [-0.72, +7.63] | 0.193 | +3.69 | P1/B3 = 223 [198, 247] |
| AMI | Res. | 0 | P1 - B3 | 16 | +2.20 [-1.54, +6.08] | 0.404 | +2.16 | P1/B3 = 223 [198, 247] |
| AMI | Res. | 0.25 | B3 - B4 | 16 | -5.85 [-11.94, -0.25] | 0.093 | -5.99 | B4/B3 = 1822 [1659, 1988] |
| AMI | Res. | 0 | B3 - B4 | 16 | -4.44 [-9.88, +0.66] | 0.175 | -4.13 | B4/B3 = 1822 [1659, 1988] |
| AMI | Res. | 0.25 | P2 - B4 | 16 | -1.77 [-4.89, +0.67] | 0.117 | -1.81 | B4/P2 = 4.4 [3.8, 5.0] |
| AMI | Res. | 0 | P2 - B4 | 16 | -1.63 [-4.42, +0.50] | 0.144 | -1.56 | B4/P2 = 4.4 [3.8, 5.0] |
| AMI | Res. | 0.25 | P2 - B3 | 16 | +4.08 [-0.72, +9.29] | 0.163 | +4.18 | P2/B3 = 418 [356, 476] |
| AMI | Res. | 0 | P2 - B3 | 16 | +2.81 [-1.57, +7.50] | 0.274 | +2.57 | P2/B3 = 418 [356, 476] |
| AMI | Res. | 0.25 | P2 - P1 | 16 | +0.68 [-0.59, +2.06] | 0.433 | +0.49 | P2/P1 = 1.9 [1.7, 2.0] |
| AMI | Res. | 0 | P2 - P1 | 16 | +0.61 [-0.54, +1.78] | 0.348 | +0.41 | P2/P1 = 1.9 [1.7, 2.0] |
| AMI | Res. | 0.25 | P1 - P3 | 16 | -0.55 [-2.73, +1.66] | 0.211 | -0.03 | P1/P3 = 2.9 [2.5, 3.4] |
| AMI | Res. | 0 | P1 - P3 | 16 | -0.61 [-2.64, +1.35] | 0.211 | -0.17 | P1/P3 = 2.9 [2.5, 3.4] |
| AMI | Res. | 0.25 | P3 - B4 | 16 | -1.90 [-5.40, +1.19] | 0.433 | -2.27 | B4/P3 = 24.0 [21.4, 26.6] |
| AMI | Res. | 0 | P3 - B4 | 16 | -1.63 [-4.79, +1.21] | 0.375 | -1.80 | B4/P3 = 24.0 [21.4, 26.6] |
| AMI | Res. | 0.25 | P4 - B3 | 16 | +6.05 [+1.30, +11.42] | 0.034 | +6.44 | P4/B3 = 74.0 [64.6, 85.9] |
| AMI | Res. | 0 | P4 - B3 | 16 | +5.00 [+0.86, +9.59] | 0.034 | +5.10 | P4/B3 = 74.0 [64.6, 85.9] |
| AMI | Res. | 0.25 | P1 - P5 | 16 | -2.85 [-6.16, +0.01] | 0.065 | -2.72 | P5/P1 = 1.2 [1.1, 1.4] |
| AMI | Res. | 0 | P1 - P5 | 16 | -2.47 [-5.45, +0.08] | 0.093 | -2.20 | P5/P1 = 1.2 [1.1, 1.4] |
| AMI | Res. | 0.25 | P4 - P1 | 16 | +2.65 [+0.32, +5.07] | 0.074 | +2.75 | P1/P4 = 3.0 [2.7, 3.4] |
| AMI | Res. | 0 | P4 - P1 | 16 | +2.80 [+0.83, +4.79] | 0.034 | +2.94 | P1/P4 = 3.0 [2.7, 3.4] |
| VoxC. | Res. 1.6s | 0.25 | P1 - B4 | 232 | -1.44 [-2.15, -0.79] | <0.001 | -1.62 | B4/P1 = 4.4 [4.0, 4.9] |
| VoxC. | Res. 1.6s | 0.25 | P1 - B3 | 232 | +3.94 [+2.71, +5.23] | <0.001 | +4.64 | P1/B3 = 253 [228, 277] |
| VoxC. | Res. 1.6s | 0.25 | B3 - B4 | 232 | -5.38 [-6.84, -4.00] | <0.001 | -6.26 | B4/B3 = 1110 [1079, 1137] |
| VoxC. | Res. 1.6s | 0.25 | P1 - P3 | 232 | -0.74 [-1.38, -0.15] | 0.003 | -0.83 | P3/P1 = 1.5 [1.4, 1.6] |
| VoxC. | Res. 1.6s | 0.25 | P3 - B4 | 232 | -0.70 [-1.05, -0.38] | <0.001 | -0.79 | B4/P3 = 2.9 [2.7, 3.1] |
| VoxC. | Res. 1.6s | 0.25 | P4 - B3 | 232 | -1.58 [-2.57, -0.59] | 0.001 | -3.16 | P4/B3 = 44.3 [40.0, 48.4] |
| VoxC. | Res. 1.6s | 0.25 | P4 - B5 | 232 | -0.75 [-1.04, -0.45] | <0.001 | -1.08 | B5/P4 = 7.4 [6.7, 8.1] |
| VoxC. | Res. 1.6s | 0.25 | P1 - P5 | 232 | -3.71 [-4.55, -2.91] | <0.001 | -2.42 | P1/P5 = 1.3 [1.2, 1.5] |
| VoxC. | Res. 1.6s | 0.25 | P4 - P1 | 232 | -5.53 [-6.71, -4.37] | <0.001 | -7.80 | P1/P4 = 5.7 [5.4, 6.1] |
| AMI | Res. 1.6s | 0.25 | P1 - B4 | 16 | -1.43 [-2.13, -0.76] | 0.001 | -1.54 | B4/P1 = 4.9 [4.1, 6.1] |
| AMI | Res. 1.6s | 0 | P1 - B4 | 16 | -1.22 [-1.85, -0.64] | 0.002 | -1.31 | B4/P1 = 4.9 [4.1, 6.1] |
| AMI | Res. 1.6s | 0.25 | P1 - B3 | 16 | -1.70 [-5.64, +2.23] | 0.706 | -2.40 | P1/B3 = 268 [215, 322] |
| AMI | Res. 1.6s | 0 | P1 - B3 | 16 | -3.23 [-6.67, +0.26] | 0.051 | -3.92 | P1/B3 = 268 [215, 322] |
| AMI | Res. 1.6s | 0.25 | B3 - B4 | 16 | +0.28 [-3.79, +4.30] | 0.940 | +0.86 | B4/B3 = 1326 [1273, 1373] |
| AMI | Res. 1.6s | 0 | B3 - B4 | 16 | +2.02 [-1.65, +5.59] | 0.274 | +2.61 | B4/B3 = 1326 [1273, 1373] |
| AMI | Res. 1.6s | 0.25 | P1 - P3 | 16 | -1.45 [-3.24, +0.44] | 0.140 | -2.32 | P1/P3 = 4.2 [3.4, 5.0] |
| AMI | Res. 1.6s | 0 | P1 - P3 | 16 | -1.39 [-2.97, +0.29] | 0.105 | -2.27 | P1/P3 = 4.2 [3.4, 5.0] |
| AMI | Res. 1.6s | 0.25 | P3 - B4 | 16 | +0.02 [-1.96, +1.85] | 0.782 | +0.78 | B4/P3 = 20.5 [16.9, 25.5] |
| AMI | Res. 1.6s | 0 | P3 - B4 | 16 | +0.17 [-1.58, +1.77] | 0.632 | +0.96 | B4/P3 = 20.5 [16.9, 25.5] |
| AMI | Res. 1.6s | 0.25 | P4 - B3 | 16 | -3.52 [-7.25, +0.00] | 0.059 | -3.98 | P4/B3 = 105 [87.7, 122] |
| AMI | Res. 1.6s | 0 | P4 - B3 | 16 | -3.86 [-7.09, -0.86] | 0.034 | -4.24 | P4/B3 = 105 [87.7, 122] |
| AMI | Res. 1.6s | 0.25 | P4 - B5 | 16 | -0.53 [-1.03, +0.03] | 0.046 | -0.56 | B5/P4 = 6.0 [5.2, 7.1] |
| AMI | Res. 1.6s | 0 | P4 - B5 | 16 | -0.73 [-1.22, -0.16] | 0.022 | -0.67 | B5/P4 = 6.0 [5.2, 7.1] |
| AMI | Res. 1.6s | 0.25 | P1 - P5 | 16 | -1.53 [-2.60, -0.62] | 0.008 | -1.89 | P5/P1 = 1.3 [1.1, 1.6] |
| AMI | Res. 1.6s | 0 | P1 - P5 | 16 | -1.42 [-2.30, -0.66] | 0.003 | -1.72 | P5/P1 = 1.3 [1.1, 1.6] |
| AMI | Res. 1.6s | 0.25 | P4 - P1 | 16 | -1.82 [-4.40, +0.44] | 0.231 | -1.58 | P1/P4 = 2.6 [2.1, 3.1] |
| AMI | Res. 1.6s | 0 | P4 - P1 | 16 | -0.63 [-2.84, +1.27] | 0.821 | -0.32 | P1/P4 = 2.6 [2.1, 3.1] |
| VoxC. | Res. 3.2s | 0.25 | P1 - B4 | 232 | -1.20 [-1.91, -0.56] | <0.001 | -1.18 | B4/P1 = 4.1 [3.7, 4.5] |
| VoxC. | Res. 3.2s | 0.25 | P1 - B3 | 232 | +4.10 [+2.93, +5.30] | <0.001 | +6.42 | P1/B3 = 203 [183, 223] |
| VoxC. | Res. 3.2s | 0.25 | B3 - B4 | 232 | -5.30 [-6.62, -3.99] | <0.001 | -7.60 | B4/B3 = 832 [800, 862] |
| VoxC. | Res. 3.2s | 0.25 | P1 - P3 | 232 | -0.54 [-1.00, -0.12] | 0.090 | -0.45 | P1/P3 = 1.1 [1.0, 1.1] |
| VoxC. | Res. 3.2s | 0.25 | P3 - B4 | 232 | -0.65 [-1.24, -0.10] | 0.001 | -0.73 | B4/P3 = 4.4 [4.1, 4.9] |
| VoxC. | Res. 3.2s | 0.25 | P4 - B3 | 232 | -1.08 [-1.92, -0.28] | 0.008 | -1.76 | P4/B3 = 17.4 [16.1, 18.7] |
| VoxC. | Res. 3.2s | 0.25 | P4 - B5 | 232 | -0.49 [-0.85, -0.16] | <0.001 | -0.36 | B5/P4 = 6.7 [6.2, 7.3] |
| VoxC. | Res. 3.2s | 0.25 | P1 - P5 | 232 | -4.87 [-5.75, -4.03] | <0.001 | -3.31 | P5/P1 = 1.1 [0.978, 1.2] |
| VoxC. | Res. 3.2s | 0.25 | P4 - P1 | 232 | -5.18 [-6.40, -4.01] | <0.001 | -8.18 | P1/P4 = 11.7 [11.0, 12.4] |
| AMI | Res. 3.2s | 0.25 | P1 - B4 | 16 | -0.21 [-1.50, +1.11] | 0.632 | -0.28 | B4/P1 = 4.5 [4.0, 5.2] |
| AMI | Res. 3.2s | 0 | P1 - B4 | 16 | -0.22 [-1.30, +0.89] | 0.632 | -0.18 | B4/P1 = 4.5 [4.0, 5.2] |
| AMI | Res. 3.2s | 0.25 | P1 - B3 | 16 | +0.24 [-3.62, +4.04] | 0.900 | -0.94 | P1/B3 = 266 [227, 304] |
| AMI | Res. 3.2s | 0 | P1 - B3 | 16 | -1.06 [-4.36, +2.11] | 0.669 | -2.21 | P1/B3 = 266 [227, 304] |
| AMI | Res. 3.2s | 0.25 | B3 - B4 | 16 | -0.44 [-4.38, +3.65] | 0.900 | +0.66 | B4/B3 = 1200 [1124, 1268] |
| AMI | Res. 3.2s | 0 | B3 - B4 | 16 | +0.85 [-2.51, +4.33] | 0.744 | +2.03 | B4/B3 = 1200 [1124, 1268] |
| AMI | Res. 3.2s | 0.25 | P1 - P3 | 16 | -1.00 [-3.40, +1.31] | 0.495 | -1.24 | P1/P3 = 7.8 [5.7, 10.8] |
| AMI | Res. 3.2s | 0 | P1 - P3 | 16 | -0.73 [-2.77, +1.31] | 0.562 | -0.98 | P1/P3 = 7.8 [5.7, 10.8] |
| AMI | Res. 3.2s | 0.25 | P3 - B4 | 16 | +0.79 [-1.52, +3.47] | 0.562 | +0.96 | B4/P3 = 35.2 [26.1, 48.9] |
| AMI | Res. 3.2s | 0 | P3 - B4 | 16 | +0.51 [-1.56, +2.78] | 0.744 | +0.80 | B4/P3 = 35.2 [26.1, 48.9] |
| AMI | Res. 3.2s | 0.25 | P4 - B3 | 16 | -5.42 [-8.33, -2.68] | 0.001 | -6.05 | P4/B3 = 54.5 [44.2, 64.6] |
| AMI | Res. 3.2s | 0 | P4 - B3 | 16 | -5.63 [-8.33, -3.11] | <0.001 | -6.29 | P4/B3 = 54.5 [44.2, 64.6] |
| AMI | Res. 3.2s | 0.25 | P4 - B5 | 16 | -0.80 [-1.40, -0.21] | 0.029 | -0.67 | B5/P4 = 6.7 [5.9, 7.8] |
| AMI | Res. 3.2s | 0 | P4 - B5 | 16 | -0.88 [-1.43, -0.35] | 0.011 | -0.74 | B5/P4 = 6.7 [5.9, 7.8] |
| AMI | Res. 3.2s | 0.25 | P1 - P5 | 16 | -0.84 [-2.19, +0.61] | 0.231 | -1.13 | P5/P1 = 1.2 [1.0, 1.4] |
| AMI | Res. 3.2s | 0 | P1 - P5 | 16 | -0.69 [-1.83, +0.52] | 0.231 | -0.87 | P5/P1 = 1.2 [1.0, 1.4] |
| AMI | Res. 3.2s | 0.25 | P4 - P1 | 16 | -5.66 [-7.88, -3.33] | <0.001 | -5.11 | P1/P4 = 4.9 [4.1, 6.1] |
| AMI | Res. 3.2s | 0 | P4 - P1 | 16 | -4.57 [-6.41, -2.70] | <0.001 | -4.08 | P1/P4 = 4.9 [4.1, 6.1] |
| VoxC. | ECAPA | 0.25 | P1 - B4 | 232 | -2.36 [-3.20, -1.61] | <0.001 | -1.92 | B4/P1 = 7.7 [7.0, 8.5] |
| VoxC. | ECAPA | 0.25 | P1 - B3 | 232 | +5.05 [+3.60, +6.54] | <0.001 | +5.12 | P1/B3 = 192 [176, 209] |
| VoxC. | ECAPA | 0.25 | B3 - B4 | 232 | -7.41 [-9.13, -5.72] | <0.001 | -7.04 | B4/B3 = 1478 [1454, 1503] |
| VoxC. | ECAPA | 0.25 | P2 - B4 | 232 | -2.10 [-2.85, -1.44] | <0.001 | -1.87 | B4/P2 = 7.7 [7.0, 8.5] |
| VoxC. | ECAPA | 0.25 | P2 - B3 | 232 | +5.31 [+3.83, +6.83] | <0.001 | +5.17 | P2/B3 = 191 [175, 209] |
| VoxC. | ECAPA | 0.25 | P2 - P1 | 232 | +0.26 [-0.06, +0.61] | 0.154 | +0.05 | P1/P2 = 1.0 [0.985, 1.0] |
| VoxC. | ECAPA | 0.25 | P1 - P3 | 232 | -1.72 [-2.54, -1.00] | <0.001 | -1.22 | P3/P1 = 2.2 [2.1, 2.3] |
| VoxC. | ECAPA | 0.25 | P3 - B4 | 232 | -0.64 [-0.91, -0.39] | <0.001 | -0.70 | B4/P3 = 3.5 [3.3, 3.7] |
| VoxC. | ECAPA | 0.25 | P4 - B3 | 232 | -1.57 [-2.59, -0.56] | <0.001 | -1.60 | P4/B3 = 29.7 [26.8, 32.7] |
| VoxC. | ECAPA | 0.25 | P1 - P5 | 232 | -2.57 [-3.36, -1.88] | <0.001 | -1.86 | P1/P5 = 1.3 [1.2, 1.4] |
| VoxC. | ECAPA | 0.25 | P4 - P1 | 232 | -6.62 [-7.82, -5.45] | <0.001 | -6.72 | P1/P4 = 6.5 [6.0, 6.9] |
| AMI | ECAPA | 0.25 | P1 - B4 | 16 | -3.25 [-6.12, -1.01] | 0.003 | -2.97 | B4/P1 = 8.7 [7.2, 10.9] |
| AMI | ECAPA | 0 | P1 - B4 | 16 | -3.17 [-6.01, -0.97] | 0.002 | -2.67 | B4/P1 = 8.7 [7.2, 10.9] |
| AMI | ECAPA | 0.25 | P1 - B3 | 16 | +1.93 [-0.47, +4.17] | 0.105 | +1.87 | P1/B3 = 220 [174, 274] |
| AMI | ECAPA | 0 | P1 - B3 | 16 | +1.47 [-0.83, +3.58] | 0.159 | +1.23 | P1/B3 = 220 [174, 274] |
| AMI | ECAPA | 0.25 | B3 - B4 | 16 | -5.18 [-9.02, -1.70] | 0.009 | -4.84 | B4/B3 = 1917 [1834, 2016] |
| AMI | ECAPA | 0 | B3 - B4 | 16 | -4.64 [-8.50, -1.16] | 0.028 | -3.90 | B4/B3 = 1917 [1834, 2016] |
| AMI | ECAPA | 0.25 | P2 - B4 | 16 | -2.54 [-5.38, -0.36] | 0.005 | -2.39 | B4/P2 = 7.0 [5.8, 8.4] |
| AMI | ECAPA | 0 | P2 - B4 | 16 | -2.48 [-5.31, -0.38] | 0.003 | -2.17 | B4/P2 = 7.0 [5.8, 8.4] |
| AMI | ECAPA | 0.25 | P2 - B3 | 16 | +2.64 [+0.12, +4.99] | 0.051 | +2.45 | P2/B3 = 275 [223, 338] |
| AMI | ECAPA | 0 | P2 - B3 | 16 | +2.15 [-0.29, +4.40] | 0.074 | +1.73 | P2/B3 = 275 [223, 338] |
| AMI | ECAPA | 0.25 | P2 - P1 | 16 | +0.72 [+0.08, +1.53] | 0.029 | +0.58 | P2/P1 = 1.3 [1.2, 1.3] |
| AMI | ECAPA | 0 | P2 - P1 | 16 | +0.68 [+0.09, +1.44] | 0.025 | +0.50 | P2/P1 = 1.3 [1.2, 1.3] |
| AMI | ECAPA | 0.25 | P1 - P3 | 16 | -1.60 [-3.21, -0.55] | <0.001 | -1.29 | P1/P3 = 1.8 [1.6, 2.1] |
| AMI | ECAPA | 0 | P1 - P3 | 16 | -1.40 [-2.84, -0.46] | 0.001 | -1.11 | P1/P3 = 1.8 [1.6, 2.1] |
| AMI | ECAPA | 0.25 | P3 - B4 | 16 | -1.65 [-4.72, +0.95] | 0.404 | -1.68 | B4/P3 = 16.1 [14.4, 18.5] |
| AMI | ECAPA | 0 | P3 - B4 | 16 | -1.77 [-4.79, +0.67] | 0.323 | -1.56 | B4/P3 = 16.1 [14.4, 18.5] |
| AMI | ECAPA | 0.25 | P4 - B3 | 16 | +4.80 [+1.12, +8.84] | 0.029 | +5.11 | P4/B3 = 53.5 [41.3, 66.5] |
| AMI | ECAPA | 0 | P4 - B3 | 16 | +4.90 [+1.26, +8.91] | 0.013 | +4.78 | P4/B3 = 53.5 [41.3, 66.5] |
| AMI | ECAPA | 0.25 | P1 - P5 | 16 | -2.61 [-5.48, -0.50] | 0.017 | -2.57 | P5/P1 = 1.2 [1.0, 1.5] |
| AMI | ECAPA | 0 | P1 - P5 | 16 | -2.50 [-5.34, -0.46] | 0.019 | -2.26 | P5/P1 = 1.2 [1.0, 1.5] |
| AMI | ECAPA | 0.25 | P4 - P1 | 16 | +2.88 [-0.32, +6.43] | 0.175 | +3.24 | P1/P4 = 4.1 [3.8, 4.4] |
| AMI | ECAPA | 0 | P4 - P1 | 16 | +3.43 [+0.44, +6.82] | 0.074 | +3.55 | P1/P4 = 4.1 [3.8, 4.4] |
| VoxC. | ECAPA 1.6s | 0.25 | P1 - B4 | 232 | -1.52 [-2.21, -0.88] | <0.001 | -1.51 | B4/P1 = 4.6 [4.2, 5.0] |
| VoxC. | ECAPA 1.6s | 0.25 | P1 - B3 | 232 | +6.39 [+5.28, +7.53] | <0.001 | +8.11 | P1/B3 = 237 [217, 256] |
| VoxC. | ECAPA 1.6s | 0.25 | B3 - B4 | 232 | -7.91 [-9.27, -6.57] | <0.001 | -9.62 | B4/B3 = 1083 [1057, 1107] |
| VoxC. | ECAPA 1.6s | 0.25 | P1 - P3 | 232 | -0.60 [-1.12, -0.15] | 0.025 | -0.67 | P3/P1 = 1.1 [1.1, 1.2] |
| VoxC. | ECAPA 1.6s | 0.25 | P3 - B4 | 232 | -0.92 [-1.34, -0.55] | <0.001 | -0.84 | B4/P3 = 4.0 [3.7, 4.3] |
| VoxC. | ECAPA 1.6s | 0.25 | P4 - B3 | 232 | +0.34 [+0.02, +0.67] | <0.001 | +0.04 | P4/B3 = 41.3 [37.4, 45.0] |
| VoxC. | ECAPA 1.6s | 0.25 | P4 - B5 | 232 | -0.33 [-0.41, -0.25] | <0.001 | -0.39 | B5/P4 = 6.7 [6.1, 7.5] |
| VoxC. | ECAPA 1.6s | 0.25 | P1 - P5 | 232 | -3.19 [-3.92, -2.53] | <0.001 | -2.48 | P1/P5 = 1.0 [0.954, 1.1] |
| VoxC. | ECAPA 1.6s | 0.25 | P4 - P1 | 232 | -6.05 [-7.22, -4.89] | <0.001 | -8.07 | P1/P4 = 5.7 [5.3, 6.2] |
| AMI | ECAPA 1.6s | 0.25 | P1 - B4 | 16 | -0.75 [-1.55, +0.07] | 0.015 | -0.69 | B4/P1 = 5.4 [4.5, 6.6] |
| AMI | ECAPA 1.6s | 0 | P1 - B4 | 16 | -0.66 [-1.36, +0.07] | 0.017 | -0.62 | B4/P1 = 5.4 [4.5, 6.6] |
| AMI | ECAPA 1.6s | 0.25 | P1 - B3 | 16 | -0.50 [-3.79, +2.99] | 0.980 | -1.42 | P1/B3 = 217 [181, 254] |
| AMI | ECAPA 1.6s | 0 | P1 - B3 | 16 | -1.54 [-4.76, +1.83] | 0.495 | -2.72 | P1/B3 = 217 [181, 254] |
| AMI | ECAPA 1.6s | 0.25 | B3 - B4 | 16 | -0.26 [-3.31, +2.83] | 0.782 | +0.73 | B4/B3 = 1176 [1125, 1220] |
| AMI | ECAPA 1.6s | 0 | B3 - B4 | 16 | +0.88 [-2.12, +3.92] | 0.744 | +2.10 | B4/B3 = 1176 [1125, 1220] |
| AMI | ECAPA 1.6s | 0.25 | P1 - P3 | 16 | -0.37 [-1.22, +0.63] | 0.144 | -0.37 | P1/P3 = 2.7 [2.2, 3.3] |
| AMI | ECAPA 1.6s | 0 | P1 - P3 | 16 | -0.29 [-1.05, +0.61] | 0.175 | -0.32 | P1/P3 = 2.7 [2.2, 3.3] |
| AMI | ECAPA 1.6s | 0.25 | P3 - B4 | 16 | -0.39 [-1.16, +0.43] | 0.175 | -0.32 | B4/P3 = 14.6 [12.6, 17.1] |
| AMI | ECAPA 1.6s | 0 | P3 - B4 | 16 | -0.37 [-1.00, +0.28] | 0.155 | -0.30 | B4/P3 = 14.6 [12.6, 17.1] |
| AMI | ECAPA 1.6s | 0.25 | P4 - B3 | 16 | -1.40 [-3.11, +0.01] | 0.252 | -1.71 | P4/B3 = 51.3 [40.2, 61.2] |
| AMI | ECAPA 1.6s | 0 | P4 - B3 | 16 | -1.36 [-3.01, +0.06] | 0.231 | -1.69 | P4/B3 = 51.3 [40.2, 61.2] |
| AMI | ECAPA 1.6s | 0.25 | P4 - B5 | 16 | -1.32 [-1.80, -0.87] | <0.001 | -1.40 | B5/P4 = 9.1 [7.6, 11.8] |
| AMI | ECAPA 1.6s | 0 | P4 - B5 | 16 | -1.51 [-1.95, -1.09] | <0.001 | -1.60 | B5/P4 = 9.1 [7.6, 11.8] |
| AMI | ECAPA 1.6s | 0.25 | P1 - P5 | 16 | -0.62 [-1.23, +0.01] | 0.066 | -0.56 | P5/P1 = 1.4 [1.2, 1.7] |
| AMI | ECAPA 1.6s | 0 | P1 - P5 | 16 | -0.52 [-1.06, +0.04] | 0.070 | -0.43 | P5/P1 = 1.4 [1.2, 1.7] |
| AMI | ECAPA 1.6s | 0.25 | P4 - P1 | 16 | -0.91 [-3.91, +1.72] | 0.706 | -0.29 | P1/P4 = 4.2 [3.8, 4.9] |
| AMI | ECAPA 1.6s | 0 | P4 - P1 | 16 | +0.18 [-2.69, +2.71] | 0.980 | +1.03 | P1/P4 = 4.2 [3.8, 4.9] |
| VoxC. | ECAPA 3.2s | 0.25 | P1 - B4 | 232 | -0.39 [-1.01, +0.20] | 0.012 | -0.74 | B4/P1 = 6.0 [5.4, 6.6] |
| VoxC. | ECAPA 3.2s | 0.25 | P1 - B3 | 232 | +5.64 [+4.45, +6.88] | <0.001 | +8.71 | P1/B3 = 137 [123, 150] |
| VoxC. | ECAPA 3.2s | 0.25 | B3 - B4 | 232 | -6.04 [-7.27, -4.81] | <0.001 | -9.45 | B4/B3 = 814 [784, 842] |
| VoxC. | ECAPA 3.2s | 0.25 | P1 - P3 | 232 | +0.36 [-0.16, +0.89] | 0.033 | +0.06 | P3/P1 = 1.3 [1.3, 1.4] |
| VoxC. | ECAPA 3.2s | 0.25 | P3 - B4 | 232 | -0.76 [-1.06, -0.46] | <0.001 | -0.80 | B4/P3 = 4.5 [4.2, 5.0] |
| VoxC. | ECAPA 3.2s | 0.25 | P4 - B3 | 232 | -0.28 [-0.83, +0.31] | <0.001 | +0.10 | P4/B3 = 14.3 [13.2, 15.4] |
| VoxC. | ECAPA 3.2s | 0.25 | P4 - B5 | 232 | -0.06 [-0.24, +0.15] | 0.021 | -0.08 | B5/P4 = 7.0 [6.4, 7.6] |
| VoxC. | ECAPA 3.2s | 0.25 | P1 - P5 | 232 | -3.98 [-4.79, -3.19] | <0.001 | -2.96 | P5/P1 = 1.0 [0.939, 1.2] |
| VoxC. | ECAPA 3.2s | 0.25 | P4 - P1 | 232 | -5.93 [-7.02, -4.89] | <0.001 | -8.61 | P1/P4 = 9.5 [9.0, 10.1] |
| AMI | ECAPA 3.2s | 0.25 | P1 - B4 | 16 | -1.04 [-1.95, -0.31] | 0.013 | -0.91 | B4/P1 = 9.0 [7.4, 11.0] |
| AMI | ECAPA 3.2s | 0 | P1 - B4 | 16 | -0.96 [-1.77, -0.32] | 0.006 | -0.82 | B4/P1 = 9.0 [7.4, 11.0] |
| AMI | ECAPA 3.2s | 0.25 | P1 - B3 | 16 | +1.42 [-1.14, +4.31] | 0.552 | +1.15 | P1/B3 = 121 [101, 146] |
| AMI | ECAPA 3.2s | 0 | P1 - B3 | 16 | +0.35 [-1.95, +2.96] | 0.940 | -0.10 | P1/B3 = 121 [101, 146] |
| AMI | ECAPA 3.2s | 0.25 | B3 - B4 | 16 | -2.46 [-5.79, +0.35] | 0.211 | -2.06 | B4/B3 = 1089 [1031, 1142] |
| AMI | ECAPA 3.2s | 0 | B3 - B4 | 16 | -1.31 [-4.29, +1.17] | 0.669 | -0.72 | B4/B3 = 1089 [1031, 1142] |
| AMI | ECAPA 3.2s | 0.25 | P1 - P3 | 16 | -0.38 [-0.79, -0.03] | 0.083 | -0.29 | P1/P3 = 1.4 [1.3, 1.6] |
| AMI | ECAPA 3.2s | 0 | P1 - P3 | 16 | -0.44 [-0.87, -0.08] | 0.039 | -0.32 | P1/P3 = 1.4 [1.3, 1.6] |
| AMI | ECAPA 3.2s | 0.25 | P3 - B4 | 16 | -0.66 [-1.34, -0.11] | 0.121 | -0.62 | B4/P3 = 12.8 [10.5, 15.6] |
| AMI | ECAPA 3.2s | 0 | P3 - B4 | 16 | -0.51 [-1.12, -0.03] | 0.193 | -0.50 | B4/P3 = 12.8 [10.5, 15.6] |
| AMI | ECAPA 3.2s | 0.25 | P4 - B3 | 16 | -1.95 [-2.69, -1.21] | <0.001 | -2.09 | P4/B3 = 19.0 [14.9, 22.9] |
| AMI | ECAPA 3.2s | 0 | P4 - B3 | 16 | -2.35 [-3.18, -1.58] | <0.001 | -2.45 | P4/B3 = 19.0 [14.9, 22.9] |
| AMI | ECAPA 3.2s | 0.25 | P4 - B5 | 16 | -0.73 [-1.12, -0.36] | 0.002 | -0.76 | B5/P4 = 14.6 [11.9, 18.8] |
| AMI | ECAPA 3.2s | 0 | P4 - B5 | 16 | -0.81 [-1.17, -0.47] | <0.001 | -0.85 | B5/P4 = 14.6 [11.9, 18.8] |
| AMI | ECAPA 3.2s | 0.25 | P1 - P5 | 16 | -1.60 [-2.44, -0.97] | <0.001 | -1.57 | P5/P1 = 1.3 [1.1, 1.6] |
| AMI | ECAPA 3.2s | 0 | P1 - P5 | 16 | -1.34 [-2.10, -0.77] | <0.001 | -1.29 | P5/P1 = 1.3 [1.1, 1.6] |
| AMI | ECAPA 3.2s | 0.25 | P4 - P1 | 16 | -3.37 [-6.13, -1.00] | 0.021 | -3.24 | P1/P4 = 6.4 [4.8, 8.8] |
| AMI | ECAPA 3.2s | 0 | P4 - P1 | 16 | -2.71 [-5.19, -0.59] | 0.034 | -2.35 | P1/P4 = 6.4 [4.8, 8.8] |
| VoxC. | WeSp. | 0.25 | P1 - B4 | 232 | -2.34 [-3.01, -1.70] | <0.001 | -2.31 | B4/P1 = 6.2 [5.7, 6.7] |
| VoxC. | WeSp. | 0.25 | P1 - B3 | 232 | +6.01 [+4.82, +7.23] | <0.001 | +7.15 | P1/B3 = 228 [211, 246] |
| VoxC. | WeSp. | 0.25 | B3 - B4 | 232 | -8.35 [-9.87, -6.85] | <0.001 | -9.46 | B4/B3 = 1411 [1390, 1432] |
| VoxC. | WeSp. | 0.25 | P1 - P3 | 232 | -0.92 [-1.60, -0.28] | <0.001 | -0.54 | P3/P1 = 1.4 [1.4, 1.5] |
| VoxC. | WeSp. | 0.25 | P3 - B4 | 232 | -1.43 [-1.92, -0.97] | <0.001 | -1.77 | B4/P3 = 4.4 [4.1, 4.7] |
| VoxC. | WeSp. | 0.25 | P4 - B3 | 232 | +0.95 [+0.11, +1.84] | 0.007 | +1.93 | P4/B3 = 45.2 [40.3, 50.1] |
| VoxC. | WeSp. | 0.25 | P1 - P5 | 232 | -2.67 [-3.20, -2.15] | <0.001 | -2.21 | P1/P5 = 1.2 [1.1, 1.3] |
| VoxC. | WeSp. | 0.25 | P4 - P1 | 232 | -5.06 [-6.26, -3.87] | <0.001 | -5.22 | P1/P4 = 5.1 [4.7, 5.5] |
| AMI | WeSp. | 0.25 | P1 - B4 | 16 | -2.42 [-5.42, -0.69] | <0.001 | -2.46 | B4/P1 = 6.4 [5.4, 7.7] |
| AMI | WeSp. | 0 | P1 - B4 | 16 | -2.29 [-5.20, -0.63] | <0.001 | -2.19 | B4/P1 = 6.4 [5.4, 7.7] |
| AMI | WeSp. | 0.25 | P1 - B3 | 16 | -1.63 [-3.75, +0.54] | 0.231 | -1.62 | P1/B3 = 272 [222, 325] |
| AMI | WeSp. | 0 | P1 - B3 | 16 | -2.13 [-4.28, +0.05] | 0.117 | -2.32 | P1/B3 = 272 [222, 325] |
| AMI | WeSp. | 0.25 | B3 - B4 | 16 | -0.79 [-5.28, +2.59] | 0.796 | -0.84 | B4/B3 = 1735 [1636, 1841] |
| AMI | WeSp. | 0 | B3 - B4 | 16 | -0.16 [-4.59, +3.20] | 0.528 | +0.13 | B4/B3 = 1735 [1636, 1841] |
| AMI | WeSp. | 0.25 | P1 - P3 | 16 | -1.60 [-4.62, +0.25] | 0.159 | -1.54 | P1/P3 = 1.2 [1.1, 1.3] |
| AMI | WeSp. | 0 | P1 - P3 | 16 | -1.50 [-4.43, +0.26] | 0.274 | -1.36 | P1/P3 = 1.2 [1.1, 1.3] |
| AMI | WeSp. | 0.25 | P3 - B4 | 16 | -0.82 [-1.35, -0.37] | 0.002 | -0.92 | B4/P3 = 7.7 [7.0, 8.6] |
| AMI | WeSp. | 0 | P3 - B4 | 16 | -0.78 [-1.28, -0.36] | 0.003 | -0.83 | B4/P3 = 7.7 [7.0, 8.6] |
| AMI | WeSp. | 0.25 | P4 - B3 | 16 | +5.03 [+1.27, +9.04] | 0.034 | +5.70 | P4/B3 = 86.0 [68.2, 105] |
| AMI | WeSp. | 0 | P4 - B3 | 16 | +5.20 [+1.59, +9.11] | 0.021 | +5.50 | P4/B3 = 86.0 [68.2, 105] |
| AMI | WeSp. | 0.25 | P1 - P5 | 16 | -2.05 [-5.02, -0.44] | <0.001 | -2.15 | P5/P1 = 1.3 [1.1, 1.6] |
| AMI | WeSp. | 0 | P1 - P5 | 16 | -1.89 [-4.76, -0.35] | <0.001 | -1.85 | P5/P1 = 1.3 [1.1, 1.6] |
| AMI | WeSp. | 0.25 | P4 - P1 | 16 | +6.66 [+4.49, +9.10] | <0.001 | +7.32 | P1/P4 = 3.2 [3.0, 3.3] |
| AMI | WeSp. | 0 | P4 - P1 | 16 | +7.33 [+5.29, +9.69] | <0.001 | +7.82 | P1/P4 = 3.2 [3.0, 3.3] |
| VoxC. | WeSp. 1.6s | 0.25 | P1 - B4 | 232 | -1.14 [-1.88, -0.48] | <0.001 | -1.17 | B4/P1 = 6.1 [5.6, 6.7] |
| VoxC. | WeSp. 1.6s | 0.25 | P1 - B3 | 232 | +6.76 [+5.69, +7.90] | <0.001 | +8.75 | P1/B3 = 191 [173, 209] |
| VoxC. | WeSp. 1.6s | 0.25 | B3 - B4 | 232 | -7.89 [-9.19, -6.62] | <0.001 | -9.92 | B4/B3 = 1163 [1133, 1190] |
| VoxC. | WeSp. 1.6s | 0.25 | P1 - P3 | 232 | +0.16 [-0.23, +0.56] | 0.239 | -0.12 | P3/P1 = 1.1 [1.0, 1.1] |
| VoxC. | WeSp. 1.6s | 0.25 | P3 - B4 | 232 | -1.30 [-1.92, -0.76] | <0.001 | -1.05 | B4/P3 = 5.7 [5.2, 6.2] |
| VoxC. | WeSp. 1.6s | 0.25 | P4 - B3 | 232 | +0.07 [-0.26, +0.42] | 0.089 | +0.26 | P4/B3 = 41.0 [36.7, 45.2] |
| VoxC. | WeSp. 1.6s | 0.25 | P4 - B5 | 232 | -0.11 [-0.22, +0.02] | <0.001 | -0.18 | B5/P4 = 8.3 [7.5, 9.2] |
| VoxC. | WeSp. 1.6s | 0.25 | P1 - P5 | 232 | -3.49 [-4.21, -2.82] | <0.001 | -2.72 | P1/P5 = 1.1 [0.997, 1.2] |
| VoxC. | WeSp. 1.6s | 0.25 | P4 - P1 | 232 | -6.69 [-7.80, -5.62] | <0.001 | -8.49 | P1/P4 = 4.7 [4.3, 5.1] |
| AMI | WeSp. 1.6s | 0.25 | P1 - B4 | 16 | -1.64 [-2.83, -0.63] | 0.003 | -1.39 | B4/P1 = 10.7 [9.1, 12.5] |
| AMI | WeSp. 1.6s | 0 | P1 - B4 | 16 | -1.54 [-2.54, -0.67] | 0.003 | -1.25 | B4/P1 = 10.7 [9.1, 12.5] |
| AMI | WeSp. 1.6s | 0.25 | P1 - B3 | 16 | -1.64 [-4.09, +0.94] | 0.274 | -2.41 | P1/B3 = 106 [91.5, 124] |
| AMI | WeSp. 1.6s | 0 | P1 - B3 | 16 | -2.89 [-5.18, -0.47] | 0.018 | -3.80 | P1/B3 = 106 [91.5, 124] |
| AMI | WeSp. 1.6s | 0.25 | B3 - B4 | 16 | -0.01 [-3.35, +3.12] | 0.860 | +1.02 | B4/B3 = 1132 [1068, 1191] |
| AMI | WeSp. 1.6s | 0 | B3 - B4 | 16 | +1.35 [-1.71, +4.21] | 0.323 | +2.55 | B4/B3 = 1132 [1068, 1191] |
| AMI | WeSp. 1.6s | 0.25 | P1 - P3 | 16 | -0.59 [-1.55, +0.24] | 0.274 | -0.60 | P1/P3 = 2.2 [1.8, 2.8] |
| AMI | WeSp. 1.6s | 0 | P1 - P3 | 16 | -0.66 [-1.59, +0.16] | 0.215 | -0.63 | P1/P3 = 2.2 [1.8, 2.8] |
| AMI | WeSp. 1.6s | 0.25 | P3 - B4 | 16 | -1.06 [-2.20, -0.09] | 0.105 | -0.79 | B4/P3 = 23.4 [18.2, 30.2] |
| AMI | WeSp. 1.6s | 0 | P3 - B4 | 16 | -0.87 [-1.89, +0.02] | 0.211 | -0.62 | B4/P3 = 23.4 [18.2, 30.2] |
| AMI | WeSp. 1.6s | 0.25 | P4 - B3 | 16 | -4.01 [-5.17, -2.75] | <0.001 | -4.49 | P4/B3 = 23.7 [19.4, 27.7] |
| AMI | WeSp. 1.6s | 0 | P4 - B3 | 16 | -4.68 [-5.83, -3.44] | <0.001 | -5.20 | P4/B3 = 23.7 [19.4, 27.7] |
| AMI | WeSp. 1.6s | 0.25 | P4 - B5 | 16 | -0.52 [-0.76, -0.29] | 0.001 | -0.56 | B5/P4 = 21.9 [18.4, 26.8] |
| AMI | WeSp. 1.6s | 0 | P4 - B5 | 16 | -0.70 [-0.92, -0.50] | <0.001 | -0.75 | B5/P4 = 21.9 [18.4, 26.8] |
| AMI | WeSp. 1.6s | 0.25 | P1 - P5 | 16 | -1.25 [-2.07, -0.48] | 0.011 | -1.15 | P5/P1 = 1.4 [1.2, 1.7] |
| AMI | WeSp. 1.6s | 0 | P1 - P5 | 16 | -1.13 [-1.83, -0.48] | 0.004 | -0.97 | P5/P1 = 1.4 [1.2, 1.7] |
| AMI | WeSp. 1.6s | 0.25 | P4 - P1 | 16 | -2.38 [-4.42, -0.64] | 0.021 | -2.08 | P1/P4 = 4.5 [3.8, 5.6] |
| AMI | WeSp. 1.6s | 0 | P4 - P1 | 16 | -1.79 [-3.71, -0.16] | 0.093 | -1.40 | P1/P4 = 4.5 [3.8, 5.6] |
| VoxC. | WeSp. 3.2s | 0.25 | P1 - B4 | 232 | -1.36 [-2.19, -0.67] | <0.001 | -1.73 | B4/P1 = 4.9 [4.4, 5.4] |
| VoxC. | WeSp. 3.2s | 0.25 | P1 - B3 | 232 | +6.12 [+5.10, +7.18] | <0.001 | +8.90 | P1/B3 = 180 [162, 197] |
| VoxC. | WeSp. 3.2s | 0.25 | B3 - B4 | 232 | -7.48 [-8.77, -6.25] | <0.001 | -10.63 | B4/B3 = 876 [844, 904] |
| VoxC. | WeSp. 3.2s | 0.25 | P1 - P3 | 232 | -0.50 [-1.09, -0.02] | 0.522 | -0.74 | P3/P1 = 1.3 [1.3, 1.3] |
| VoxC. | WeSp. 3.2s | 0.25 | P3 - B4 | 232 | -0.86 [-1.38, -0.45] | <0.001 | -0.99 | B4/P3 = 3.7 [3.5, 4.1] |
| VoxC. | WeSp. 3.2s | 0.25 | P4 - B3 | 232 | +0.45 [+0.23, +0.68] | <0.001 | +0.32 | P4/B3 = 18.9 [17.2, 20.6] |
| VoxC. | WeSp. 3.2s | 0.25 | P4 - B5 | 232 | -0.04 [-0.17, +0.11] | 0.001 | +0.05 | B5/P4 = 6.2 [5.6, 6.8] |
| VoxC. | WeSp. 3.2s | 0.25 | P1 - P5 | 232 | -5.19 [-6.21, -4.27] | <0.001 | -4.08 | P5/P1 = 1.0 [0.918, 1.1] |
| VoxC. | WeSp. 3.2s | 0.25 | P4 - P1 | 232 | -5.66 [-6.76, -4.62] | <0.001 | -8.58 | P1/P4 = 9.5 [8.9, 10.2] |
| AMI | WeSp. 3.2s | 0.25 | P1 - B4 | 16 | -0.87 [-1.61, -0.26] | 0.001 | -0.76 | B4/P1 = 7.0 [6.1, 8.1] |
| AMI | WeSp. 3.2s | 0 | P1 - B4 | 16 | -0.78 [-1.43, -0.24] | 0.001 | -0.67 | B4/P1 = 7.0 [6.1, 8.1] |
| AMI | WeSp. 3.2s | 0.25 | P1 - B3 | 16 | +1.92 [-0.05, +4.07] | 0.093 | +1.61 | P1/B3 = 178 [155, 205] |
| AMI | WeSp. 3.2s | 0 | P1 - B3 | 16 | +1.25 [-0.58, +3.23] | 0.252 | +0.75 | P1/B3 = 178 [155, 205] |
| AMI | WeSp. 3.2s | 0.25 | B3 - B4 | 16 | -2.79 [-5.48, -0.41] | 0.051 | -2.37 | B4/B3 = 1256 [1192, 1314] |
| AMI | WeSp. 3.2s | 0 | B3 - B4 | 16 | -2.02 [-4.50, +0.16] | 0.171 | -1.42 | B4/B3 = 1256 [1192, 1314] |
| AMI | WeSp. 3.2s | 0.25 | P1 - P3 | 16 | -0.43 [-0.74, -0.20] | <0.001 | -0.37 | P3/P1 = 1.2 [1.2, 1.3] |
| AMI | WeSp. 3.2s | 0 | P1 - P3 | 16 | -0.40 [-0.70, -0.19] | <0.001 | -0.35 | P3/P1 = 1.2 [1.2, 1.3] |
| AMI | WeSp. 3.2s | 0.25 | P3 - B4 | 16 | -0.44 [-1.04, +0.02] | 0.345 | -0.39 | B4/P3 = 5.8 [5.1, 6.6] |
| AMI | WeSp. 3.2s | 0 | P3 - B4 | 16 | -0.37 [-0.89, +0.02] | 0.490 | -0.32 | B4/P3 = 5.8 [5.1, 6.6] |
| AMI | WeSp. 3.2s | 0.25 | P4 - B3 | 16 | -0.27 [-0.62, +0.04] | 0.326 | -0.29 | P4/B3 = 35.7 [27.9, 43.3] |
| AMI | WeSp. 3.2s | 0 | P4 - B3 | 16 | -0.22 [-0.61, +0.12] | 0.495 | -0.24 | P4/B3 = 35.7 [27.9, 43.3] |
| AMI | WeSp. 3.2s | 0.25 | P4 - B5 | 16 | -0.72 [-0.97, -0.48] | <0.001 | -0.80 | B5/P4 = 10.1 [8.7, 12.2] |
| AMI | WeSp. 3.2s | 0 | P4 - B5 | 16 | -0.81 [-1.06, -0.58] | <0.001 | -0.91 | B5/P4 = 10.1 [8.7, 12.2] |
| AMI | WeSp. 3.2s | 0.25 | P1 - P5 | 16 | -1.06 [-1.53, -0.65] | <0.001 | -0.97 | P5/P1 = 1.4 [1.3, 1.6] |
| AMI | WeSp. 3.2s | 0 | P1 - P5 | 16 | -0.84 [-1.30, -0.47] | <0.001 | -0.75 | P5/P1 = 1.4 [1.3, 1.6] |
| AMI | WeSp. 3.2s | 0.25 | P4 - P1 | 16 | -2.19 [-4.39, -0.22] | 0.058 | -1.90 | P1/P4 = 5.0 [4.1, 6.5] |
| AMI | WeSp. 3.2s | 0 | P4 - P1 | 16 | -1.47 [-3.49, +0.36] | 0.252 | -0.99 | P1/P4 = 5.0 [4.1, 6.5] |
| VoxC. | Res. | 0.25 | P1 - P6 60 s MS | 232 | -7.06 [-8.56, -5.63] | <0.001 | -5.98 | P1/P6 60 s MS = 14.8 [13.6, 16.1] |
| VoxC. | Res. | 0.25 | P1 - P6 120 s MS | 232 | -10.04 [-11.94, -8.18] | <0.001 | -8.49 | P1/P6 120 s MS = 19.9 [18.3, 21.6] |
| VoxC. | Res. | 0.25 | P1 - P6 300 s MS | 232 | -14.28 [-16.49, -12.12] | <0.001 | -12.37 | P1/P6 300 s MS = 23.7 [21.7, 25.8] |
| VoxC. | Res. | 0.25 | P4 - P6 60 s AHC | 232 | -7.93 [-9.56, -6.35] | <0.001 | -6.30 | P4/P6 60 s AHC = 7.3 [6.8, 7.8] |
| VoxC. | Res. | 0.25 | P4 - P6 120 s AHC | 232 | -12.80 [-14.88, -10.74] | <0.001 | -10.46 | P4/P6 120 s AHC = 9.8 [9.1, 10.4] |
| VoxC. | Res. | 0.25 | P4 - P6 300 s AHC | 232 | -19.70 [-22.23, -17.18] | <0.001 | -17.77 | P4/P6 300 s AHC = 12.4 [11.5, 13.2] |
| AMI | Res. | 0.25 | P1 - P6 60 s MS | 16 | -7.03 [-11.24, -2.87] | 0.011 | -7.09 | P1/P6 60 s MS = 6.6 [5.7, 7.5] |
| AMI | Res. | 0.25 | P1 - P6 120 s MS | 16 | -7.49 [-11.24, -3.61] | 0.003 | -7.37 | P1/P6 120 s MS = 8.4 [7.3, 9.7] |
| AMI | Res. | 0.25 | P1 - P6 300 s MS | 16 | -7.21 [-11.76, -2.79] | 0.008 | -7.26 | P1/P6 300 s MS = 9.6 [8.3, 11.1] |
| AMI | Res. | 0.25 | P4 - P6 60 s AHC | 16 | -0.71 [-2.91, +1.31] | 0.744 | -0.75 | P4/P6 60 s AHC = 5.5 [4.8, 6.2] |
| AMI | Res. | 0.25 | P4 - P6 120 s AHC | 16 | -0.95 [-3.72, +1.66] | 0.669 | -0.97 | P4/P6 120 s AHC = 7.4 [6.6, 8.5] |
| AMI | Res. | 0.25 | P4 - P6 300 s AHC | 16 | -4.70 [-8.82, -0.82] | 0.058 | -4.70 | P4/P6 300 s AHC = 9.6 [8.5, 11.0] |
| VoxC. | Res. 1.6s | 0.25 | P1 - P6 60 s MS | 232 | -7.71 [-9.13, -6.40] | <0.001 | -5.33 | P1/P6 60 s MS = 7.3 [6.6, 8.0] |
| VoxC. | Res. 1.6s | 0.25 | P1 - P6 120 s MS | 232 | -11.10 [-12.83, -9.50] | <0.001 | -7.99 | P1/P6 120 s MS = 12.3 [11.1, 13.5] |
| VoxC. | Res. 1.6s | 0.25 | P1 - P6 300 s MS | 232 | -15.79 [-17.85, -13.70] | <0.001 | -12.52 | P1/P6 300 s MS = 19.8 [17.8, 21.7] |
| VoxC. | Res. 1.6s | 0.25 | P4 - P6 60 s AHC | 232 | -9.53 [-11.00, -8.17] | <0.001 | -7.62 | P4/P6 60 s AHC = 3.7 [3.4, 4.0] |
| VoxC. | Res. 1.6s | 0.25 | P4 - P6 120 s AHC | 232 | -13.38 [-15.24, -11.62] | <0.001 | -10.86 | P4/P6 120 s AHC = 5.6 [5.1, 6.1] |
| VoxC. | Res. 1.6s | 0.25 | P4 - P6 300 s AHC | 232 | -19.40 [-21.65, -17.20] | <0.001 | -17.35 | P4/P6 300 s AHC = 8.1 [7.3, 8.9] |
| AMI | Res. 1.6s | 0.25 | P1 - P6 60 s MS | 16 | -0.77 [-2.95, +2.11] | 0.063 | -1.40 | P1/P6 60 s MS = 6.0 [4.8, 7.2] |
| AMI | Res. 1.6s | 0.25 | P1 - P6 120 s MS | 16 | -2.82 [-5.32, +0.03] | 0.021 | -3.70 | P1/P6 120 s MS = 10.0 [8.0, 12.0] |
| AMI | Res. 1.6s | 0.25 | P1 - P6 300 s MS | 16 | -4.63 [-7.73, -1.91] | 0.004 | -5.20 | P1/P6 300 s MS = 15.6 [12.4, 18.8] |
| AMI | Res. 1.6s | 0.25 | P4 - P6 60 s AHC | 16 | -1.17 [-2.66, +0.25] | 0.245 | -1.38 | P4/P6 60 s AHC = 5.1 [4.4, 5.9] |
| AMI | Res. 1.6s | 0.25 | P4 - P6 120 s AHC | 16 | -2.08 [-4.61, +0.48] | 0.144 | -2.82 | P4/P6 120 s AHC = 8.3 [7.1, 9.5] |
| AMI | Res. 1.6s | 0.25 | P4 - P6 300 s AHC | 16 | -2.54 [-5.15, +0.34] | 0.093 | -3.35 | P4/P6 300 s AHC = 13.7 [11.5, 15.9] |
| VoxC. | Res. 3.2s | 0.25 | P1 - P6 60 s MS | 232 | -8.22 [-9.60, -6.92] | <0.001 | -5.51 | P1/P6 60 s MS = 4.2 [3.8, 4.6] |
| VoxC. | Res. 3.2s | 0.25 | P1 - P6 120 s MS | 232 | -10.66 [-12.39, -8.97] | <0.001 | -7.31 | P1/P6 120 s MS = 7.8 [7.0, 8.5] |
| VoxC. | Res. 3.2s | 0.25 | P1 - P6 300 s MS | 232 | -15.39 [-17.40, -13.41] | <0.001 | -12.33 | P1/P6 300 s MS = 14.7 [13.3, 16.2] |
| VoxC. | Res. 3.2s | 0.25 | P4 - P6 60 s AHC | 232 | -10.14 [-11.58, -8.80] | <0.001 | -8.81 | P4/P6 60 s AHC = 1.8 [1.7, 1.9] |
| VoxC. | Res. 3.2s | 0.25 | P4 - P6 120 s AHC | 232 | -13.64 [-15.44, -11.90] | <0.001 | -11.76 | P4/P6 120 s AHC = 2.6 [2.4, 2.8] |
| VoxC. | Res. 3.2s | 0.25 | P4 - P6 300 s AHC | 232 | -18.81 [-20.91, -16.72] | <0.001 | -17.41 | P4/P6 300 s AHC = 3.6 [3.3, 3.9] |
| AMI | Res. 3.2s | 0.25 | P1 - P6 60 s MS | 16 | -2.41 [-4.42, -0.45] | 0.051 | -3.07 | P1/P6 60 s MS = 3.5 [3.0, 4.1] |
| AMI | Res. 3.2s | 0.25 | P1 - P6 120 s MS | 16 | -4.21 [-7.75, -0.88] | 0.058 | -5.04 | P1/P6 120 s MS = 6.9 [6.0, 7.9] |
| AMI | Res. 3.2s | 0.25 | P1 - P6 300 s MS | 16 | -3.83 [-7.42, -0.52] | 0.093 | -4.68 | P1/P6 300 s MS = 12.7 [10.9, 14.4] |
| AMI | Res. 3.2s | 0.25 | P4 - P6 60 s AHC | 16 | -2.59 [-4.00, -1.16] | 0.002 | -2.72 | P4/P6 60 s AHC = 2.4 [2.0, 2.7] |
| AMI | Res. 3.2s | 0.25 | P4 - P6 120 s AHC | 16 | -4.91 [-7.03, -2.67] | 0.003 | -5.15 | P4/P6 120 s AHC = 4.0 [3.4, 4.6] |
| AMI | Res. 3.2s | 0.25 | P4 - P6 300 s AHC | 16 | -6.54 [-10.29, -3.04] | 0.003 | -6.22 | P4/P6 300 s AHC = 7.2 [6.0, 8.2] |
| VoxC. | ECAPA | 0.25 | P1 - P6 60 s MS | 232 | -9.09 [-10.52, -7.74] | <0.001 | -7.01 | P1/P6 60 s MS = 9.0 [8.1, 9.9] |
| VoxC. | ECAPA | 0.25 | P1 - P6 120 s MS | 232 | -12.55 [-14.24, -10.92] | <0.001 | -10.12 | P1/P6 120 s MS = 12.2 [11.0, 13.4] |
| VoxC. | ECAPA | 0.25 | P1 - P6 300 s MS | 232 | -17.92 [-19.99, -15.89] | <0.001 | -14.90 | P1/P6 300 s MS = 14.8 [13.4, 16.3] |
| VoxC. | ECAPA | 0.25 | P4 - P6 60 s AHC | 232 | -11.93 [-13.50, -10.44] | <0.001 | -9.77 | P4/P6 60 s AHC = 3.6 [3.2, 4.0] |
| VoxC. | ECAPA | 0.25 | P4 - P6 120 s AHC | 232 | -17.28 [-19.26, -15.40] | <0.001 | -14.62 | P4/P6 120 s AHC = 4.7 [4.2, 5.2] |
| VoxC. | ECAPA | 0.25 | P4 - P6 300 s AHC | 232 | -25.60 [-28.08, -23.24] | <0.001 | -22.82 | P4/P6 300 s AHC = 5.8 [5.2, 6.5] |
| AMI | ECAPA | 0.25 | P1 - P6 60 s MS | 16 | -5.07 [-8.32, -2.20] | 0.006 | -5.13 | P1/P6 60 s MS = 6.6 [5.3, 8.0] |
| AMI | ECAPA | 0.25 | P1 - P6 120 s MS | 16 | -4.56 [-6.99, -2.26] | 0.004 | -4.62 | P1/P6 120 s MS = 8.5 [6.8, 10.5] |
| AMI | ECAPA | 0.25 | P1 - P6 300 s MS | 16 | -6.50 [-10.09, -3.14] | 0.003 | -5.90 | P1/P6 300 s MS = 10.0 [8.1, 12.3] |
| AMI | ECAPA | 0.25 | P4 - P6 60 s AHC | 16 | -0.42 [-1.77, +0.84] | 0.597 | -0.28 | P4/P6 60 s AHC = 4.7 [3.7, 5.7] |
| AMI | ECAPA | 0.25 | P4 - P6 120 s AHC | 16 | -3.35 [-6.02, -0.90] | 0.044 | -2.98 | P4/P6 120 s AHC = 6.2 [4.9, 7.5] |
| AMI | ECAPA | 0.25 | P4 - P6 300 s AHC | 16 | -9.73 [-14.54, -5.48] | <0.001 | -9.62 | P4/P6 300 s AHC = 8.0 [6.3, 9.7] |
| VoxC. | ECAPA 1.6s | 0.25 | P1 - P6 60 s MS | 232 | -8.16 [-9.37, -7.02] | <0.001 | -6.38 | P1/P6 60 s MS = 6.9 [6.3, 7.5] |
| VoxC. | ECAPA 1.6s | 0.25 | P1 - P6 120 s MS | 232 | -11.77 [-13.37, -10.26] | <0.001 | -9.36 | P1/P6 120 s MS = 11.6 [10.6, 12.7] |
| VoxC. | ECAPA 1.6s | 0.25 | P1 - P6 300 s MS | 232 | -16.70 [-18.71, -14.76] | <0.001 | -14.00 | P1/P6 300 s MS = 18.9 [17.3, 20.7] |
| VoxC. | ECAPA 1.6s | 0.25 | P4 - P6 60 s AHC | 232 | -9.98 [-11.46, -8.53] | <0.001 | -8.66 | P4/P6 60 s AHC = 3.8 [3.5, 4.2] |
| VoxC. | ECAPA 1.6s | 0.25 | P4 - P6 120 s AHC | 232 | -14.33 [-16.20, -12.51] | <0.001 | -12.73 | P4/P6 120 s AHC = 5.4 [4.9, 5.9] |
| VoxC. | ECAPA 1.6s | 0.25 | P4 - P6 300 s AHC | 232 | -21.19 [-23.58, -18.89] | <0.001 | -19.62 | P4/P6 300 s AHC = 8.2 [7.4, 9.0] |
| AMI | ECAPA 1.6s | 0.25 | P1 - P6 60 s MS | 16 | -2.61 [-4.05, -1.26] | 0.002 | -2.26 | P1/P6 60 s MS = 5.5 [4.5, 6.6] |
| AMI | ECAPA 1.6s | 0.25 | P1 - P6 120 s MS | 16 | -3.99 [-6.34, -1.91] | 0.002 | -4.19 | P1/P6 120 s MS = 9.3 [7.6, 11.2] |
| AMI | ECAPA 1.6s | 0.25 | P1 - P6 300 s MS | 16 | -5.80 [-8.02, -3.67] | <0.001 | -5.40 | P1/P6 300 s MS = 14.7 [12.0, 17.7] |
| AMI | ECAPA 1.6s | 0.25 | P4 - P6 60 s AHC | 16 | +0.48 [-0.92, +1.87] | 0.706 | +0.70 | P4/P6 60 s AHC = 3.3 [2.5, 3.9] |
| AMI | ECAPA 1.6s | 0.25 | P4 - P6 120 s AHC | 16 | -1.99 [-4.49, +0.48] | 0.231 | -1.80 | P4/P6 120 s AHC = 5.2 [4.1, 6.2] |
| AMI | ECAPA 1.6s | 0.25 | P4 - P6 300 s AHC | 16 | -5.26 [-8.94, -1.84] | 0.011 | -4.80 | P4/P6 300 s AHC = 8.5 [6.5, 10.3] |
| VoxC. | ECAPA 3.2s | 0.25 | P1 - P6 60 s MS | 232 | -7.47 [-8.59, -6.40] | <0.001 | -6.10 | P1/P6 60 s MS = 2.9 [2.6, 3.2] |
| VoxC. | ECAPA 3.2s | 0.25 | P1 - P6 120 s MS | 232 | -10.64 [-12.11, -9.23] | <0.001 | -8.97 | P1/P6 120 s MS = 5.4 [4.9, 6.0] |
| VoxC. | ECAPA 3.2s | 0.25 | P1 - P6 300 s MS | 232 | -15.37 [-17.20, -13.57] | <0.001 | -13.30 | P1/P6 300 s MS = 9.8 [8.7, 10.9] |
| VoxC. | ECAPA 3.2s | 0.25 | P4 - P6 60 s AHC | 232 | -9.80 [-11.02, -8.62] | <0.001 | -9.33 | P4/P6 60 s AHC = 1.7 [1.5, 1.8] |
| VoxC. | ECAPA 3.2s | 0.25 | P4 - P6 120 s AHC | 232 | -14.01 [-15.66, -12.45] | <0.001 | -13.39 | P4/P6 120 s AHC = 2.3 [2.1, 2.5] |
| VoxC. | ECAPA 3.2s | 0.25 | P4 - P6 300 s AHC | 232 | -19.73 [-21.79, -17.73] | <0.001 | -19.49 | P4/P6 300 s AHC = 3.1 [2.9, 3.4] |
| AMI | ECAPA 3.2s | 0.25 | P1 - P6 60 s MS | 16 | -2.54 [-3.68, -1.48] | <0.001 | -2.61 | P1/P6 60 s MS = 1.9 [1.6, 2.3] |
| AMI | ECAPA 3.2s | 0.25 | P1 - P6 120 s MS | 16 | -3.87 [-5.54, -2.32] | <0.001 | -3.84 | P1/P6 120 s MS = 3.5 [2.9, 4.3] |
| AMI | ECAPA 3.2s | 0.25 | P1 - P6 300 s MS | 16 | -5.20 [-7.44, -3.17] | <0.001 | -5.04 | P1/P6 300 s MS = 6.5 [5.2, 8.1] |
| AMI | ECAPA 3.2s | 0.25 | P4 - P6 60 s AHC | 16 | -1.64 [-2.67, -0.68] | 0.009 | -1.45 | P4/P6 60 s AHC = 1.0 [0.815, 1.3] |
| AMI | ECAPA 3.2s | 0.25 | P4 - P6 120 s AHC | 16 | -3.46 [-5.34, -1.71] | 0.002 | -3.18 | P4/P6 120 s AHC = 1.8 [1.4, 2.1] |
| AMI | ECAPA 3.2s | 0.25 | P4 - P6 300 s AHC | 16 | -7.09 [-10.14, -4.27] | <0.001 | -6.81 | P4/P6 300 s AHC = 3.0 [2.3, 3.6] |
| VoxC. | WeSp. | 0.25 | P1 - P6 60 s MS | 232 | -9.79 [-11.18, -8.46] | <0.001 | -7.42 | P1/P6 60 s MS = 10.3 [9.5, 11.2] |
| VoxC. | WeSp. | 0.25 | P1 - P6 120 s MS | 232 | -13.77 [-15.60, -11.97] | <0.001 | -11.07 | P1/P6 120 s MS = 13.8 [12.7, 15.1] |
| VoxC. | WeSp. | 0.25 | P1 - P6 300 s MS | 232 | -18.93 [-21.11, -16.77] | <0.001 | -15.78 | P1/P6 300 s MS = 16.7 [15.3, 18.2] |
| VoxC. | WeSp. | 0.25 | P4 - P6 60 s AHC | 232 | -10.50 [-12.10, -8.96] | <0.001 | -8.10 | P4/P6 60 s AHC = 4.8 [4.3, 5.4] |
| VoxC. | WeSp. | 0.25 | P4 - P6 120 s AHC | 232 | -16.30 [-18.36, -14.33] | <0.001 | -12.95 | P4/P6 120 s AHC = 6.4 [5.7, 7.1] |
| VoxC. | WeSp. | 0.25 | P4 - P6 300 s AHC | 232 | -24.90 [-27.45, -22.44] | <0.001 | -21.66 | P4/P6 300 s AHC = 8.0 [7.1, 8.9] |
| AMI | WeSp. | 0.25 | P1 - P6 60 s MS | 16 | -3.64 [-5.55, -1.86] | 0.002 | -3.63 | P1/P6 60 s MS = 8.7 [7.3, 10.2] |
| AMI | WeSp. | 0.25 | P1 - P6 120 s MS | 16 | -4.45 [-7.14, -2.09] | 0.002 | -4.41 | P1/P6 120 s MS = 11.2 [9.4, 13.3] |
| AMI | WeSp. | 0.25 | P1 - P6 300 s MS | 16 | -6.62 [-9.13, -4.22] | <0.001 | -6.22 | P1/P6 300 s MS = 13.2 [11.0, 15.6] |
| AMI | WeSp. | 0.25 | P4 - P6 60 s AHC | 16 | +1.05 [-0.43, +2.44] | 0.130 | +1.39 | P4/P6 60 s AHC = 7.2 [5.8, 8.6] |
| AMI | WeSp. | 0.25 | P4 - P6 120 s AHC | 16 | -0.83 [-3.73, +1.78] | 0.782 | -0.34 | P4/P6 120 s AHC = 9.8 [7.9, 11.7] |
| AMI | WeSp. | 0.25 | P4 - P6 300 s AHC | 16 | -5.89 [-9.52, -2.35] | 0.021 | -5.43 | P4/P6 300 s AHC = 12.9 [10.4, 15.5] |
| VoxC. | WeSp. 1.6s | 0.25 | P1 - P6 60 s MS | 232 | -8.49 [-9.67, -7.33] | <0.001 | -6.58 | P1/P6 60 s MS = 5.1 [4.6, 5.5] |
| VoxC. | WeSp. 1.6s | 0.25 | P1 - P6 120 s MS | 232 | -12.26 [-13.86, -10.68] | <0.001 | -9.62 | P1/P6 120 s MS = 8.5 [7.7, 9.3] |
| VoxC. | WeSp. 1.6s | 0.25 | P1 - P6 300 s MS | 232 | -16.75 [-18.77, -14.76] | <0.001 | -14.09 | P1/P6 300 s MS = 13.7 [12.4, 15.0] |
| VoxC. | WeSp. 1.6s | 0.25 | P4 - P6 60 s AHC | 232 | -10.90 [-12.23, -9.64] | <0.001 | -9.28 | P4/P6 60 s AHC = 3.1 [2.8, 3.5] |
| VoxC. | WeSp. 1.6s | 0.25 | P4 - P6 120 s AHC | 232 | -15.02 [-16.81, -13.30] | <0.001 | -12.81 | P4/P6 120 s AHC = 4.8 [4.3, 5.2] |
| VoxC. | WeSp. 1.6s | 0.25 | P4 - P6 300 s AHC | 232 | -21.68 [-23.95, -19.48] | <0.001 | -19.75 | P4/P6 300 s AHC = 7.1 [6.4, 7.9] |
| AMI | WeSp. 1.6s | 0.25 | P1 - P6 60 s MS | 16 | -2.07 [-3.33, -0.83] | 0.016 | -2.09 | P1/P6 60 s MS = 2.8 [2.4, 3.3] |
| AMI | WeSp. 1.6s | 0.25 | P1 - P6 120 s MS | 16 | -3.24 [-5.20, -1.49] | 0.002 | -3.44 | P1/P6 120 s MS = 4.6 [3.9, 5.5] |
| AMI | WeSp. 1.6s | 0.25 | P1 - P6 300 s MS | 16 | -6.90 [-9.89, -4.08] | <0.001 | -6.86 | P1/P6 300 s MS = 7.2 [6.1, 8.5] |
| AMI | WeSp. 1.6s | 0.25 | P4 - P6 60 s AHC | 16 | -1.33 [-2.30, -0.49] | 0.009 | -1.32 | P4/P6 60 s AHC = 1.4 [1.1, 1.6] |
| AMI | WeSp. 1.6s | 0.25 | P4 - P6 120 s AHC | 16 | -3.16 [-5.34, -1.19] | 0.039 | -3.45 | P4/P6 120 s AHC = 2.2 [1.8, 2.6] |
| AMI | WeSp. 1.6s | 0.25 | P4 - P6 300 s AHC | 16 | -7.25 [-10.60, -4.27] | <0.001 | -7.09 | P4/P6 300 s AHC = 3.6 [3.0, 4.3] |
| VoxC. | WeSp. 3.2s | 0.25 | P1 - P6 60 s MS | 232 | -8.22 [-9.42, -7.10] | <0.001 | -6.72 | P1/P6 60 s MS = 3.5 [3.2, 3.9] |
| VoxC. | WeSp. 3.2s | 0.25 | P1 - P6 120 s MS | 232 | -11.16 [-12.70, -9.72] | <0.001 | -9.09 | P1/P6 120 s MS = 6.5 [5.9, 7.1] |
| VoxC. | WeSp. 3.2s | 0.25 | P1 - P6 300 s MS | 232 | -15.87 [-17.76, -14.02] | <0.001 | -13.44 | P1/P6 300 s MS = 12.4 [11.1, 13.6] |
| VoxC. | WeSp. 3.2s | 0.25 | P4 - P6 60 s AHC | 232 | -9.72 [-11.07, -8.46] | <0.001 | -9.08 | P4/P6 60 s AHC = 1.6 [1.4, 1.8] |
| VoxC. | WeSp. 3.2s | 0.25 | P4 - P6 120 s AHC | 232 | -13.84 [-15.60, -12.18] | <0.001 | -12.91 | P4/P6 120 s AHC = 2.7 [2.4, 2.9] |
| VoxC. | WeSp. 3.2s | 0.25 | P4 - P6 300 s AHC | 232 | -19.54 [-21.71, -17.45] | <0.001 | -18.97 | P4/P6 300 s AHC = 3.7 [3.4, 4.1] |
| AMI | WeSp. 3.2s | 0.25 | P1 - P6 60 s MS | 16 | -2.03 [-3.15, -0.88] | 0.003 | -2.01 | P1/P6 60 s MS = 2.4 [2.1, 2.8] |
| AMI | WeSp. 3.2s | 0.25 | P1 - P6 120 s MS | 16 | -3.63 [-5.58, -1.76] | <0.001 | -3.51 | P1/P6 120 s MS = 4.5 [3.8, 5.2] |
| AMI | WeSp. 3.2s | 0.25 | P1 - P6 300 s MS | 16 | -6.91 [-10.02, -4.11] | <0.001 | -6.77 | P1/P6 300 s MS = 8.1 [6.9, 9.5] |
| AMI | WeSp. 3.2s | 0.25 | P4 - P6 60 s AHC | 16 | -1.30 [-2.41, -0.26] | 0.078 | -1.02 | P4/P6 60 s AHC = 1.5 [1.2, 1.7] |
| AMI | WeSp. 3.2s | 0.25 | P4 - P6 120 s AHC | 16 | -3.15 [-5.16, -1.29] | 0.004 | -2.91 | P4/P6 120 s AHC = 2.5 [2.1, 2.9] |
| AMI | WeSp. 3.2s | 0.25 | P4 - P6 300 s AHC | 16 | -6.67 [-10.48, -3.32] | 0.002 | -6.23 | P4/P6 300 s AHC = 4.5 [3.7, 5.3] |

Paired per-file comparison on test, causal DER (points). Mean diff.: mean of the per-file differences A - B (negative: A is better), percentile bootstrap 95% CI over files (fixed seed). p: two-sided Wilcoxon signed-rank test. Pooled: difference A - B of the dscore DERs. CPU ratio: total CPU time of the costlier method divided by that of the cheaper one, bootstrap 95% CI. c: collar in s.

### Table 21: P1 vote threshold on the dev subset

| Set | Emb. | Vote thr. | DER pooled | DER file mean | Re-cl. % | ms/step |
|---|---|---:|---:|---:|---:|---:|
| VoxC. | Res. | 0 | 12.39 | 12.63 | 16.7 | 11.8 |
| VoxC. | Res. | 0.15 | 12.39 | 12.63 | 16.7 | 11.8 |
| VoxC. | Res. | 0.3 | 12.32 | 12.58 | 16.7 | 11.8 |
| VoxC. | Res. | 0.4* | 12.16 | 12.41 | 16.8 | 11.8 |
| VoxC. | Res. | 0.5 | 12.20 | 12.43 | 17.0 | 11.9 |
| VoxC. | Res. | 0.6 | 12.39 | 12.49 | 17.5 | 12.2 |
| VoxC. | Res. | 0.8 | 12.50 | 12.83 | 19.0 | 13.0 |
| VoxC. | Res. | 0.9 | 12.74 | 12.96 | 20.2 | 14.7 |
| VoxC. | Res. | B4 | 12.89 | 13.27 | 100.0 | 68.6 |
| VoxC. | Res. | B3 | - | 12.85 | 0.0 | 0.048 |
| -- |
| VoxC. | Res. 1.6s | 0* | 12.10 | 12.20 | 17.4 | 6.23 |
| VoxC. | Res. 1.6s | 0.15 | 12.10 | 12.20 | 17.4 | 5.97 |
| VoxC. | Res. 1.6s | 0.3 | 12.10 | 12.20 | 17.4 | 6.07 |
| VoxC. | Res. 1.6s | 0.4 | 12.14 | 12.23 | 17.5 | 6.07 |
| VoxC. | Res. 1.6s | 0.5 | 12.11 | 12.17 | 17.9 | 6.11 |
| VoxC. | Res. 1.6s | 0.6 | 12.31 | 12.45 | 19.2 | 6.62 |
| VoxC. | Res. 1.6s | 0.8 | 12.52 | 12.75 | 22.2 | 7.51 |
| VoxC. | Res. 1.6s | 0.9 | 12.55 | 12.79 | 24.5 | 8.48 |
| VoxC. | Res. 1.6s | B4 | 12.48 | 12.66 | 100.0 | 46.7 |
| VoxC. | Res. 1.6s | B3 | - | 9.25 | 0.0 | 0.047 |
| -- |
| VoxC. | Res. 3.2s | 0 | 11.80 | 12.29 | 21.1 | 2.96 |
| VoxC. | Res. 3.2s | 0.15 | 11.80 | 12.29 | 21.1 | 3.00 |
| VoxC. | Res. 3.2s | 0.3 | 11.80 | 12.29 | 21.1 | 2.97 |
| VoxC. | Res. 3.2s | 0.4 | 11.83 | 12.31 | 21.4 | 3.01 |
| VoxC. | Res. 3.2s | 0.5 | 11.82 | 12.21 | 22.2 | 3.12 |
| VoxC. | Res. 3.2s | 0.6* | 11.73 | 12.27 | 24.8 | 3.77 |
| VoxC. | Res. 3.2s | 0.8 | 12.00 | 12.31 | 30.7 | 5.26 |
| VoxC. | Res. 3.2s | 0.9 | 12.41 | 12.71 | 34.0 | 5.95 |
| VoxC. | Res. 3.2s | B4 | 13.18 | 13.08 | 100.0 | 28.7 |
| VoxC. | Res. 3.2s | B3 | - | 9.82 | 0.0 | 0.045 |
| -- |
| VoxC. | ECAPA | 0 | 10.49 | 10.05 | 10.0 | 6.93 |
| VoxC. | ECAPA | 0.15 | 10.49 | 10.05 | 10.0 | 6.95 |
| VoxC. | ECAPA | 0.3 | 9.88 | 9.58 | 10.1 | 6.98 |
| VoxC. | ECAPA | 0.4 | 9.78 | 9.40 | 10.1 | 6.98 |
| VoxC. | ECAPA | 0.5 | 9.76 | 9.39 | 10.2 | 7.07 |
| VoxC. | ECAPA | 0.6* | 9.66 | 9.08 | 10.4 | 7.25 |
| VoxC. | ECAPA | 0.8 | 9.81 | 9.21 | 11.5 | 7.78 |
| VoxC. | ECAPA | 0.9 | 9.80 | 9.20 | 12.5 | 8.31 |
| VoxC. | ECAPA | B4 | 9.60 | 9.01 | 100.0 | 66.1 |
| VoxC. | ECAPA | B3 | - | 4.67 | 0.0 | 0.046 |
| -- |
| VoxC. | ECAPA 1.6s | 0 | 9.69 | 9.12 | 16.0 | 6.21 |
| VoxC. | ECAPA 1.6s | 0.15 | 9.69 | 9.12 | 16.0 | 5.93 |
| VoxC. | ECAPA 1.6s | 0.3 | 9.69 | 9.12 | 16.0 | 5.90 |
| VoxC. | ECAPA 1.6s | 0.4 | 9.69 | 9.12 | 16.2 | 5.97 |
| VoxC. | ECAPA 1.6s | 0.5 | 9.67 | 9.10 | 16.4 | 5.87 |
| VoxC. | ECAPA 1.6s | 0.6 | 9.67 | 9.08 | 17.1 | 6.03 |
| VoxC. | ECAPA 1.6s | 0.8* | 9.54 | 8.98 | 19.6 | 6.56 |
| VoxC. | ECAPA 1.6s | 0.9 | 9.68 | 9.07 | 22.3 | 7.41 |
| VoxC. | ECAPA 1.6s | B4 | 10.02 | 9.28 | 100.0 | 44.4 |
| VoxC. | ECAPA 1.6s | B3 | - | 4.38 | 0.0 | 0.045 |
| -- |
| VoxC. | ECAPA 3.2s | 0* | 8.99 | 8.88 | 17.6 | 2.91 |
| VoxC. | ECAPA 3.2s | 0.15 | 8.99 | 8.88 | 17.6 | 2.98 |
| VoxC. | ECAPA 3.2s | 0.3 | 8.99 | 8.88 | 17.6 | 2.95 |
| VoxC. | ECAPA 3.2s | 0.4 | 8.99 | 8.88 | 17.7 | 2.96 |
| VoxC. | ECAPA 3.2s | 0.5 | 9.01 | 8.90 | 18.1 | 3.01 |
| VoxC. | ECAPA 3.2s | 0.6 | 10.07 | 9.54 | 19.7 | 3.25 |
| VoxC. | ECAPA 3.2s | 0.8 | 9.95 | 9.47 | 23.8 | 3.69 |
| VoxC. | ECAPA 3.2s | 0.9 | 9.95 | 9.47 | 28.2 | 4.18 |
| VoxC. | ECAPA 3.2s | B4 | 9.53 | 9.17 | 100.0 | 27.6 |
| VoxC. | ECAPA 3.2s | B3 | - | 6.14 | 0.0 | 0.045 |
| -- |
| VoxC. | WeSp. | 0 | 9.54 | 9.48 | 12.2 | 8.42 |
| VoxC. | WeSp. | 0.15 | 9.54 | 9.48 | 12.2 | 8.38 |
| VoxC. | WeSp. | 0.3 | 9.34 | 9.28 | 12.2 | 8.39 |
| VoxC. | WeSp. | 0.4 | 9.32 | 9.26 | 12.2 | 8.38 |
| VoxC. | WeSp. | 0.5 | 9.27 | 9.23 | 12.3 | 8.42 |
| VoxC. | WeSp. | 0.6* | 9.08 | 9.12 | 12.5 | 8.56 |
| VoxC. | WeSp. | 0.8 | 9.32 | 9.27 | 13.7 | 9.21 |
| VoxC. | WeSp. | 0.9 | 9.42 | 9.33 | 14.8 | 9.86 |
| VoxC. | WeSp. | B4 | 10.40 | 10.48 | 100.0 | 65.4 |
| VoxC. | WeSp. | B3 | - | 4.12 | 0.0 | 0.048 |
| -- |
| VoxC. | WeSp. 1.6s | 0 | 9.58 | 9.06 | 13.3 | 4.34 |
| VoxC. | WeSp. 1.6s | 0.15 | 9.58 | 9.06 | 13.3 | 4.47 |
| VoxC. | WeSp. 1.6s | 0.3 | 9.58 | 9.06 | 13.3 | 4.32 |
| VoxC. | WeSp. 1.6s | 0.4 | 9.58 | 9.06 | 13.4 | 4.39 |
| VoxC. | WeSp. 1.6s | 0.5 | 9.58 | 9.06 | 13.5 | 4.39 |
| VoxC. | WeSp. 1.6s | 0.6* | 9.46 | 8.90 | 14.4 | 4.60 |
| VoxC. | WeSp. 1.6s | 0.8 | 9.66 | 9.13 | 17.4 | 5.51 |
| VoxC. | WeSp. 1.6s | 0.9 | 10.06 | 9.25 | 19.9 | 6.20 |
| VoxC. | WeSp. 1.6s | B4 | 9.47 | 8.78 | 100.0 | 43.5 |
| VoxC. | WeSp. 1.6s | B3 | - | 4.69 | 0.0 | 0.048 |
| -- |
| VoxC. | WeSp. 3.2s | 0* | 8.88 | 8.56 | 19.1 | 3.27 |
| VoxC. | WeSp. 3.2s | 0.15 | 8.88 | 8.56 | 19.1 | 3.31 |
| VoxC. | WeSp. 3.2s | 0.3 | 8.88 | 8.56 | 19.1 | 3.32 |
| VoxC. | WeSp. 3.2s | 0.4 | 8.88 | 8.56 | 19.2 | 3.31 |
| VoxC. | WeSp. 3.2s | 0.5 | 9.00 | 8.71 | 19.9 | 3.40 |
| VoxC. | WeSp. 3.2s | 0.6 | 9.41 | 9.04 | 21.3 | 3.52 |
| VoxC. | WeSp. 3.2s | 0.8 | 9.29 | 9.00 | 25.6 | 3.97 |
| VoxC. | WeSp. 3.2s | 0.9 | 9.29 | 9.00 | 29.7 | 4.57 |
| VoxC. | WeSp. 3.2s | B4 | 9.42 | 9.00 | 100.0 | 27.3 |
| VoxC. | WeSp. 3.2s | B3 | - | 6.02 | 0.0 | 0.048 |
| -- |
| AMI | Res. | 0 | 27.30 | 30.73 | 13.2 | 10.1 |
| AMI | Res. | 0.15 | 27.30 | 30.73 | 13.2 | 10.1 |
| AMI | Res. | 0.3 | 27.31 | 30.78 | 13.2 | 10.1 |
| AMI | Res. | 0.4 | 27.57 | 31.04 | 13.4 | 10.2 |
| AMI | Res. | 0.5* | 27.02 | 30.85 | 14.0 | 10.5 |
| AMI | Res. | 0.6 | 27.26 | 31.27 | 16.0 | 12.1 |
| AMI | Res. | 0.8 | 27.37 | 31.19 | 20.5 | 15.8 |
| AMI | Res. | 0.9 | 27.28 | 31.05 | 24.3 | 19.2 |
| AMI | Res. | B4 | 28.27 | 31.92 | 100.0 | 76.0 |
| AMI | Res. | B3 | - | 29.11 | 0.0 | 0.044 |
| -- |
| AMI | Res. 1.6s | 0* | 21.84 | 25.35 | 24.6 | 19.0 |
| AMI | Res. 1.6s | 0.15 | 21.84 | 25.35 | 24.6 | 19.1 |
| AMI | Res. 1.6s | 0.3 | 21.84 | 25.35 | 24.6 | 19.0 |
| AMI | Res. 1.6s | 0.4 | 21.99 | 25.59 | 24.7 | 19.0 |
| AMI | Res. 1.6s | 0.5 | 22.15 | 25.85 | 25.3 | 19.4 |
| AMI | Res. 1.6s | 0.6 | 21.95 | 25.59 | 27.2 | 20.6 |
| AMI | Res. 1.6s | 0.8 | 22.18 | 25.94 | 32.1 | 23.7 |
| AMI | Res. 1.6s | 0.9 | 22.11 | 25.77 | 35.2 | 26.0 |
| AMI | Res. 1.6s | B4 | 23.31 | 27.15 | 100.0 | 71.2 |
| AMI | Res. 1.6s | B3 | - | 27.30 | 0.0 | 0.052 |
| -- |
| AMI | Res. 3.2s | 0 | 23.90 | 27.61 | 21.0 | 13.9 |
| AMI | Res. 3.2s | 0.15 | 23.90 | 27.61 | 21.0 | 14.2 |
| AMI | Res. 3.2s | 0.3 | 23.82 | 27.56 | 21.0 | 13.8 |
| AMI | Res. 3.2s | 0.4 | 23.71 | 27.46 | 21.1 | 14.2 |
| AMI | Res. 3.2s | 0.5 | 23.68 | 27.44 | 21.8 | 14.5 |
| AMI | Res. 3.2s | 0.6* | 23.23 | 26.59 | 24.5 | 16.0 |
| AMI | Res. 3.2s | 0.8 | 23.32 | 26.69 | 30.9 | 19.7 |
| AMI | Res. 3.2s | 0.9 | 23.47 | 26.85 | 35.5 | 22.8 |
| AMI | Res. 3.2s | B4 | 23.69 | 27.03 | 100.0 | 63.9 |
| AMI | Res. 3.2s | B3 | - | 26.78 | 0.0 | 0.050 |
| -- |
| AMI | ECAPA | 0 | 17.42 | 19.09 | 13.7 | 11.1 |
| AMI | ECAPA | 0.15 | 17.42 | 19.09 | 13.7 | 11.2 |
| AMI | ECAPA | 0.3 | 17.12 | 18.82 | 13.8 | 11.3 |
| AMI | ECAPA | 0.4 | 17.14 | 18.73 | 13.8 | 11.3 |
| AMI | ECAPA | 0.5* | 17.08 | 18.68 | 13.9 | 11.4 |
| AMI | ECAPA | 0.6 | 17.21 | 18.83 | 14.8 | 12.1 |
| AMI | ECAPA | 0.8 | 17.43 | 19.04 | 17.1 | 13.7 |
| AMI | ECAPA | 0.9 | 17.63 | 19.26 | 19.5 | 14.8 |
| AMI | ECAPA | B4 | 18.88 | 20.23 | 100.0 | 75.3 |
| AMI | ECAPA | B3 | - | 18.05 | 0.0 | 0.044 |
| -- |
| AMI | ECAPA 1.6s | 0 | 16.79 | 17.74 | 23.5 | 17.2 |
| AMI | ECAPA 1.6s | 0.15 | 16.79 | 17.74 | 23.5 | 16.8 |
| AMI | ECAPA 1.6s | 0.3 | 16.79 | 17.74 | 23.5 | 16.7 |
| AMI | ECAPA 1.6s | 0.4 | 16.77 | 17.73 | 23.5 | 17.0 |
| AMI | ECAPA 1.6s | 0.5 | 16.80 | 17.78 | 23.6 | 17.0 |
| AMI | ECAPA 1.6s | 0.6* | 16.68 | 17.61 | 24.1 | 17.1 |
| AMI | ECAPA 1.6s | 0.8 | 16.81 | 17.75 | 25.5 | 18.1 |
| AMI | ECAPA 1.6s | 0.9 | 17.03 | 18.01 | 27.5 | 19.0 |
| AMI | ECAPA 1.6s | B4 | 17.98 | 19.09 | 100.0 | 68.1 |
| AMI | ECAPA 1.6s | B3 | - | 16.10 | 0.0 | 0.055 |
| -- |
| AMI | ECAPA 3.2s | 0* | 17.34 | 17.65 | 13.7 | 7.89 |
| AMI | ECAPA 3.2s | 0.15 | 17.34 | 17.65 | 13.7 | 7.90 |
| AMI | ECAPA 3.2s | 0.3 | 17.34 | 17.65 | 13.7 | 7.87 |
| AMI | ECAPA 3.2s | 0.4 | 17.34 | 17.65 | 13.7 | 7.83 |
| AMI | ECAPA 3.2s | 0.5 | 17.34 | 17.65 | 13.9 | 7.85 |
| AMI | ECAPA 3.2s | 0.6 | 17.48 | 17.82 | 15.1 | 8.53 |
| AMI | ECAPA 3.2s | 0.8 | 17.65 | 18.02 | 18.5 | 10.6 |
| AMI | ECAPA 3.2s | 0.9 | 18.00 | 18.47 | 21.7 | 13.1 |
| AMI | ECAPA 3.2s | B4 | 18.28 | 18.73 | 100.0 | 63.6 |
| AMI | ECAPA 3.2s | B3 | - | 17.67 | 0.0 | 0.057 |
| -- |
| AMI | WeSp. | 0 | 16.60 | 17.39 | 20.4 | 16.5 |
| AMI | WeSp. | 0.15 | 16.60 | 17.39 | 20.4 | 16.5 |
| AMI | WeSp. | 0.3 | 16.42 | 17.27 | 20.4 | 16.5 |
| AMI | WeSp. | 0.4 | 16.33 | 17.12 | 20.5 | 16.5 |
| AMI | WeSp. | 0.5* | 16.00 | 16.72 | 20.6 | 16.6 |
| AMI | WeSp. | 0.6 | 16.30 | 17.10 | 21.2 | 17.0 |
| AMI | WeSp. | 0.8 | 16.44 | 17.30 | 23.2 | 18.4 |
| AMI | WeSp. | 0.9 | 16.55 | 17.40 | 25.4 | 19.8 |
| AMI | WeSp. | B4 | 17.69 | 18.60 | 100.0 | 77.2 |
| AMI | WeSp. | B3 | - | 16.92 | 0.0 | 0.050 |
| -- |
| AMI | WeSp. 1.6s | 0* | 16.33 | 17.40 | 13.3 | 9.10 |
| AMI | WeSp. 1.6s | 0.15 | 16.33 | 17.40 | 13.3 | 9.11 |
| AMI | WeSp. 1.6s | 0.3 | 16.33 | 17.40 | 13.3 | 9.17 |
| AMI | WeSp. 1.6s | 0.4 | 16.33 | 17.40 | 13.3 | 9.10 |
| AMI | WeSp. 1.6s | 0.5 | 16.34 | 17.41 | 13.5 | 9.21 |
| AMI | WeSp. 1.6s | 0.6 | 16.68 | 17.78 | 14.3 | 9.78 |
| AMI | WeSp. 1.6s | 0.8 | 16.49 | 17.36 | 16.4 | 11.2 |
| AMI | WeSp. 1.6s | 0.9 | 16.74 | 17.61 | 19.2 | 12.9 |
| AMI | WeSp. 1.6s | B4 | 17.17 | 18.16 | 100.0 | 69.2 |
| AMI | WeSp. 1.6s | B3 | - | 19.19 | 0.0 | 0.066 |
| -- |
| AMI | WeSp. 3.2s | 0 | 17.89 | 18.28 | 20.2 | 12.3 |
| AMI | WeSp. 3.2s | 0.15 | 17.89 | 18.28 | 20.2 | 12.2 |
| AMI | WeSp. 3.2s | 0.3 | 17.89 | 18.28 | 20.2 | 12.3 |
| AMI | WeSp. 3.2s | 0.4 | 17.85 | 18.25 | 20.3 | 12.3 |
| AMI | WeSp. 3.2s | 0.5 | 17.84 | 18.24 | 20.4 | 12.3 |
| AMI | WeSp. 3.2s | 0.6* | 17.43 | 17.92 | 21.5 | 12.9 |
| AMI | WeSp. 3.2s | 0.8 | 17.43 | 17.91 | 23.8 | 14.2 |
| AMI | WeSp. 3.2s | 0.9 | 17.56 | 18.06 | 26.6 | 15.7 |
| AMI | WeSp. 3.2s | B4 | 18.02 | 18.73 | 100.0 | 62.2 |
| AMI | WeSp. 3.2s | B3 | - | 16.07 | 0.0 | 0.051 |

Dev subset. P1 causal DER (%) as the vote threshold varies; * the dev-selected threshold (lowest pooled causal DER). File mean: mean of the per-file DERs on the same files, also for the B4 and B3 reference rows. B3 has no pooled value here: its dev run covers the whole dev split, not only the subset.

### Table 22: P2 vote threshold on the dev subset

| Set | Emb. | Vote thr. | DER pooled | DER file mean | Re-cl. % | ms/step |
|---|---|---:|---:|---:|---:|---:|
| VoxC. | Res. | 0 | 12.46 | 12.92 | 16.6 | 12.2 |
| VoxC. | Res. | 0.3* | 12.33 | 12.83 | 16.6 | 12.2 |
| VoxC. | Res. | 0.5 | 12.45 | 12.87 | 17.0 | 12.2 |
| VoxC. | Res. | 0.8 | 12.54 | 12.86 | 19.0 | 13.3 |
| VoxC. | Res. | B4 | 12.89 | 13.27 | 100.0 | 68.6 |
| VoxC. | Res. | B3 | - | 12.85 | 0.0 | 0.048 |
| -- |
| VoxC. | ECAPA | 0 | 10.69 | 10.14 | 10.0 | 7.12 |
| VoxC. | ECAPA | 0.3 | 9.87 | 9.49 | 10.1 | 7.16 |
| VoxC. | ECAPA | 0.5* | 9.77 | 9.38 | 10.1 | 7.22 |
| VoxC. | ECAPA | 0.8 | 9.80 | 9.20 | 11.5 | 7.92 |
| VoxC. | ECAPA | B4 | 9.60 | 9.01 | 100.0 | 66.1 |
| VoxC. | ECAPA | B3 | - | 4.67 | 0.0 | 0.046 |
| -- |
| AMI | Res. | 0 | 28.52 | 32.00 | 13.1 | 10.4 |
| AMI | Res. | 0.3 | 28.39 | 31.99 | 13.2 | 10.4 |
| AMI | Res. | 0.5 | 27.64 | 31.33 | 14.0 | 10.8 |
| AMI | Res. | 0.8* | 27.39 | 31.19 | 20.6 | 15.9 |
| AMI | Res. | B4 | 28.27 | 31.92 | 100.0 | 76.0 |
| AMI | Res. | B3 | - | 29.11 | 0.0 | 0.044 |
| -- |
| AMI | ECAPA | 0 | 18.10 | 19.81 | 13.7 | 11.5 |
| AMI | ECAPA | 0.3 | 18.02 | 19.73 | 13.7 | 11.9 |
| AMI | ECAPA | 0.5 | 17.49 | 19.12 | 13.9 | 11.6 |
| AMI | ECAPA | 0.8* | 17.45 | 19.07 | 17.1 | 12.6 |
| AMI | ECAPA | B4 | 18.88 | 20.23 | 100.0 | 75.3 |
| AMI | ECAPA | B3 | - | 18.05 | 0.0 | 0.044 |

Dev subset. P2 causal DER (%) as the vote threshold varies; * the dev-selected threshold (lowest pooled causal DER). File mean: mean of the per-file DERs on the same files, also for the B4 and B3 reference rows. B3 has no pooled value here: its dev run covers the whole dev split, not only the subset.

### Table 23: P3 gate similarity on the dev subset

| Set | Emb. | Gate sim. | DER pooled | DER file mean | Re-cl. % | ms/step |
|---|---|---:|---:|---:|---:|---:|
| VoxC. | Res. | 0.7 | 14.46 | 14.45 | 4.4 | 3.16 |
| VoxC. | Res. | 0.75* | 12.44 | 12.79 | 9.4 | 6.34 |
| VoxC. | Res. | 0.8 | 12.50 | 12.65 | 20.8 | 13.6 |
| VoxC. | Res. | 0.85 | 12.70 | 13.12 | 50.3 | 31.6 |
| VoxC. | Res. | 0.9 | 12.88 | 13.26 | 92.0 | 56.4 |
| VoxC. | Res. | 0.99 | 12.89 | 13.27 | 100.0 | 60.7 |
| VoxC. | Res. | B4 | 12.89 | 13.27 | 100.0 | 68.6 |
| VoxC. | Res. | B3 | - | 12.85 | 0.0 | 0.048 |
| -- |
| VoxC. | Res. 1.6s | 0.6 | 28.77 | 26.88 | 1.0 | 0.331 |
| VoxC. | Res. 1.6s | 0.65 | 22.48 | 23.01 | 1.6 | 0.548 |
| VoxC. | Res. 1.6s | 0.7 | 16.76 | 17.58 | 3.1 | 1.25 |
| VoxC. | Res. 1.6s | 0.75 | 15.06 | 14.42 | 5.7 | 2.54 |
| VoxC. | Res. 1.6s | 0.8 | 12.21 | 12.43 | 10.9 | 4.89 |
| VoxC. | Res. 1.6s | 0.85* | 12.01 | 12.05 | 24.5 | 11.0 |
| VoxC. | Res. 1.6s | 0.9 | 12.37 | 12.62 | 63.9 | 28.9 |
| VoxC. | Res. 1.6s | 0.95 | 12.48 | 12.66 | 99.6 | 45.5 |
| VoxC. | Res. 1.6s | 0.99 | 12.48 | 12.66 | 100.0 | 45.6 |
| VoxC. | Res. 1.6s | B4 | 12.48 | 12.66 | 100.0 | 46.7 |
| VoxC. | Res. 1.6s | B3 | - | 9.25 | 0.0 | 0.047 |
| -- |
| VoxC. | Res. 3.2s | 0.65 | 28.84 | 28.06 | 1.7 | 0.295 |
| VoxC. | Res. 3.2s | 0.7 | 22.91 | 23.49 | 2.6 | 0.500 |
| VoxC. | Res. 3.2s | 0.75 | 16.64 | 15.95 | 4.5 | 0.899 |
| VoxC. | Res. 3.2s | 0.8 | 12.23 | 12.40 | 7.0 | 1.61 |
| VoxC. | Res. 3.2s | 0.85* | 11.60 | 11.87 | 13.6 | 3.31 |
| VoxC. | Res. 3.2s | 0.9 | 12.81 | 12.82 | 33.9 | 9.19 |
| VoxC. | Res. 3.2s | 0.95 | 13.15 | 13.04 | 92.5 | 26.6 |
| VoxC. | Res. 3.2s | 0.99 | 13.18 | 13.08 | 100.0 | 29.2 |
| VoxC. | Res. 3.2s | B4 | 13.18 | 13.08 | 100.0 | 28.7 |
| VoxC. | Res. 3.2s | B3 | - | 9.82 | 0.0 | 0.045 |
| -- |
| VoxC. | ECAPA | 0.25 | 10.96 | 10.29 | 5.2 | 3.53 |
| VoxC. | ECAPA | 0.3 | 10.94 | 10.34 | 6.7 | 4.54 |
| VoxC. | ECAPA | 0.35 | 10.51 | 9.95 | 8.3 | 5.60 |
| VoxC. | ECAPA | 0.4 | 9.91 | 9.49 | 10.6 | 7.13 |
| VoxC. | ECAPA | 0.45 | 10.27 | 9.73 | 13.6 | 9.13 |
| VoxC. | ECAPA | 0.55* | 9.41 | 8.94 | 24.5 | 15.9 |
| VoxC. | ECAPA | 0.65 | 9.55 | 9.02 | 51.8 | 32.1 |
| VoxC. | ECAPA | 0.75 | 9.61 | 9.03 | 90.1 | 54.7 |
| VoxC. | ECAPA | 0.85 | 9.61 | 9.02 | 99.8 | 59.7 |
| VoxC. | ECAPA | B4 | 9.60 | 9.01 | 100.0 | 66.1 |
| VoxC. | ECAPA | B3 | - | 4.67 | 0.0 | 0.046 |
| -- |
| VoxC. | ECAPA 1.6s | 0.2 | 12.76 | 11.90 | 4.2 | 1.78 |
| VoxC. | ECAPA 1.6s | 0.25 | 11.27 | 10.07 | 5.5 | 2.41 |
| VoxC. | ECAPA 1.6s | 0.3 | 10.02 | 9.15 | 6.6 | 3.02 |
| VoxC. | ECAPA 1.6s | 0.35 | 10.08 | 9.20 | 8.1 | 3.87 |
| VoxC. | ECAPA 1.6s | 0.4 | 10.49 | 9.63 | 9.5 | 4.45 |
| VoxC. | ECAPA 1.6s | 0.45 | 9.83 | 9.21 | 11.4 | 5.40 |
| VoxC. | ECAPA 1.6s | 0.5 | 9.54 | 8.98 | 13.8 | 6.34 |
| VoxC. | ECAPA 1.6s | 0.55* | 9.42 | 8.88 | 17.5 | 8.01 |
| VoxC. | ECAPA 1.6s | 0.65 | 9.63 | 9.03 | 31.9 | 14.0 |
| VoxC. | ECAPA 1.6s | 0.75 | 9.93 | 9.26 | 67.8 | 29.3 |
| VoxC. | ECAPA 1.6s | 0.85 | 10.00 | 9.28 | 99.2 | 43.4 |
| VoxC. | ECAPA 1.6s | 0.95 | 10.02 | 9.28 | 100.0 | 43.8 |
| VoxC. | ECAPA 1.6s | B4 | 10.02 | 9.28 | 100.0 | 44.4 |
| VoxC. | ECAPA 1.6s | B3 | - | 4.38 | 0.0 | 0.045 |
| -- |
| VoxC. | ECAPA 3.2s | 0.3 | 10.41 | 9.99 | 6.1 | 1.53 |
| VoxC. | ECAPA 3.2s | 0.35 | 9.44 | 9.25 | 7.2 | 1.91 |
| VoxC. | ECAPA 3.2s | 0.4 | 9.12 | 8.85 | 8.4 | 2.28 |
| VoxC. | ECAPA 3.2s | 0.45 | 8.77 | 8.57 | 9.6 | 2.73 |
| VoxC. | ECAPA 3.2s | 0.5 | 8.67 | 8.57 | 11.2 | 3.05 |
| VoxC. | ECAPA 3.2s | 0.55* | 8.65 | 8.48 | 13.5 | 3.70 |
| VoxC. | ECAPA 3.2s | 0.6 | 9.07 | 8.69 | 17.1 | 4.45 |
| VoxC. | ECAPA 3.2s | 0.65 | 9.05 | 8.69 | 21.7 | 5.66 |
| VoxC. | ECAPA 3.2s | 0.75 | 9.47 | 9.13 | 42.9 | 11.3 |
| VoxC. | ECAPA 3.2s | 0.85 | 9.50 | 9.16 | 90.0 | 24.6 |
| VoxC. | ECAPA 3.2s | 0.95 | 9.53 | 9.17 | 100.0 | 27.3 |
| VoxC. | ECAPA 3.2s | 0.99 | 9.53 | 9.17 | 100.0 | 27.4 |
| VoxC. | ECAPA 3.2s | B4 | 9.53 | 9.17 | 100.0 | 27.6 |
| VoxC. | ECAPA 3.2s | B3 | - | 6.14 | 0.0 | 0.045 |
| -- |
| VoxC. | WeSp. | 0.1 | 16.28 | 16.04 | 0.7 | 0.848 |
| VoxC. | WeSp. | 0.15 | 15.41 | 14.84 | 1.5 | 1.34 |
| VoxC. | WeSp. | 0.2 | 13.04 | 12.17 | 2.5 | 2.10 |
| VoxC. | WeSp. | 0.25 | 11.76 | 10.73 | 3.6 | 2.88 |
| VoxC. | WeSp. | 0.3 | 10.52 | 9.78 | 4.9 | 3.79 |
| VoxC. | WeSp. | 0.35 | 10.67 | 10.32 | 6.2 | 4.70 |
| VoxC. | WeSp. | 0.4 | 10.46 | 10.03 | 7.6 | 5.72 |
| VoxC. | WeSp. | 0.45 | 10.28 | 9.87 | 9.4 | 7.02 |
| VoxC. | WeSp. | 0.55* | 10.15 | 9.94 | 15.5 | 11.2 |
| VoxC. | WeSp. | 0.65 | 10.68 | 10.77 | 30.8 | 21.5 |
| VoxC. | WeSp. | 0.75 | 10.41 | 10.56 | 68.0 | 45.7 |
| VoxC. | WeSp. | 0.85 | 10.40 | 10.48 | 98.8 | 65.6 |
| VoxC. | WeSp. | B4 | 10.40 | 10.48 | 100.0 | 65.4 |
| VoxC. | WeSp. | B3 | - | 4.12 | 0.0 | 0.048 |
| -- |
| VoxC. | WeSp. 1.6s | 0.2 | 15.33 | 15.10 | 2.9 | 1.24 |
| VoxC. | WeSp. 1.6s | 0.25 | 12.23 | 11.52 | 4.3 | 1.96 |
| VoxC. | WeSp. 1.6s | 0.3 | 10.83 | 10.50 | 5.4 | 2.56 |
| VoxC. | WeSp. 1.6s | 0.35 | 10.44 | 10.02 | 6.5 | 3.36 |
| VoxC. | WeSp. 1.6s | 0.4 | 9.92 | 9.45 | 7.5 | 3.58 |
| VoxC. | WeSp. 1.6s | 0.45 | 9.32 | 8.81 | 8.9 | 4.23 |
| VoxC. | WeSp. 1.6s | 0.5* | 8.59 | 8.29 | 10.5 | 4.92 |
| VoxC. | WeSp. 1.6s | 0.55 | 8.62 | 8.32 | 12.7 | 5.87 |
| VoxC. | WeSp. 1.6s | 0.65 | 8.72 | 8.19 | 20.9 | 9.55 |
| VoxC. | WeSp. 1.6s | 0.75 | 9.24 | 8.54 | 43.8 | 19.3 |
| VoxC. | WeSp. 1.6s | 0.85 | 9.45 | 8.76 | 91.9 | 40.8 |
| VoxC. | WeSp. 1.6s | 0.95 | 9.47 | 8.78 | 100.0 | 44.5 |
| VoxC. | WeSp. 1.6s | B4 | 9.47 | 8.78 | 100.0 | 43.5 |
| VoxC. | WeSp. 1.6s | B3 | - | 4.69 | 0.0 | 0.048 |
| -- |
| VoxC. | WeSp. 3.2s | 0.3 | 10.87 | 10.78 | 5.6 | 1.48 |
| VoxC. | WeSp. 3.2s | 0.35 | 9.88 | 9.64 | 6.4 | 1.76 |
| VoxC. | WeSp. 3.2s | 0.4 | 9.72 | 9.39 | 7.2 | 2.01 |
| VoxC. | WeSp. 3.2s | 0.45 | 8.96 | 8.67 | 8.3 | 2.40 |
| VoxC. | WeSp. 3.2s | 0.5 | 9.04 | 8.64 | 9.4 | 2.70 |
| VoxC. | WeSp. 3.2s | 0.55 | 8.99 | 8.63 | 10.8 | 3.00 |
| VoxC. | WeSp. 3.2s | 0.6 | 8.91 | 8.61 | 12.9 | 3.55 |
| VoxC. | WeSp. 3.2s | 0.65* | 8.75 | 8.53 | 15.7 | 4.29 |
| VoxC. | WeSp. 3.2s | 0.75 | 8.88 | 8.69 | 27.6 | 7.25 |
| VoxC. | WeSp. 3.2s | 0.85 | 9.14 | 8.84 | 66.8 | 18.8 |
| VoxC. | WeSp. 3.2s | 0.95 | 9.42 | 9.00 | 100.0 | 27.9 |
| VoxC. | WeSp. 3.2s | 0.99 | 9.42 | 9.00 | 100.0 | 28.0 |
| VoxC. | WeSp. 3.2s | B4 | 9.42 | 9.00 | 100.0 | 27.3 |
| VoxC. | WeSp. 3.2s | B3 | - | 6.02 | 0.0 | 0.048 |
| -- |
| AMI | Res. | 0.65 | 28.85 | 32.83 | 1.3 | 1.48 |
| AMI | Res. | 0.7* | 26.67 | 30.63 | 4.6 | 3.84 |
| AMI | Res. | 0.75 | 27.44 | 30.71 | 14.8 | 10.5 |
| AMI | Res. | 0.8 | 28.71 | 32.15 | 37.9 | 25.6 |
| AMI | Res. | 0.85 | 28.22 | 31.92 | 74.4 | 50.0 |
| AMI | Res. | 0.95 | 28.28 | 31.93 | 100.0 | 67.2 |
| AMI | Res. | 0.99 | 28.27 | 31.92 | 100.0 | 68.5 |
| AMI | Res. | B4 | 28.27 | 31.92 | 100.0 | 76.0 |
| AMI | Res. | B3 | - | 29.11 | 0.0 | 0.044 |
| -- |
| AMI | Res. 1.6s | 0.6 | 29.38 | 33.04 | 0.4 | 0.642 |
| AMI | Res. 1.6s | 0.65 | 26.44 | 29.42 | 1.0 | 1.08 |
| AMI | Res. 1.6s | 0.7 | 24.48 | 28.92 | 2.0 | 1.67 |
| AMI | Res. 1.6s | 0.75* | 21.52 | 24.76 | 5.7 | 4.41 |
| AMI | Res. 1.6s | 0.8 | 22.18 | 25.61 | 15.1 | 11.1 |
| AMI | Res. 1.6s | 0.85 | 22.71 | 26.45 | 39.5 | 28.8 |
| AMI | Res. 1.6s | 0.9 | 23.17 | 26.95 | 85.1 | 61.4 |
| AMI | Res. 1.6s | 0.95 | 23.31 | 27.15 | 99.9 | 71.1 |
| AMI | Res. 1.6s | 0.99 | 23.31 | 27.15 | 100.0 | 70.8 |
| AMI | Res. 1.6s | B4 | 23.31 | 27.15 | 100.0 | 71.2 |
| AMI | Res. 1.6s | B3 | - | 27.30 | 0.0 | 0.052 |
| -- |
| AMI | Res. 3.2s | 0.65 | 32.60 | 35.34 | 0.7 | 0.559 |
| AMI | Res. 3.2s | 0.7 | 30.85 | 33.31 | 1.5 | 1.05 |
| AMI | Res. 3.2s | 0.75* | 23.15 | 26.79 | 3.2 | 2.13 |
| AMI | Res. 3.2s | 0.8 | 25.11 | 28.50 | 7.2 | 4.82 |
| AMI | Res. 3.2s | 0.85 | 23.38 | 26.56 | 19.5 | 12.6 |
| AMI | Res. 3.2s | 0.9 | 23.60 | 26.95 | 55.4 | 36.1 |
| AMI | Res. 3.2s | 0.95 | 23.69 | 27.03 | 99.1 | 63.8 |
| AMI | Res. 3.2s | 0.99 | 23.69 | 27.03 | 100.0 | 64.9 |
| AMI | Res. 3.2s | B4 | 23.69 | 27.03 | 100.0 | 63.9 |
| AMI | Res. 3.2s | B3 | - | 26.78 | 0.0 | 0.050 |
| -- |
| AMI | ECAPA | 0.15 | 18.38 | 19.95 | 1.4 | 1.58 |
| AMI | ECAPA | 0.2 | 18.35 | 20.01 | 2.3 | 2.21 |
| AMI | ECAPA | 0.25 | 18.04 | 19.54 | 4.2 | 3.52 |
| AMI | ECAPA | 0.3* | 17.88 | 19.77 | 6.9 | 5.34 |
| AMI | ECAPA | 0.35 | 18.33 | 19.96 | 10.9 | 8.01 |
| AMI | ECAPA | 0.45 | 18.20 | 19.39 | 22.2 | 14.9 |
| AMI | ECAPA | 0.55 | 18.80 | 20.10 | 41.1 | 28.7 |
| AMI | ECAPA | 0.65 | 18.44 | 19.70 | 71.3 | 48.5 |
| AMI | ECAPA | 0.75 | 18.78 | 20.11 | 96.8 | 63.0 |
| AMI | ECAPA | B4 | 18.88 | 20.23 | 100.0 | 75.3 |
| AMI | ECAPA | B3 | - | 18.05 | 0.0 | 0.044 |
| -- |
| AMI | ECAPA 1.6s | 0.2 | 19.40 | 20.10 | 2.3 | 1.86 |
| AMI | ECAPA 1.6s | 0.25 | 17.03 | 18.22 | 3.6 | 2.72 |
| AMI | ECAPA 1.6s | 0.3 | 16.93 | 18.11 | 5.3 | 3.83 |
| AMI | ECAPA 1.6s | 0.35* | 16.48 | 17.54 | 7.3 | 5.24 |
| AMI | ECAPA 1.6s | 0.4 | 17.02 | 18.22 | 11.0 | 7.64 |
| AMI | ECAPA 1.6s | 0.45 | 17.25 | 18.34 | 15.8 | 10.9 |
| AMI | ECAPA 1.6s | 0.5 | 17.03 | 18.04 | 22.3 | 15.2 |
| AMI | ECAPA 1.6s | 0.55 | 17.13 | 18.18 | 30.1 | 20.6 |
| AMI | ECAPA 1.6s | 0.65 | 17.66 | 18.70 | 53.5 | 36.6 |
| AMI | ECAPA 1.6s | 0.75 | 17.84 | 18.93 | 86.5 | 58.9 |
| AMI | ECAPA 1.6s | 0.85 | 17.98 | 19.09 | 99.9 | 67.5 |
| AMI | ECAPA 1.6s | 0.95 | 17.98 | 19.09 | 100.0 | 68.7 |
| AMI | ECAPA 1.6s | B4 | 17.98 | 19.09 | 100.0 | 68.1 |
| AMI | ECAPA 1.6s | B3 | - | 16.10 | 0.0 | 0.055 |
| -- |
| AMI | ECAPA 3.2s | 0.3 | 18.95 | 19.01 | 3.6 | 2.18 |
| AMI | ECAPA 3.2s | 0.35 | 18.06 | 18.52 | 5.2 | 3.07 |
| AMI | ECAPA 3.2s | 0.4* | 17.67 | 18.06 | 7.1 | 4.22 |
| AMI | ECAPA 3.2s | 0.45 | 17.74 | 18.25 | 10.2 | 6.24 |
| AMI | ECAPA 3.2s | 0.5 | 17.72 | 18.09 | 15.3 | 9.33 |
| AMI | ECAPA 3.2s | 0.55 | 17.88 | 18.29 | 22.1 | 13.6 |
| AMI | ECAPA 3.2s | 0.6 | 18.04 | 18.46 | 30.0 | 18.2 |
| AMI | ECAPA 3.2s | 0.65 | 18.12 | 18.58 | 40.0 | 24.6 |
| AMI | ECAPA 3.2s | 0.75 | 18.24 | 18.69 | 68.9 | 42.5 |
| AMI | ECAPA 3.2s | 0.85 | 18.28 | 18.73 | 98.2 | 59.8 |
| AMI | ECAPA 3.2s | 0.95 | 18.28 | 18.73 | 100.0 | 60.4 |
| AMI | ECAPA 3.2s | 0.99 | 18.28 | 18.73 | 100.0 | 54.6 |
| AMI | ECAPA 3.2s | B4 | 18.28 | 18.73 | 100.0 | 63.6 |
| AMI | ECAPA 3.2s | B3 | - | 17.67 | 0.0 | 0.057 |
| -- |
| AMI | WeSp. | 0.1 | 16.91 | 18.70 | 0.5 | 1.13 |
| AMI | WeSp. | 0.15 | 17.00 | 18.69 | 0.8 | 1.33 |
| AMI | WeSp. | 0.2 | 18.38 | 19.96 | 1.3 | 1.72 |
| AMI | WeSp. | 0.25 | 17.31 | 18.98 | 1.9 | 2.21 |
| AMI | WeSp. | 0.3 | 17.05 | 18.16 | 3.4 | 3.39 |
| AMI | WeSp. | 0.35 | 17.69 | 18.46 | 5.5 | 5.02 |
| AMI | WeSp. | 0.4 | 17.13 | 18.10 | 8.8 | 7.65 |
| AMI | WeSp. | 0.45* | 16.81 | 17.65 | 13.3 | 11.2 |
| AMI | WeSp. | 0.55 | 16.97 | 17.81 | 28.0 | 22.5 |
| AMI | WeSp. | 0.65 | 16.93 | 17.75 | 52.0 | 41.1 |
| AMI | WeSp. | 0.75 | 17.46 | 18.21 | 85.6 | 67.3 |
| AMI | WeSp. | 0.85 | 17.67 | 18.57 | 99.8 | 78.3 |
| AMI | WeSp. | B4 | 17.69 | 18.60 | 100.0 | 77.2 |
| AMI | WeSp. | B3 | - | 16.92 | 0.0 | 0.050 |
| -- |
| AMI | WeSp. 1.6s | 0.3 | 17.20 | 18.29 | 3.0 | 2.37 |
| AMI | WeSp. 1.6s | 0.35* | 16.15 | 17.06 | 4.1 | 3.08 |
| AMI | WeSp. 1.6s | 0.4 | 16.39 | 17.36 | 6.1 | 4.60 |
| AMI | WeSp. 1.6s | 0.45 | 16.76 | 18.03 | 9.5 | 6.88 |
| AMI | WeSp. 1.6s | 0.5 | 16.60 | 17.76 | 14.3 | 10.3 |
| AMI | WeSp. 1.6s | 0.55 | 16.61 | 17.82 | 21.3 | 15.4 |
| AMI | WeSp. 1.6s | 0.6 | 16.72 | 17.73 | 29.7 | 21.2 |
| AMI | WeSp. 1.6s | 0.65 | 16.74 | 17.71 | 39.9 | 28.5 |
| AMI | WeSp. 1.6s | 0.75 | 17.08 | 18.10 | 70.2 | 49.8 |
| AMI | WeSp. 1.6s | 0.85 | 17.17 | 18.16 | 98.3 | 69.2 |
| AMI | WeSp. 1.6s | 0.95 | 17.17 | 18.16 | 100.0 | 69.9 |
| AMI | WeSp. 1.6s | 0.99 | 17.17 | 18.16 | 100.0 | 70.5 |
| AMI | WeSp. 1.6s | B4 | 17.17 | 18.16 | 100.0 | 69.2 |
| AMI | WeSp. 1.6s | B3 | - | 19.19 | 0.0 | 0.066 |
| -- |
| AMI | WeSp. 3.2s | 0.3 | 21.14 | 21.49 | 1.7 | 1.10 |
| AMI | WeSp. 3.2s | 0.35 | 23.17 | 22.50 | 2.7 | 1.75 |
| AMI | WeSp. 3.2s | 0.4 | 19.98 | 20.56 | 3.6 | 2.29 |
| AMI | WeSp. 3.2s | 0.45 | 18.35 | 18.97 | 5.5 | 3.55 |
| AMI | WeSp. 3.2s | 0.5 | 18.22 | 18.80 | 8.9 | 5.67 |
| AMI | WeSp. 3.2s | 0.55 | 18.08 | 18.58 | 14.1 | 9.06 |
| AMI | WeSp. 3.2s | 0.6* | 17.75 | 18.44 | 21.4 | 13.8 |
| AMI | WeSp. 3.2s | 0.65 | 17.75 | 18.40 | 29.4 | 18.7 |
| AMI | WeSp. 3.2s | 0.75 | 17.91 | 18.58 | 52.7 | 33.8 |
| AMI | WeSp. 3.2s | 0.85 | 17.95 | 18.66 | 90.3 | 57.5 |
| AMI | WeSp. 3.2s | 0.95 | 18.02 | 18.73 | 100.0 | 63.3 |
| AMI | WeSp. 3.2s | 0.99 | 18.02 | 18.73 | 100.0 | 57.5 |
| AMI | WeSp. 3.2s | B4 | 18.02 | 18.73 | 100.0 | 62.2 |
| AMI | WeSp. 3.2s | B3 | - | 16.07 | 0.0 | 0.051 |

Dev subset. P3 causal DER (%) as the gate similarity varies; * the dev-selected threshold (lowest pooled causal DER). File mean: mean of the per-file DERs on the same files, also for the B4 and B3 reference rows. B3 has no pooled value here: its dev run covers the whole dev split, not only the subset.

### Table 24: P4 vote threshold on the dev subset

| Set | Emb. | Vote thr. | DER pooled | DER file mean | Re-cl. % | ms/step |
|---|---|---:|---:|---:|---:|---:|
| VoxC. | Res. | 0* | 9.39 | 9.74 | 8.4 | 2.33 |
| VoxC. | Res. | 0.15 | 9.39 | 9.74 | 8.4 | 2.30 |
| VoxC. | Res. | 0.3 | 9.41 | 9.76 | 8.4 | 2.32 |
| VoxC. | Res. | 0.4 | 9.43 | 9.75 | 8.7 | 2.39 |
| VoxC. | Res. | 0.5 | 9.49 | 9.80 | 9.3 | 2.55 |
| VoxC. | Res. | 0.6 | 9.68 | 9.97 | 10.6 | 2.91 |
| VoxC. | Res. | 0.8 | 10.39 | 10.63 | 14.6 | 3.99 |
| VoxC. | Res. | 0.9 | 10.89 | 10.98 | 17.2 | 4.75 |
| VoxC. | Res. | B4 | 12.89 | 13.27 | 100.0 | 68.6 |
| VoxC. | Res. | B3 | - | 12.85 | 0.0 | 0.048 |
| -- |
| VoxC. | Res. 1.6s | 0 | 7.66 | 8.17 | 13.5 | 0.746 |
| VoxC. | Res. 1.6s | 0.15 | 7.66 | 8.17 | 13.5 | 0.749 |
| VoxC. | Res. 1.6s | 0.3 | 7.66 | 8.17 | 13.5 | 0.721 |
| VoxC. | Res. 1.6s | 0.4 | 7.69 | 8.18 | 13.8 | 0.724 |
| VoxC. | Res. 1.6s | 0.5* | 7.45 | 7.97 | 14.6 | 0.768 |
| VoxC. | Res. 1.6s | 0.6 | 7.45 | 8.00 | 16.6 | 0.882 |
| VoxC. | Res. 1.6s | 0.8 | 7.54 | 8.08 | 20.7 | 1.09 |
| VoxC. | Res. 1.6s | 0.9 | 7.71 | 8.26 | 23.7 | 1.28 |
| VoxC. | Res. 1.6s | B4 | 12.48 | 12.66 | 100.0 | 46.7 |
| VoxC. | Res. 1.6s | B3 | - | 9.25 | 0.0 | 0.047 |
| -- |
| VoxC. | Res. 3.2s | 0 | 8.56 | 9.83 | 19.3 | 0.515 |
| VoxC. | Res. 3.2s | 0.15 | 8.56 | 9.83 | 19.3 | 0.489 |
| VoxC. | Res. 3.2s | 0.3* | 8.53 | 9.82 | 19.4 | 0.487 |
| VoxC. | Res. 3.2s | 0.4 | 8.63 | 9.87 | 19.9 | 0.511 |
| VoxC. | Res. 3.2s | 0.5 | 8.64 | 9.81 | 21.1 | 0.538 |
| VoxC. | Res. 3.2s | 0.6 | 8.58 | 9.87 | 23.7 | 0.607 |
| VoxC. | Res. 3.2s | 0.8 | 8.82 | 9.98 | 29.8 | 0.757 |
| VoxC. | Res. 3.2s | 0.9 | 8.89 | 9.95 | 33.6 | 0.866 |
| VoxC. | Res. 3.2s | B4 | 13.18 | 13.08 | 100.0 | 28.7 |
| VoxC. | Res. 3.2s | B3 | - | 9.82 | 0.0 | 0.045 |
| -- |
| VoxC. | ECAPA | 0 | 4.00 | 3.80 | 3.9 | 0.782 |
| VoxC. | ECAPA | 0.15 | 4.00 | 3.80 | 3.9 | 0.779 |
| VoxC. | ECAPA | 0.3 | 4.00 | 3.80 | 3.9 | 0.778 |
| VoxC. | ECAPA | 0.4 | 4.00 | 3.80 | 4.0 | 0.792 |
| VoxC. | ECAPA | 0.5* | 3.95 | 3.78 | 4.2 | 0.854 |
| VoxC. | ECAPA | 0.6 | 4.05 | 3.83 | 5.0 | 1.03 |
| VoxC. | ECAPA | 0.8 | 4.29 | 4.06 | 7.2 | 1.47 |
| VoxC. | ECAPA | 0.9 | 4.54 | 4.26 | 9.3 | 1.90 |
| VoxC. | ECAPA | B4 | 9.60 | 9.01 | 100.0 | 66.1 |
| VoxC. | ECAPA | B3 | - | 4.67 | 0.0 | 0.046 |
| -- |
| VoxC. | ECAPA 1.6s | 0 | 4.40 | 4.81 | 10.3 | 0.494 |
| VoxC. | ECAPA 1.6s | 0.15 | 4.40 | 4.81 | 10.3 | 0.503 |
| VoxC. | ECAPA 1.6s | 0.3 | 4.40 | 4.81 | 10.3 | 0.499 |
| VoxC. | ECAPA 1.6s | 0.4 | 4.39 | 4.80 | 10.7 | 0.515 |
| VoxC. | ECAPA 1.6s | 0.5 | 4.38 | 4.79 | 11.3 | 0.541 |
| VoxC. | ECAPA 1.6s | 0.6 | 4.33 | 4.73 | 12.7 | 0.605 |
| VoxC. | ECAPA 1.6s | 0.8* | 4.31 | 4.74 | 16.7 | 0.732 |
| VoxC. | ECAPA 1.6s | 0.9 | 4.33 | 4.77 | 20.0 | 0.866 |
| VoxC. | ECAPA 1.6s | B4 | 10.02 | 9.28 | 100.0 | 44.4 |
| VoxC. | ECAPA 1.6s | B3 | - | 4.38 | 0.0 | 0.045 |
| -- |
| VoxC. | ECAPA 3.2s | 0 | 4.97 | 5.81 | 14.5 | 0.374 |
| VoxC. | ECAPA 3.2s | 0.15 | 4.97 | 5.81 | 14.5 | 0.376 |
| VoxC. | ECAPA 3.2s | 0.3 | 4.97 | 5.81 | 14.6 | 0.374 |
| VoxC. | ECAPA 3.2s | 0.4 | 4.98 | 5.82 | 14.8 | 0.374 |
| VoxC. | ECAPA 3.2s | 0.5 | 4.93 | 5.79 | 15.7 | 0.393 |
| VoxC. | ECAPA 3.2s | 0.6* | 4.90 | 5.81 | 17.7 | 0.442 |
| VoxC. | ECAPA 3.2s | 0.8 | 4.98 | 5.85 | 23.0 | 0.567 |
| VoxC. | ECAPA 3.2s | 0.9 | 5.03 | 5.87 | 28.1 | 0.680 |
| VoxC. | ECAPA 3.2s | B4 | 9.53 | 9.17 | 100.0 | 27.6 |
| VoxC. | ECAPA 3.2s | B3 | - | 6.14 | 0.0 | 0.045 |
| -- |
| VoxC. | WeSp. | 0* | 4.44 | 4.55 | 4.6 | 1.22 |
| VoxC. | WeSp. | 0.15 | 4.44 | 4.55 | 4.6 | 1.20 |
| VoxC. | WeSp. | 0.3 | 4.44 | 4.55 | 4.7 | 1.20 |
| VoxC. | WeSp. | 0.4 | 4.44 | 4.55 | 4.7 | 1.25 |
| VoxC. | WeSp. | 0.5 | 4.44 | 4.55 | 5.0 | 1.31 |
| VoxC. | WeSp. | 0.6 | 4.45 | 4.56 | 5.7 | 1.49 |
| VoxC. | WeSp. | 0.8 | 4.77 | 4.90 | 8.0 | 2.03 |
| VoxC. | WeSp. | 0.9 | 4.96 | 5.11 | 10.2 | 2.58 |
| VoxC. | WeSp. | B4 | 10.40 | 10.48 | 100.0 | 65.4 |
| VoxC. | WeSp. | B3 | - | 4.12 | 0.0 | 0.048 |
| -- |
| VoxC. | WeSp. 1.6s | 0 | 3.60 | 4.14 | 8.8 | 0.394 |
| VoxC. | WeSp. 1.6s | 0.15 | 3.60 | 4.14 | 8.8 | 0.390 |
| VoxC. | WeSp. 1.6s | 0.3 | 3.60 | 4.14 | 8.8 | 0.390 |
| VoxC. | WeSp. 1.6s | 0.4 | 3.60 | 4.14 | 9.0 | 0.395 |
| VoxC. | WeSp. 1.6s | 0.5 | 3.63 | 4.17 | 9.4 | 0.414 |
| VoxC. | WeSp. 1.6s | 0.6 | 3.52 | 3.98 | 10.7 | 0.466 |
| VoxC. | WeSp. 1.6s | 0.8* | 3.45 | 3.90 | 14.5 | 0.596 |
| VoxC. | WeSp. 1.6s | 0.9 | 3.48 | 3.93 | 17.4 | 0.727 |
| VoxC. | WeSp. 1.6s | B4 | 9.47 | 8.78 | 100.0 | 43.5 |
| VoxC. | WeSp. 1.6s | B3 | - | 4.69 | 0.0 | 0.048 |
| -- |
| VoxC. | WeSp. 3.2s | 0 | 4.93 | 5.76 | 15.4 | 0.349 |
| VoxC. | WeSp. 3.2s | 0.15 | 4.93 | 5.76 | 15.4 | 0.361 |
| VoxC. | WeSp. 3.2s | 0.3 | 4.93 | 5.76 | 15.5 | 0.365 |
| VoxC. | WeSp. 3.2s | 0.4 | 4.93 | 5.76 | 15.7 | 0.368 |
| VoxC. | WeSp. 3.2s | 0.5 | 4.86 | 5.69 | 16.7 | 0.392 |
| VoxC. | WeSp. 3.2s | 0.6* | 4.83 | 5.68 | 18.7 | 0.435 |
| VoxC. | WeSp. 3.2s | 0.8 | 4.92 | 5.78 | 24.3 | 0.555 |
| VoxC. | WeSp. 3.2s | 0.9 | 4.93 | 5.79 | 28.6 | 0.636 |
| VoxC. | WeSp. 3.2s | B4 | 9.42 | 9.00 | 100.0 | 27.3 |
| VoxC. | WeSp. 3.2s | B3 | - | 6.02 | 0.0 | 0.048 |
| -- |
| AMI | Res. | 0 | 23.99 | 27.58 | 5.7 | 2.69 |
| AMI | Res. | 0.15 | 23.99 | 27.58 | 5.7 | 2.69 |
| AMI | Res. | 0.3 | 23.99 | 27.57 | 5.7 | 2.72 |
| AMI | Res. | 0.4* | 23.88 | 27.50 | 6.1 | 2.92 |
| AMI | Res. | 0.5 | 24.30 | 28.26 | 7.3 | 3.49 |
| AMI | Res. | 0.6 | 24.27 | 27.99 | 10.1 | 4.81 |
| AMI | Res. | 0.8 | 24.92 | 28.47 | 17.2 | 8.14 |
| AMI | Res. | 0.9 | 25.07 | 28.43 | 22.2 | 10.6 |
| AMI | Res. | B4 | 28.27 | 31.92 | 100.0 | 76.0 |
| AMI | Res. | B3 | - | 29.11 | 0.0 | 0.044 |
| -- |
| AMI | Res. 1.6s | 0 | 22.85 | 26.94 | 12.6 | 4.08 |
| AMI | Res. 1.6s | 0.15 | 22.85 | 26.94 | 12.6 | 4.08 |
| AMI | Res. 1.6s | 0.3 | 22.85 | 26.94 | 12.6 | 4.26 |
| AMI | Res. 1.6s | 0.4 | 22.85 | 26.92 | 13.5 | 4.50 |
| AMI | Res. 1.6s | 0.5 | 23.05 | 27.18 | 15.9 | 5.47 |
| AMI | Res. 1.6s | 0.6* | 22.82 | 26.71 | 19.5 | 6.67 |
| AMI | Res. 1.6s | 0.8 | 23.63 | 27.40 | 28.4 | 9.96 |
| AMI | Res. 1.6s | 0.9 | 24.33 | 28.07 | 34.4 | 12.3 |
| AMI | Res. 1.6s | B4 | 23.31 | 27.15 | 100.0 | 71.2 |
| AMI | Res. 1.6s | B3 | - | 27.30 | 0.0 | 0.052 |
| -- |
| AMI | Res. 3.2s | 0 | 22.92 | 26.70 | 11.5 | 1.85 |
| AMI | Res. 3.2s | 0.15 | 22.92 | 26.70 | 11.5 | 1.83 |
| AMI | Res. 3.2s | 0.3 | 22.95 | 26.72 | 11.6 | 1.87 |
| AMI | Res. 3.2s | 0.4 | 22.96 | 26.72 | 11.9 | 1.94 |
| AMI | Res. 3.2s | 0.5 | 23.18 | 26.92 | 14.1 | 2.39 |
| AMI | Res. 3.2s | 0.6* | 22.84 | 26.47 | 18.2 | 3.18 |
| AMI | Res. 3.2s | 0.8 | 23.44 | 27.01 | 27.6 | 5.04 |
| AMI | Res. 3.2s | 0.9 | 23.71 | 27.24 | 34.1 | 6.38 |
| AMI | Res. 3.2s | B4 | 23.69 | 27.03 | 100.0 | 63.9 |
| AMI | Res. 3.2s | B3 | - | 26.78 | 0.0 | 0.050 |
| -- |
| AMI | ECAPA | 0* | 17.09 | 17.76 | 6.3 | 2.42 |
| AMI | ECAPA | 0.15 | 17.09 | 17.76 | 6.3 | 2.42 |
| AMI | ECAPA | 0.3 | 17.09 | 17.76 | 6.4 | 2.46 |
| AMI | ECAPA | 0.4 | 17.09 | 17.76 | 6.8 | 2.59 |
| AMI | ECAPA | 0.5 | 17.16 | 17.82 | 7.5 | 2.84 |
| AMI | ECAPA | 0.6 | 18.20 | 18.51 | 8.9 | 3.34 |
| AMI | ECAPA | 0.8 | 18.86 | 19.33 | 13.3 | 4.91 |
| AMI | ECAPA | 0.9 | 19.34 | 19.85 | 17.5 | 6.45 |
| AMI | ECAPA | B4 | 18.88 | 20.23 | 100.0 | 75.3 |
| AMI | ECAPA | B3 | - | 18.05 | 0.0 | 0.044 |
| -- |
| AMI | ECAPA 1.6s | 0* | 17.43 | 18.66 | 13.4 | 3.73 |
| AMI | ECAPA 1.6s | 0.15 | 17.43 | 18.66 | 13.4 | 3.67 |
| AMI | ECAPA 1.6s | 0.3 | 17.43 | 18.66 | 13.6 | 3.66 |
| AMI | ECAPA 1.6s | 0.4 | 17.43 | 18.68 | 14.0 | 3.83 |
| AMI | ECAPA 1.6s | 0.5 | 17.49 | 18.75 | 14.7 | 4.03 |
| AMI | ECAPA 1.6s | 0.6 | 17.59 | 18.87 | 15.8 | 4.44 |
| AMI | ECAPA 1.6s | 0.8 | 17.96 | 19.30 | 18.8 | 5.05 |
| AMI | ECAPA 1.6s | 0.9 | 18.34 | 19.76 | 23.1 | 6.24 |
| AMI | ECAPA 1.6s | B4 | 17.98 | 19.09 | 100.0 | 68.1 |
| AMI | ECAPA 1.6s | B3 | - | 16.10 | 0.0 | 0.055 |
| -- |
| AMI | ECAPA 3.2s | 0* | 16.03 | 16.24 | 8.3 | 1.11 |
| AMI | ECAPA 3.2s | 0.15 | 16.03 | 16.24 | 8.3 | 1.09 |
| AMI | ECAPA 3.2s | 0.3 | 16.03 | 16.24 | 8.4 | 1.09 |
| AMI | ECAPA 3.2s | 0.4 | 16.09 | 16.32 | 8.7 | 1.09 |
| AMI | ECAPA 3.2s | 0.5 | 16.16 | 16.41 | 9.2 | 1.16 |
| AMI | ECAPA 3.2s | 0.6 | 16.16 | 16.43 | 10.6 | 1.37 |
| AMI | ECAPA 3.2s | 0.8 | 16.57 | 17.02 | 16.0 | 2.17 |
| AMI | ECAPA 3.2s | 0.9 | 16.71 | 17.22 | 20.1 | 2.60 |
| AMI | ECAPA 3.2s | B4 | 18.28 | 18.73 | 100.0 | 63.6 |
| AMI | ECAPA 3.2s | B3 | - | 17.67 | 0.0 | 0.057 |
| -- |
| AMI | WeSp. | 0 | 20.00 | 21.27 | 9.6 | 4.69 |
| AMI | WeSp. | 0.15 | 20.00 | 21.27 | 9.6 | 4.41 |
| AMI | WeSp. | 0.3 | 20.00 | 21.27 | 9.8 | 4.44 |
| AMI | WeSp. | 0.4* | 19.96 | 21.23 | 10.3 | 4.71 |
| AMI | WeSp. | 0.5 | 20.05 | 21.36 | 11.2 | 5.16 |
| AMI | WeSp. | 0.6 | 20.20 | 21.55 | 12.6 | 5.66 |
| AMI | WeSp. | 0.8 | 21.31 | 22.81 | 17.2 | 7.65 |
| AMI | WeSp. | 0.9 | 21.97 | 23.54 | 22.2 | 9.96 |
| AMI | WeSp. | B4 | 17.69 | 18.60 | 100.0 | 77.2 |
| AMI | WeSp. | B3 | - | 16.92 | 0.0 | 0.050 |
| -- |
| AMI | WeSp. 1.6s | 0* | 14.65 | 15.34 | 6.8 | 2.06 |
| AMI | WeSp. 1.6s | 0.15 | 14.65 | 15.34 | 6.8 | 1.96 |
| AMI | WeSp. 1.6s | 0.3 | 14.66 | 15.34 | 6.9 | 1.96 |
| AMI | WeSp. 1.6s | 0.4 | 14.66 | 15.34 | 7.1 | 1.99 |
| AMI | WeSp. 1.6s | 0.5 | 14.70 | 15.40 | 7.6 | 2.10 |
| AMI | WeSp. 1.6s | 0.6 | 14.69 | 15.34 | 8.9 | 2.47 |
| AMI | WeSp. 1.6s | 0.8 | 15.00 | 15.78 | 12.9 | 3.57 |
| AMI | WeSp. 1.6s | 0.9 | 15.34 | 16.13 | 16.9 | 4.80 |
| AMI | WeSp. 1.6s | B4 | 17.17 | 18.16 | 100.0 | 69.2 |
| AMI | WeSp. 1.6s | B3 | - | 19.19 | 0.0 | 0.066 |
| -- |
| AMI | WeSp. 3.2s | 0* | 18.06 | 18.78 | 12.1 | 1.98 |
| AMI | WeSp. 3.2s | 0.15 | 18.06 | 18.78 | 12.1 | 1.93 |
| AMI | WeSp. 3.2s | 0.3 | 18.06 | 18.78 | 12.2 | 1.91 |
| AMI | WeSp. 3.2s | 0.4 | 18.18 | 18.89 | 12.8 | 1.97 |
| AMI | WeSp. 3.2s | 0.5 | 18.22 | 18.97 | 13.3 | 2.08 |
| AMI | WeSp. 3.2s | 0.6 | 18.35 | 19.12 | 15.1 | 2.36 |
| AMI | WeSp. 3.2s | 0.8 | 18.88 | 19.81 | 20.5 | 3.20 |
| AMI | WeSp. 3.2s | 0.9 | 19.13 | 20.12 | 24.6 | 3.64 |
| AMI | WeSp. 3.2s | B4 | 18.02 | 18.73 | 100.0 | 62.2 |
| AMI | WeSp. 3.2s | B3 | - | 16.07 | 0.0 | 0.051 |

Dev subset. P4 causal DER (%) as the vote threshold varies; * the dev-selected threshold (lowest pooled causal DER). File mean: mean of the per-file DERs on the same files, also for the B4 and B3 reference rows. B3 has no pooled value here: its dev run covers the whole dev split, not only the subset.

### Table 25: Causal DER and CPU against the embedding hop (E2)

| Set | Emb. | Method | 0.4 s | 1.6 s | 3.2 s | ms/step 0.4 s | ms/step 1.6 s | ms/step 3.2 s |
|---|---|---|---:|---:|---:|---:|---:|---:|
| VoxC. | Res. | B1 AHC | 12.65 | 10.58 | 10.71 | - | - | - |
| VoxC. | Res. | B3 online | 20.34 | 13.95 | 12.93 | 0.051 | 0.055 | 0.053 |
| VoxC. | Res. | B4 multi-st. | 20.90 | 20.21 | 20.53 | 73.6 | 61.2 | 43.8 |
| VoxC. | Res. | P1 (ours)* | 18.95 | 18.59 | 19.35 | 16.8 | 13.9 | 10.7 |
| VoxC. | Res. | P2* | 19.78 | - | - | 16.9 | - | - |
| VoxC. | Res. | P3* | 19.76 | 19.42 | 19.80 | 8.97 | 21.0 | 9.91 |
| VoxC. | Res. | P4 gated AHC* | 14.93 | 10.79 | 11.17 | 3.54 | 2.44 | 0.918 |
| VoxC. | Res. | B5 str. AHC | - | 11.87 | 11.53 | - | 18.0 | 6.17 |
| VoxC. | Res. | P5 fixed | 20.71 | 21.01 | 22.66 | 12.4 | 10.4 | 11.5 |
| -- |
| VoxC. | ECAPA | B1 AHC | 5.97 | 6.29 | 6.66 | - | - | - |
| VoxC. | ECAPA | B3 online | 9.85 | 5.98 | 6.62 | 0.050 | 0.052 | 0.053 |
| VoxC. | ECAPA | B4 multi-st. | 16.89 | 15.60 | 16.07 | 73.9 | 56.4 | 42.8 |
| VoxC. | ECAPA | P1 (ours)* | 14.97 | 14.09 | 15.33 | 9.59 | 12.3 | 7.18 |
| VoxC. | ECAPA | P2* | 15.02 | - | - | 9.56 | - | - |
| VoxC. | ECAPA | P3* | 16.19 | 14.76 | 15.27 | 20.9 | 14.0 | 9.43 |
| VoxC. | ECAPA | P4 gated AHC* | 8.25 | 6.02 | 6.72 | 1.49 | 2.15 | 0.753 |
| VoxC. | ECAPA | B5 str. AHC | - | 6.41 | 6.80 | - | 14.5 | 5.26 |
| VoxC. | ECAPA | P5 fixed | 16.83 | 16.57 | 18.29 | 7.42 | 11.8 | 7.43 |
| -- |
| VoxC. | WeSp. | B1 AHC | 6.47 | 5.53 | 6.04 | - | - | - |
| VoxC. | WeSp. | B3 online | 6.87 | 5.16 | 5.84 | 0.051 | 0.050 | 0.050 |
| VoxC. | WeSp. | B4 multi-st. | 16.33 | 15.08 | 16.47 | 72.1 | 58.6 | 43.7 |
| VoxC. | WeSp. | P1 (ours)* | 14.02 | 13.91 | 14.74 | 11.7 | 9.63 | 8.99 |
| VoxC. | WeSp. | P3* | 14.56 | 14.03 | 15.48 | 16.5 | 10.4 | 11.7 |
| VoxC. | WeSp. | P4 gated AHC* | 8.80 | 5.42 | 6.16 | 2.31 | 2.07 | 0.944 |
| VoxC. | WeSp. | B5 str. AHC | - | 5.60 | 6.11 | - | 17.1 | 5.83 |
| VoxC. | WeSp. | P5 fixed | 16.23 | 16.63 | 18.82 | 9.62 | 8.76 | 9.05 |
| -- |
| AMI | Res. | B1 AHC | 27.53 | 26.36 | 24.01 | - | - | - |
| AMI | Res. | B3 online | 31.81 | 31.91 | 30.27 | 0.040 | 0.053 | 0.053 |
| AMI | Res. | B4 multi-st. | 37.80 | 31.05 | 29.61 | 73.0 | 70.8 | 64.1 |
| AMI | Res. | P1 (ours)* | 35.50 | 29.51 | 29.33 | 8.92 | 14.3 | 14.2 |
| AMI | Res. | P2* | 35.99 | - | - | 16.7 | - | - |
| AMI | Res. | P3* | 35.53 | 31.83 | 30.57 | 3.04 | 3.45 | 1.82 |
| AMI | Res. | P4 gated AHC* | 38.25 | 27.93 | 24.22 | 2.96 | 5.60 | 2.91 |
| AMI | Res. | B5 str. AHC | - | 28.49 | 24.89 | - | 33.5 | 19.5 |
| AMI | Res. | P5 fixed | 38.22 | 31.40 | 30.46 | 10.7 | 18.7 | 16.8 |
| -- |
| AMI | ECAPA | B1 AHC | 15.18 | 17.37 | 15.18 | - | - | - |
| AMI | ECAPA | B3 online | 15.26 | 17.61 | 16.43 | 0.040 | 0.058 | 0.056 |
| AMI | ECAPA | B4 multi-st. | 20.10 | 16.88 | 18.49 | 76.5 | 67.8 | 61.4 |
| AMI | ECAPA | P1 (ours)* | 17.13 | 16.19 | 17.58 | 8.78 | 12.5 | 6.82 |
| AMI | ECAPA | P2* | 17.71 | - | - | 11.0 | - | - |
| AMI | ECAPA | P3* | 18.42 | 16.56 | 17.87 | 4.75 | 4.66 | 4.79 |
| AMI | ECAPA | P4 gated AHC* | 20.37 | 15.90 | 14.34 | 2.13 | 2.96 | 1.07 |
| AMI | ECAPA | B5 str. AHC | - | 17.30 | 15.10 | - | 27.0 | 15.6 |
| AMI | ECAPA | P5 fixed | 19.70 | 16.75 | 19.15 | 10.8 | 17.6 | 9.14 |
| -- |
| AMI | WeSp. | B1 AHC | 17.69 | 14.36 | 16.30 | - | - | - |
| AMI | WeSp. | B3 online | 17.40 | 18.17 | 15.67 | 0.045 | 0.063 | 0.051 |
| AMI | WeSp. | B4 multi-st. | 18.24 | 17.15 | 18.04 | 78.6 | 70.8 | 64.3 |
| AMI | WeSp. | P1 (ours)* | 15.78 | 15.76 | 17.28 | 12.3 | 6.64 | 9.13 |
| AMI | WeSp. | P3* | 17.32 | 16.36 | 17.65 | 10.2 | 3.02 | 11.1 |
| AMI | WeSp. | P4 gated AHC* | 23.10 | 13.68 | 15.38 | 3.90 | 1.48 | 1.83 |
| AMI | WeSp. | B5 str. AHC | - | 14.24 | 16.18 | - | 32.4 | 18.4 |
| AMI | WeSp. | P5 fixed | 17.93 | 16.91 | 18.25 | 16.4 | 9.35 | 13.1 |

Test sets. E2 (docs/framing.md, section 8): the embedding hop is 0.4 s x the hop factor (the mean of 1, 4 or 8 consecutive embeddings). DER: causal (online) DER in %, collar 0.25 s (B1: offline). All settings are selected on dev for each hop. * dev-selected vote threshold. -: the method did not run at this hop (B5 runs at the larger hops only; B2 and P2 run at hop 0.4 s only).

### Table 26: Label stability (E5)

| Set | Emb. | Method | Changes/min | Spurious/min | Spurious % | Files |
|---|---|---|---:|---:|---:|---:|
| VoxC. | Res. | B3 online | 12.53 | 9.78 | 82.3 | 232 |
| VoxC. | Res. | P3* | 7.80 | 5.70 | 73.8 | 232 |
| VoxC. | Res. | P4 gated AHC* | 10.92 | 8.00 | 75.4 | 232 |
| VoxC. | Res. | P5 fixed | 7.74 | 5.82 | 73.6 | 232 |
| -- |
| VoxC. | Res. 1.6s | B3 online | 6.11 | 3.17 | 56.0 | 232 |
| VoxC. | Res. 1.6s | B4 multi-st. | 5.28 | 2.77 | 53.0 | 232 |
| VoxC. | Res. 1.6s | P1 (ours)* | 4.82 | 2.31 | 48.0 | 232 |
| VoxC. | Res. 1.6s | P3* | 5.04 | 2.51 | 50.3 | 232 |
| VoxC. | Res. 1.6s | P4 gated AHC* | 6.10 | 3.13 | 52.7 | 232 |
| VoxC. | Res. 1.6s | B5 str. AHC | 6.27 | 3.30 | 54.8 | 232 |
| VoxC. | Res. 1.6s | P5 fixed | 4.61 | 2.42 | 49.8 | 232 |
| -- |
| VoxC. | Res. 3.2s | B3 online | 4.16 | 1.63 | 41.9 | 232 |
| VoxC. | Res. 3.2s | B4 multi-st. | 3.64 | 1.43 | 41.1 | 232 |
| VoxC. | Res. 3.2s | P1 (ours)* | 3.43 | 1.23 | 36.4 | 232 |
| VoxC. | Res. 3.2s | P3* | 3.47 | 1.25 | 37.3 | 232 |
| VoxC. | Res. 3.2s | P4 gated AHC* | 3.93 | 1.48 | 39.1 | 232 |
| VoxC. | Res. 3.2s | B5 str. AHC | 4.01 | 1.56 | 40.7 | 232 |
| VoxC. | Res. 3.2s | P5 fixed | 3.42 | 1.57 | 43.1 | 232 |
| -- |
| VoxC. | ECAPA | B3 online | 8.04 | 5.02 | 67.2 | 232 |
| VoxC. | ECAPA | P3* | 7.40 | 5.02 | 68.1 | 232 |
| VoxC. | ECAPA | P4 gated AHC* | 6.88 | 3.85 | 56.8 | 232 |
| VoxC. | ECAPA | P5 fixed | 6.06 | 3.87 | 62.8 | 232 |
| -- |
| VoxC. | ECAPA 1.6s | B3 online | 5.05 | 1.75 | 35.3 | 232 |
| VoxC. | ECAPA 1.6s | B4 multi-st. | 5.11 | 2.31 | 46.2 | 232 |
| VoxC. | ECAPA 1.6s | P1 (ours)* | 4.69 | 1.88 | 40.3 | 232 |
| VoxC. | ECAPA 1.6s | P3* | 4.80 | 1.99 | 42.6 | 232 |
| VoxC. | ECAPA 1.6s | P4 gated AHC* | 5.56 | 2.16 | 39.1 | 232 |
| VoxC. | ECAPA 1.6s | B5 str. AHC | 5.65 | 2.26 | 40.7 | 232 |
| VoxC. | ECAPA 1.6s | P5 fixed | 4.39 | 1.89 | 41.8 | 232 |
| -- |
| VoxC. | ECAPA 3.2s | B3 online | 3.98 | 1.12 | 29.0 | 232 |
| VoxC. | ECAPA 3.2s | B4 multi-st. | 3.41 | 1.01 | 33.1 | 232 |
| VoxC. | ECAPA 3.2s | P1 (ours)* | 3.23 | 0.83 | 27.9 | 232 |
| VoxC. | ECAPA 3.2s | P3* | 3.29 | 0.85 | 29.6 | 232 |
| VoxC. | ECAPA 3.2s | P4 gated AHC* | 3.44 | 0.82 | 24.0 | 232 |
| VoxC. | ECAPA 3.2s | B5 str. AHC | 3.49 | 0.86 | 25.2 | 232 |
| VoxC. | ECAPA 3.2s | P5 fixed | 2.90 | 0.85 | 30.5 | 232 |
| -- |
| VoxC. | WeSp. | B3 online | 6.13 | 3.24 | 57.1 | 232 |
| VoxC. | WeSp. | B4 multi-st. | 8.40 | 5.96 | 71.8 | 232 |
| VoxC. | WeSp. | P1 (ours)* | 6.38 | 3.92 | 60.9 | 232 |
| VoxC. | WeSp. | P3* | 7.16 | 4.70 | 66.1 | 232 |
| VoxC. | WeSp. | P4 gated AHC* | 7.83 | 4.64 | 60.8 | 232 |
| VoxC. | WeSp. | P5 fixed | 6.34 | 4.07 | 63.2 | 232 |
| -- |
| VoxC. | WeSp. 1.6s | B3 online | 4.55 | 1.38 | 30.1 | 232 |
| VoxC. | WeSp. 1.6s | B4 multi-st. | 4.78 | 2.02 | 43.4 | 232 |
| VoxC. | WeSp. 1.6s | P1 (ours)* | 4.28 | 1.52 | 35.9 | 232 |
| VoxC. | WeSp. 1.6s | P3* | 4.41 | 1.62 | 38.0 | 232 |
| VoxC. | WeSp. 1.6s | P4 gated AHC* | 4.70 | 1.49 | 31.6 | 232 |
| VoxC. | WeSp. 1.6s | B5 str. AHC | 4.76 | 1.55 | 32.8 | 232 |
| VoxC. | WeSp. 1.6s | P5 fixed | 4.02 | 1.59 | 38.9 | 232 |
| -- |
| VoxC. | WeSp. 3.2s | B3 online | 3.56 | 0.79 | 23.0 | 232 |
| VoxC. | WeSp. 3.2s | B4 multi-st. | 3.46 | 1.03 | 33.1 | 232 |
| VoxC. | WeSp. 3.2s | P1 (ours)* | 3.26 | 0.83 | 27.2 | 232 |
| VoxC. | WeSp. 3.2s | P3* | 3.34 | 0.90 | 29.8 | 232 |
| VoxC. | WeSp. 3.2s | P4 gated AHC* | 3.68 | 0.95 | 26.4 | 232 |
| VoxC. | WeSp. 3.2s | B5 str. AHC | 3.73 | 0.98 | 27.3 | 232 |
| VoxC. | WeSp. 3.2s | P5 fixed | 3.02 | 0.96 | 31.9 | 232 |
| -- |
| AMI | Res. | B3 online | 21.91 | 18.43 | 84.5 | 16 |
| AMI | Res. | P3* | 15.13 | 12.44 | 82.2 | 16 |
| AMI | Res. | P4 gated AHC* | 15.09 | 11.99 | 79.7 | 16 |
| AMI | Res. | P5 fixed | 13.53 | 10.95 | 80.9 | 16 |
| -- |
| AMI | Res. 1.6s | B3 online | 14.54 | 9.93 | 68.2 | 16 |
| AMI | Res. 1.6s | B4 multi-st. | 9.67 | 6.01 | 61.8 | 16 |
| AMI | Res. 1.6s | P1 (ours)* | 9.18 | 5.57 | 60.3 | 16 |
| AMI | Res. 1.6s | P3* | 9.69 | 5.98 | 61.4 | 16 |
| AMI | Res. 1.6s | P4 gated AHC* | 11.94 | 7.35 | 61.6 | 16 |
| AMI | Res. 1.6s | B5 str. AHC | 12.85 | 8.16 | 63.6 | 16 |
| AMI | Res. 1.6s | P5 fixed | 9.11 | 5.59 | 61.0 | 16 |
| -- |
| AMI | Res. 3.2s | B3 online | 8.19 | 4.56 | 55.3 | 16 |
| AMI | Res. 3.2s | B4 multi-st. | 5.81 | 2.88 | 48.3 | 16 |
| AMI | Res. 3.2s | P1 (ours)* | 5.48 | 2.54 | 45.0 | 16 |
| AMI | Res. 3.2s | P3* | 5.33 | 2.47 | 45.9 | 16 |
| AMI | Res. 3.2s | P4 gated AHC* | 6.50 | 3.13 | 47.1 | 16 |
| AMI | Res. 3.2s | B5 str. AHC | 6.86 | 3.51 | 49.9 | 16 |
| AMI | Res. 3.2s | P5 fixed | 5.54 | 2.69 | 46.9 | 16 |
| -- |
| AMI | ECAPA | B3 online | 13.54 | 9.16 | 68.0 | 16 |
| AMI | ECAPA | P3* | 11.69 | 7.75 | 65.8 | 16 |
| AMI | ECAPA | P4 gated AHC* | 14.10 | 9.37 | 66.7 | 16 |
| AMI | ECAPA | P5 fixed | 10.93 | 7.18 | 65.4 | 16 |
| -- |
| AMI | ECAPA 1.6s | B3 online | 10.21 | 4.95 | 48.9 | 16 |
| AMI | ECAPA 1.6s | B4 multi-st. | 7.78 | 3.31 | 41.6 | 16 |
| AMI | ECAPA 1.6s | P1 (ours)* | 7.39 | 2.89 | 38.3 | 16 |
| AMI | ECAPA 1.6s | P3* | 7.53 | 2.98 | 39.0 | 16 |
| AMI | ECAPA 1.6s | P4 gated AHC* | 9.81 | 4.54 | 46.0 | 16 |
| AMI | ECAPA 1.6s | B5 str. AHC | 10.41 | 5.08 | 48.7 | 16 |
| AMI | ECAPA 1.6s | P5 fixed | 7.28 | 2.91 | 39.0 | 16 |
| -- |
| AMI | ECAPA 3.2s | B3 online | 6.39 | 2.40 | 36.6 | 16 |
| AMI | ECAPA 3.2s | B4 multi-st. | 5.16 | 1.64 | 30.2 | 16 |
| AMI | ECAPA 3.2s | P1 (ours)* | 5.03 | 1.47 | 28.2 | 16 |
| AMI | ECAPA 3.2s | P3* | 5.07 | 1.49 | 28.1 | 16 |
| AMI | ECAPA 3.2s | P4 gated AHC* | 5.55 | 1.72 | 29.9 | 16 |
| AMI | ECAPA 3.2s | B5 str. AHC | 5.73 | 1.85 | 31.6 | 16 |
| AMI | ECAPA 3.2s | P5 fixed | 4.81 | 1.35 | 27.8 | 16 |
| -- |
| AMI | WeSp. | B3 online | 15.12 | 10.42 | 69.0 | 16 |
| AMI | WeSp. | B4 multi-st. | 12.43 | 8.34 | 67.1 | 16 |
| AMI | WeSp. | P1 (ours)* | 11.16 | 7.09 | 63.5 | 16 |
| AMI | WeSp. | P3* | 11.42 | 7.33 | 64.1 | 16 |
| AMI | WeSp. | P4 gated AHC* | 16.41 | 11.35 | 69.4 | 16 |
| AMI | WeSp. | P5 fixed | 11.36 | 7.37 | 64.6 | 16 |
| -- |
| AMI | WeSp. 1.6s | B3 online | 10.76 | 5.40 | 50.4 | 16 |
| AMI | WeSp. 1.6s | B4 multi-st. | 7.91 | 3.40 | 42.0 | 16 |
| AMI | WeSp. 1.6s | P1 (ours)* | 7.46 | 2.85 | 37.7 | 16 |
| AMI | WeSp. 1.6s | P3* | 7.64 | 3.07 | 39.6 | 16 |
| AMI | WeSp. 1.6s | P4 gated AHC* | 8.44 | 3.42 | 40.3 | 16 |
| AMI | WeSp. 1.6s | B5 str. AHC | 8.68 | 3.67 | 42.0 | 16 |
| AMI | WeSp. 1.6s | P5 fixed | 7.40 | 2.92 | 38.7 | 16 |
| -- |
| AMI | WeSp. 3.2s | B3 online | 5.76 | 1.89 | 32.1 | 16 |
| AMI | WeSp. 3.2s | B4 multi-st. | 5.21 | 1.66 | 31.0 | 16 |
| AMI | WeSp. 3.2s | P1 (ours)* | 5.04 | 1.45 | 28.3 | 16 |
| AMI | WeSp. 3.2s | P3* | 5.14 | 1.57 | 29.7 | 16 |
| AMI | WeSp. 3.2s | P4 gated AHC* | 5.87 | 1.90 | 32.0 | 16 |
| AMI | WeSp. 3.2s | B5 str. AHC | 6.07 | 2.08 | 33.9 | 16 |
| AMI | WeSp. 3.2s | P5 fixed | 4.91 | 1.41 | 28.3 | 16 |

Test sets, causal output. E5 (docs/framing.md, section 8): Changes/min: the number of label changes between consecutive embeddings per minute of oracle speech (mean over files). Spurious/min: changes where the dominant reference speaker of the two embeddings is the same (the speaker with the most reference speech in the span of each embedding). Spurious %: share of the changes that are spurious (all files together). * dev-selected vote threshold.
