"""Clustering methods for speaker diarization embeddings.

Every method gets a matrix ``X`` of shape (n, d). The rows are speaker
embeddings in time order (one per 0.4 s hop). Every method returns a
``ClusterResult`` with one integer speaker label per row.

Methods (IDs follow the paper plan):

* B1 ``ahc``        offline agglomerative clustering, cosine, average linkage.
* B2 ``spectral``   offline spectral clustering from the ``spectralcluster``
                    package (Apache-2.0, https://github.com/wq2012/SpectralCluster).
                    Since the audit after full-v1: the offline form of the B4
                    main clusterer (Turn-to-Diarize refinement, graph-cut
                    Laplacian, auto-tune). full-v1 used the refinement of
                    Wang et al. 2018 (fixed p-percentile 0.95), which gives
                    about one speaker per file (see ``run_spectral``). Inputs
                    longer than 1,500 embeddings are first averaged in blocks
                    of consecutive embeddings.
* B3 ``naive``      naive online clustering: nearest centroid, or a new
                    cluster when the best cosine similarity is below a threshold
                    (the "naive" online method of Wang et al. 2018).
* B4 ``multistage`` streaming multi-stage clustering of Wang et al. 2022,
                    ``spectralcluster.MultiStageClusterer`` (reference code by
                    the paper authors). It re-clusters on every new embedding.
                    Its main spectral clusterer uses the Turn-to-Diarize style
                    refinement (see ``make_spectral_clusterer``). The eigen-gap
                    type is selected on dev, and the labels of each step are
                    matched to the labels already emitted (``deflicker``, see
                    ``MultiStageStreaming``).
* P1 ``knn_gated``  the author's kNN-gated streaming clusterer. It is in its
                    own module, ``diar.knn_gated``, so that it is easy to replace.
* P2 ``centroid_gated``  optional, off in the main run: the P1 gate, with the
                    nearest-centroid update of B3 as the cheap path
                    (``diar.knn_gated.CentroidGatedClusterer``).
* P3 ``centroid_threshold_gated``  optional, off in the main run: P1 with a
                    nearest-centroid similarity gate instead of the kNN vote
                    (``diar.knn_gated.CentroidThresholdGatedClusterer``).
* P4 ``knn_gated`` with ``backend="ahc"``  v3 experiments (docs/framing.md,
                    section 8): the P1 gate in front of average-linkage AHC
                    on the most recent embeddings (``WindowBackend``).
* B5 ``window_ahc`` the same window AHC at every step, with no gate
                    (``diar.knn_gated.run_window_ahc``).
* P5 ``fixed_schedule``  one full B4 step on every n-th embedding and the
                    kNN vote label in between (``diar.knn_gated.run_fixed_schedule``).

References:
  Q. Wang, C. Downey, L. Wan, P. A. Mansfield, I. Lopez Moreno,
  "Speaker diarization with LSTM", ICASSP 2018 (arXiv:1710.10468).
  Q. Wang, Y. Huang, H. Lu, G. Zhao, I. Lopez Moreno, "Highly efficient
  real-time streaming and fully on-device speaker diarization with
  multi-stage clustering", arXiv:2210.13690, 2022.

Offline methods give the same labels for "final" and "causal" output.
Streaming methods give two label sequences:

* causal: the label that the method emitted when each embedding arrived;
* final:  the labels at the end of the stream (B4 and P1 can correct
          earlier labels).
"""

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import AgglomerativeClustering

from .timing import CpuTimer


# ---------------------------------------------------------------------------
# Common result type and helpers
# ---------------------------------------------------------------------------


@dataclass
class ClusterResult:
    final: np.ndarray            # (n,) labels at the end of the stream
    causal: np.ndarray           # (n,) labels emitted at arrival time
    step_cpu_ms: np.ndarray      # streaming: CPU ms per step; offline: one value
    n_reclusters: int            # streaming: number of expensive steps; offline: 1
    extra: dict = field(default_factory=dict)

    @property
    def total_cpu_ms(self):
        return float(np.sum(self.step_cpu_ms))


