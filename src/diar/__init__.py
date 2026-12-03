"""diar: a small benchmark of streaming clustering for speaker diarization.

Modules:
  data        datasets, reference files, mirror-to-official ID mapping
  embed       Resemblyzer and ECAPA embeddings with a fixed window and hop
  cluster     B1 AHC, B2 spectral, B3 naive online, B4 multi-stage
  knn_gated   P1, the kNN-gated streaming clusterer (the author's method)
  score       RTTM files, label-to-segment conversion, dscore
  timing      CPU timing helpers
  pipeline    cached steps: embed a split, cluster a file, score a configuration
  experiment  the protocol: dev sweep, main runs, scoring
  report      results.json, per_file.csv, timing.csv, summary.md
"""