def l2_normalize(X):
    """Scale every row to unit length (cosine similarity becomes a dot product)."""
    X = np.asarray(X, dtype=np.float64)
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    return X / np.maximum(norms, 1e-10)


def relabel_in_order(labels):
    """Rename labels 0, 1, 2, ... in order of first appearance."""
    labels = np.asarray(labels)
    mapping = {}
    out = np.empty(len(labels), dtype=np.int64)
    for i, lab in enumerate(labels):
        if lab not in mapping:
            mapping[lab] = len(mapping)
        out[i] = mapping[lab]
    return out


def hungarian_match(current, previous, next_label=None):
    """Rename ``current`` labels so that they agree with ``previous`` labels.

    ``previous`` holds the labels of the first ``len(previous)`` items; the
    remaining items of ``current`` are new. Each current cluster gets the
    previous label that it overlaps most (one-to-one, Hungarian method). A
    current cluster without a partner gets a new label, starting at
    ``next_label`` (default: one more than the largest previous label). This
    is the same idea as the "Hungarian deflicker" of Wang et al. 2022.
    """
    current = np.asarray(current, dtype=np.int64)
    previous = np.asarray(previous, dtype=np.int64)
    m = len(previous)
    if m == 0:
        return relabel_in_order(current) + (0 if next_label is None else int(next_label))
    cur_ids = np.unique(current)
    prev_ids = np.unique(previous)
    # Overlap counts with numpy (B4 calls this once per step on all items so far).
    ci = np.searchsorted(cur_ids, current[:m])
    pj = np.searchsorted(prev_ids, previous)
    overlap = np.bincount(ci * len(prev_ids) + pj,
                          minlength=len(cur_ids) * len(prev_ids)).reshape(len(cur_ids),
                                                                          len(prev_ids))
    rows, cols = linear_sum_assignment(overlap, maximize=True)
    mapping = {}
    for r, c in zip(rows, cols):
        if overlap[r, c] > 0:
            mapping[cur_ids[r]] = prev_ids[c]
    if next_label is None:
        next_label = int(previous.max()) + 1
    for c in cur_ids:
        if c not in mapping:
            mapping[c] = next_label
            next_label += 1
    lookup = np.array([mapping[c] for c in cur_ids], dtype=np.int64)
    return lookup[np.searchsorted(cur_ids, current)]


def _offline_result(fn, X):
    """Run an offline clusterer once and time it."""
    with CpuTimer() as t:
        labels = relabel_in_order(fn(X))
    return ClusterResult(final=labels, causal=labels.copy(),
                         step_cpu_ms=np.array([t.cpu_ms]), n_reclusters=1)


def run_streaming(clusterer, X):
    """Feed the rows of X one by one to a streaming clusterer and time each step.

    A streaming clusterer has ``step(x) -> int`` (the causal label of x),
    ``labels() -> np.ndarray`` (current labels of all items so far) and an
    ``n_reclusters`` attribute.
    """
    n = X.shape[0]
    causal = np.zeros(n, dtype=np.int64)
    step_ms = np.zeros(n)
    for t in range(n):
        with CpuTimer() as timer:
            causal[t] = clusterer.step(X[t])
        step_ms[t] = timer.cpu_ms
    final = np.asarray(clusterer.labels(), dtype=np.int64)
    return ClusterResult(final=final, causal=causal, step_cpu_ms=step_ms,
                         n_reclusters=int(clusterer.n_reclusters))


# ---------------------------------------------------------------------------
# B1: offline AHC
# ---------------------------------------------------------------------------


def ahc_labels(X, threshold, linkage="average"):
    """Agglomerative clustering with cosine distance (1 - cosine similarity).

    ``threshold`` is the distance at which merging stops.
    """
    if X.shape[0] < 2:
        return np.zeros(X.shape[0], dtype=np.int64)
    model = AgglomerativeClustering(n_clusters=None, metric="cosine",
                                    linkage=linkage, distance_threshold=threshold)
    return model.fit_predict(X)


def run_ahc(X, threshold, linkage="average"):
    return _offline_result(lambda Y: ahc_labels(Y, threshold, linkage), X)


# ---------------------------------------------------------------------------
# B2: offline spectral clustering (spectralcluster package)
# ---------------------------------------------------------------------------


EIGENGAP_TYPES = ("ratio", "ndiff")


def make_spectral_clusterer(style="icassp2018", max_clusters=25, min_clusters=1,
                            autotune=True, fallback_threshold=0.5, min_embeddings=20,
                            p_percentile=0.95, eigengap="ratio"):
    """Build a ``spectralcluster.SpectralClusterer``.

    ``style="icassp2018"`` (B2): the affinity refinements of Wang et al. 2018:
    crop diagonal, Gaussian blur, row-wise threshold, symmetrize, diffuse,
    row-wise normalize. The Gaussian blur smooths along the time axis, so
    the rows must be in time order.

    ``style="turntodiarize"`` (main clusterer of B4 and P1): row-wise
    percentile threshold with binarization, average symmetrize, graph-cut
    Laplacian and row-wise re-normalization, as in the ``spectralcluster``
    Turn-to-Diarize configuration (Xia et al. 2022) without the turn
    constraints. It has no time-axis step, so it also works on the unordered
    AHC centroids of the multi-stage clusterer. (With the ICASSP 2018 blur,
    the multi-stage clusterer failed on synthetic data, because the blur
    mixes unrelated centroids.)

    Auto-tune (Park et al. 2020) searches the threshold percentile in
    [0.40, 0.95] with step 0.05. Without auto-tune, ``p_percentile`` is the
    fixed percentile of the row-wise threshold.

    Do not use auto-tune with ``style="icassp2018"``. That style estimates the
    number of speakers from the eigen-gap ratio of the affinity matrix itself
    (no Laplacian). Real d-vectors and ECAPA embeddings share a large common
    component, so the largest eigenvalue dominates, and auto-tune then
    selects a percentile where the largest gap is after the first
    eigenvalue: one speaker for every file. This made B2 output one speaker
    on every file of the QUICK run kaggle/runs/quick-v5, and so B2 had the
    same DER for both embeddings. ``run_spectral`` turns auto-tune off.

    ``fallback_threshold`` is the AHC cosine-distance threshold that the
    package uses for short inputs (fewer than ``min_embeddings``) and to
    decide whether the input has only one speaker.

    ``eigengap`` sets how the number of speakers comes from the sorted
    eigenvalues: ``"ratio"`` (the package default, lambda[i+1] / lambda[i])
    or ``"ndiff"`` ((lambda[i+1] - lambda[i]) / max(lambda)). With the
    graph-cut Laplacian, "ratio" divides by a small eigenvalue. If the
    speakers form two groups (for example by gender), lambda[1] is close to
    zero and the ratio selects 2 speakers. In full-v1 the final output of B4
    had 2 speakers in 96 (ECAPA) and 114 (Resemblyzer) of the 232 VoxConverse
    test files (reference: 2 speakers in 32 files). tests/test_b4_b2_audit.py
    shows the effect on synthetic data.
    """
    import spectralcluster as sc  # imported here so that B1/B3/P1 work without it

    if eigengap not in EIGENGAP_TYPES:
        raise ValueError(f"unknown eigengap type: {eigengap}")

    if style == "icassp2018":
        refinement = sc.RefinementOptions(
            gaussian_blur_sigma=1,
            p_percentile=p_percentile,
            thresholding_soft_multiplier=0.01,
            thresholding_type=sc.ThresholdType.RowMax,
            refinement_sequence=sc.ICASSP2018_REFINEMENT_SEQUENCE)
        laplacian, renorm = None, False
    elif style == "turntodiarize":
        refinement = sc.RefinementOptions(
            thresholding_soft_multiplier=0.01,
            thresholding_type=sc.ThresholdType.Percentile,
            thresholding_with_binarization=True,
            thresholding_preserve_diagonal=True,
            symmetrize_type=sc.SymmetrizeType.Average,
            p_percentile=p_percentile,
            refinement_sequence=sc.TURNTODIARIZE_REFINEMENT_SEQUENCE)
        laplacian, renorm = sc.LaplacianType.GraphCut, True
    else:
        raise ValueError(f"unknown spectral style: {style}")
    tuner = None
    if autotune:
        tuner = sc.AutoTune(p_percentile_min=0.40, p_percentile_max=0.95,
                            init_search_step=0.05, search_level=1)
    fallback = sc.FallbackOptions(
        spectral_min_embeddings=min_embeddings,
        single_cluster_condition=sc.SingleClusterCondition.FallbackClusterer,
        fallback_clusterer_type=sc.FallbackClustererType.Agglomerative,
        agglomerative_threshold=fallback_threshold)
    return sc.SpectralClusterer(
        min_clusters=min_clusters,
        max_clusters=max_clusters,
        refinement_options=refinement,
        autotune=tuner,
        fallback_options=fallback,
        laplacian_type=laplacian,
        row_wise_renorm=renorm,
        custom_dist="cosine",
        eigengap_type=(sc.EigenGapType.Ratio if eigengap == "ratio"
                       else sc.EigenGapType.NormalizedDiff))


def merge_consecutive(X, max_items):
    """Average blocks of consecutive rows so that at most ``max_items`` rows remain.

    Returns the merged matrix and the block size. The rows stay in time
    order, so the Gaussian blur of the ICASSP 2018 refinement stays valid.
    """
    n = X.shape[0]
    block = int(np.ceil(n / max_items)) if max_items and n > max_items else 1
    if block == 1:
        return X, 1
    n_blocks = int(np.ceil(n / block))
    merged = np.stack([X[i * block:(i + 1) * block].mean(axis=0) for i in range(n_blocks)])
    return l2_normalize(merged), block


B2_STYLES = ("icassp2018", "turntodiarize")


def run_spectral(X, max_embeddings=1500, style="icassp2018", autotune=None,
                 p_percentile=0.95, **kwargs):
    """B2. Long inputs are merged in time blocks first (see ``merge_consecutive``).

    The eigen-decomposition of an n x n matrix costs O(n^3); one VoxConverse
    file can have more than 5,000 embeddings. ``max_embeddings=None`` turns
    the merge off.

    ``style="icassp2018"`` (full run full-v1): the refinement of Wang et al.
    2018 with the fixed percentile ``p_percentile`` (0.95) and the number of
    speakers from the eigen-gap of the refined affinity itself (no
    Laplacian). With real embeddings this estimate is almost always the
    smallest allowed count: the affinity (cos + 1) / 2 has a large common
    component, so its first eigenvalue dominates the eigen-gap ratio. In
    full-v1, B2 gave 1.0 speakers per file on VoxConverse with ECAPA (DER
    46%), and ``spectralcluster.configs.icassp2018_clusterer`` (min_clusters=2)
    gives 2 speakers on the same synthetic data
    (tests/test_b4_b2_audit.py).

    ``style="turntodiarize"``: the offline form of the main clusterer of B4:
    percentile threshold with binarization, graph-cut Laplacian, row-wise
    re-normalization and auto-tune of the percentile
    (``spectralcluster.configs.turntodiarize_clusterer`` without the speaker
    turn constraints, which need a turn detector). ``autotune=None`` turns
    auto-tune on for this style and off for ``icassp2018``.
    """
    if style not in B2_STYLES:
        raise ValueError(f"unknown B2 style: {style}")
    if autotune is None:
        autotune = style == "turntodiarize"
    clusterer = make_spectral_clusterer(style=style, autotune=autotune,
                                        p_percentile=p_percentile, **kwargs)
    info = {}

    def fn(Y):
        merged, block = merge_consecutive(Y, max_embeddings)
        info["merge_block"] = block
        labels = clusterer.predict(merged)
        info["n_clusters"] = int(len(np.unique(labels)))
        info["p_percentile"] = float(clusterer.refinement_options.p_percentile)
        return np.repeat(labels, block)[:Y.shape[0]]

    result = _offline_result(fn, X)
    result.extra.update(info)
    return result


# ---------------------------------------------------------------------------
# B3: naive online clustering
# ---------------------------------------------------------------------------


class NaiveOnlineClusterer:
    """Assign each embedding to the nearest centroid, or start a new speaker.

    If the best cosine similarity to an existing centroid is at least
    ``threshold``, the embedding gets that label and the centroid moves to
    the running mean. Otherwise the embedding starts a new cluster.
    Labels are never corrected, so causal and final labels are equal.
    """

    def __init__(self, threshold):
        self.threshold = float(threshold)
        self.sums = []        # running sum of embeddings per cluster
        self.centroids = []   # unit-length centroid per cluster
        self._labels = []
        self.n_reclusters = 0  # this method never re-clusters

    def step(self, x):
        x = x / max(np.linalg.norm(x), 1e-10)
        if self.centroids:
            sims = np.asarray(self.centroids) @ x
            best = int(np.argmax(sims))
            if sims[best] >= self.threshold:
                self.sums[best] = self.sums[best] + x
                self.centroids[best] = self.sums[best] / np.linalg.norm(self.sums[best])
                self._labels.append(best)
                return best
        self.sums.append(x.copy())
        self.centroids.append(x.copy())
        self._labels.append(len(self.centroids) - 1)
        return self._labels[-1]

    def labels(self):
        return np.array(self._labels, dtype=np.int64)


def run_naive(X, threshold):
    return run_streaming(NaiveOnlineClusterer(threshold), X)


# ---------------------------------------------------------------------------
# B4: multi-stage clustering (Wang et al. 2022), reference implementation
# ---------------------------------------------------------------------------


DEFLICKER_MODES = ("library", "stable", "emitted")


class MultiStageStreaming:
    """Thin wrapper around ``spectralcluster.MultiStageClusterer``.

    Default bounds follow Wang et al. 2022: L=50 (fallback AHC below this
    size), U1=100 (pre-clusterer output size, main clusterer input bound)
    and U2=600 (cache size that triggers dynamic compression). The Hungarian
    deflicker keeps labels consistent between steps.

    Every call of ``step`` runs the full pipeline (pre-clusterer + spectral
    main clusterer) on the cache. ``diar.knn_gated`` reuses this object and
    skips most of these calls.

    ``deflicker`` sets how the labels of a step are matched to the labels of
    the step before:

    * ``"library"`` (full run full-v1): ``spectralcluster.Deflicker.Hungarian``
      (``match_labels`` in spectralcluster 0.2.24). It has two defects for a
      causal output. (1) A cluster that holds only the new embedding keeps its
      raw label number, and that number can be the label that the matching
      gave to another speaker: two speakers then share one label. This happens
      after the number of clusters goes down, because the matched labels are
      then not 0..k-1. (2) A new speaker can get the label of a speaker that
      an earlier step merged away, so one label means two speakers in the
      causal output. Also, it matches each step to the corrected labels of
      the step before, not to the emitted labels, so the label of a speaker
      drifts when its cluster splits and merges again.
    * ``"stable"``: Hungarian matching on overlap (``hungarian_match``) with
      the labels of the step before; a cluster without a partner gets a
      label that was never used before. This removes the collisions, but it
      does not stop the drift: a cluster that splits and merges again gets
      new labels, so the causal output has more labels (diagnostic only).
    * ``"emitted"``: the same matching, but with the labels that were
      emitted (the causal labels of all earlier items), not with the
      corrected labels of the step before. A speaker keeps the label that
      the method emitted for it. The partition of each step does not change,
      only the names of its clusters, so the final DER does not change.
      On synthetic streams (tools/synthetic_deflicker_audit.py, see
      docs/framing.md) this raises the causal accuracy of B4 from 81% to 90%;
      a per-step optimal mapping (an oracle) gives 91%.
    """

    def __init__(self, L=50, U1=100, U2=600, fallback_threshold=0.5,
                 max_clusters=25, autotune=True, deflicker="library", eigengap="ratio"):
        import spectralcluster as sc

        if deflicker not in DEFLICKER_MODES:
            raise ValueError(f"unknown deflicker mode: {deflicker}")
        self.deflicker = deflicker
        # MultiStageClusterer requires max_spectral_size=None on the main
        # clusterer and sets the fallback options itself.
        main = make_spectral_clusterer(style="turntodiarize", max_clusters=max_clusters,
                                       min_clusters=1, autotune=autotune,
                                       fallback_threshold=fallback_threshold,
                                       eigengap=eigengap)
        self.ms = sc.MultiStageClusterer(
            main_clusterer=main, fallback_threshold=fallback_threshold,
            L=L, U1=U1, U2=U2,
            deflicker=(sc.Deflicker.Hungarian if deflicker == "library"
                       else sc.Deflicker.NoDeflicker))
        self._labels = np.zeros(0, dtype=np.int64)
        self._emitted = []       # the causal label of every item so far
        self._next_id = 0        # the smallest label that was never used
        self.n_reclusters = 0

    def full_step(self, x):
        """Run one full multi-stage step. Returns labels of all items so far."""
        raw = np.asarray(self.ms.streaming_predict(x)).astype(np.int64)
        if self.deflicker != "library":
            previous = self._labels if self.deflicker == "stable" else self._emitted
            raw = hungarian_match(raw, previous, next_label=self._next_id)
            self._next_id = max(self._next_id, int(raw.max()) + 1)
        self._labels = raw
        self._emitted.append(int(raw[-1]))
        self.n_reclusters += 1
        return self._labels

    def append_cheap(self, label):
        """Record the label of a step that the caller did without clustering (P1)."""
        self._labels = np.append(self._labels, label)
        self._emitted.append(int(label))
        self._next_id = max(self._next_id, int(label) + 1)

    def step(self, x):
        return int(self.full_step(x)[-1])

    def labels(self):
        return self._labels


def run_multistage(X, **kwargs):
    return run_streaming(MultiStageStreaming(**kwargs), X)


# ---------------------------------------------------------------------------
# Registry used by the pipeline and the notebook
# ---------------------------------------------------------------------------


# Keys of a configuration that are part of its tag but are not clusterer arguments.
# "upstream": the hash of the dev selections that P1, P2 and P3 depend on
# (experiment.upstream_stamp). "timer_s": the timer of P6 in seconds (its period
# in steps is the clusterer argument "period").
TAG_ONLY_PARAMS = ("upstream", "timer_s")


def run_method(kind, X, params):
    """Run the clusterer ``kind`` with keyword ``params`` on embeddings ``X``."""
    params = {k: v for k, v in params.items() if k not in TAG_ONLY_PARAMS}
    X = l2_normalize(X)
    if kind == "ahc":
        return run_ahc(X, **params)
    if kind == "spectral":
        return run_spectral(X, **params)
    if kind == "naive":
        return run_naive(X, **params)
    if kind == "multistage":
        return run_multistage(X, **params)
    if kind == "knn_gated":
        from .knn_gated import run_knn_gated
        return run_knn_gated(X, **params)
    if kind == "centroid_gated":
        from .knn_gated import run_centroid_gated
        return run_centroid_gated(X, **params)
    if kind == "centroid_threshold_gated":
        from .knn_gated import run_centroid_threshold_gated
        return run_centroid_threshold_gated(X, **params)
    if kind == "window_ahc":
        from .knn_gated import run_window_ahc
        return run_window_ahc(X, **params)
    if kind == "fixed_schedule":
        from .knn_gated import run_fixed_schedule
        return run_fixed_schedule(X, **params)
    raise ValueError(f"unknown clustering method: {kind}")
