"""P1: kNN-gated streaming clustering (the author's method).

Idea: most new embeddings belong to a speaker that the system already knows. For
these, a k-nearest-neighbour vote over recent labelled embeddings is enough.
Run the expensive clusterer only when the vote is not confident.

For each new embedding x_t:

1. Take the ``window`` most recent labelled embeddings (the memory).
2. Find the ``k`` most similar items by cosine similarity.
3. Weighted vote: each neighbour votes for its label with weight
   max(similarity, 0). Let y be the winning label and c its share of the
   vote (the confidence). Let s be the mean similarity between x_t and all
   memory items with label y.
4. Gate: if c >= ``threshold`` and s >= ``min_similarity`` (and fewer than
   ``max_skip`` steps passed since the last re-cluster), emit y. This is a
   cheap step: no re-clustering.
5. Otherwise run one full step of the expensive clusterer (the backend).
   The backend may also correct earlier labels. The memory then gets the
   new labels. The labels that were already emitted do not change.

A full step also runs, whatever the vote, in these cases: the memory has
fewer than ``k`` items (so the first ``k`` steps re-cluster), all vote
weights are 0, or the backend requests it (``must_run_full``). The
multi-stage backend requests a full step when the next embedding would fill
its cache to U2 rows, because the dynamic compression happens inside a full
step. Ties in the vote go to one label in a fixed order.

The gate is independent of the backend. Two backends are given:

* ``MultiStageBackend``: the multi-stage clusterer of Wang et al. 2022
  (``spectralcluster`` 0.2.24). A cheap step only appends x_t to its cache,
  so its memory bound and its dynamic compression stay in place. This is the
  P1 configuration of the paper plan.
* ``WindowBackend``: any offline clusterer (for example AHC) on the recent
  history, with Hungarian matching to the emitted labels. It needs only
  numpy, scipy and scikit-learn. P4 (the v3 experiments, docs/framing.md
  section 8) is the gate in front of average-linkage AHC on the most recent
  600 embeddings. B5 (``FullStepStreaming``) is the same back end at every
  step, with no gate.

P2 (``CentroidGatedClusterer``, optional, off in the main run) uses the
same gate, but its cheap path is the nearest-centroid update of B3. It is the
contingency method for the case that B3 beats P1 (see docs/framing.md).
P3 (``CentroidThresholdGatedClusterer``, optional, off in the main run) is an
ablation of P1: the same cheap path and re-cluster, but the gate is a plain
nearest-centroid similarity threshold instead of the kNN vote.
P5 (``run_fixed_schedule``) is the baseline with a fixed schedule: one full
step on every n-th embedding, and the kNN vote label in between.

To replace this method with another implementation, keep the interface of
``KNNGatedClusterer``: ``step(x) -> int``, ``labels() -> np.ndarray`` and the
``n_reclusters`` attribute. ``diar.cluster.run_streaming`` times any object
with this interface.
"""

import numpy as np

from .cluster import (MultiStageStreaming, ahc_labels, hungarian_match,
                      run_streaming)


# ---------------------------------------------------------------------------
# The gate
# ---------------------------------------------------------------------------


class KNNGatedClusterer:
    """kNN vote in front of an expensive streaming clusterer.

    Args:
      backend: object with ``full_step(x) -> labels of all items so far``,
        ``skip_step(x, label)`` and ``must_run_full() -> bool``.
      k: number of neighbours in the vote.
      threshold: minimum vote share of the winning label (0..1). A lower
        threshold accepts more votes, so it gives fewer re-clusters.
      min_similarity: minimum mean cosine similarity between x and the memory
        items of the winning label. This catches a new speaker (no label is
        similar enough). It also catches a label that holds two speakers,
        for example when the backend has not yet split a new speaker.
      window: number of recent labelled embeddings in the memory.
      max_skip: force a full step after this many cheap steps (None = never).
    """

    def __init__(self, backend, k=10, threshold=0.8, min_similarity=0.5,
                 window=600, max_skip=None):
        if k < 1:
            raise ValueError("k must be at least 1")
        self.backend = backend
        self.k = int(k)
        self.threshold = float(threshold)
        self.min_similarity = float(min_similarity)
        self.max_skip = max_skip
        self.window = int(window)
        # Memory: a ring buffer of the most recent embeddings, their time
        # indices and their current labels.
        self.mem_x = None                                 # (window, d), created at step 1
        self.mem_t = np.zeros(self.window, dtype=np.int64)
        self.mem_label = np.zeros(self.window, dtype=np.int64)
        self.mem_n = 0                                    # number of filled slots
        self._labels = []          # current label of every item so far
        self.n_reclusters = 0
        self._since_full = 0
        self.confidences = []      # vote confidence per step (nan = no vote)

    def vote(self, x):
        """Return (label, confidence, label_similarity) or None if memory is too small.

        label_similarity is the mean cosine similarity between x and all
        memory items that carry the winning label. It is low for a new
        speaker, and also when the winning label holds two speakers.
        """
        if self.mem_n < self.k:
            return None
        sims = self.mem_x[:self.mem_n] @ x
        labels = self.mem_label[:self.mem_n]
        top = np.argpartition(-sims, self.k - 1)[:self.k]
        scores = {}
        for lab, w in zip(labels[top], np.maximum(sims[top], 0.0)):
            scores[lab] = scores.get(lab, 0.0) + w
        total = sum(scores.values())
        if total <= 0.0:
            return None
        winner = max(scores, key=scores.get)
        label_similarity = float(sims[labels == winner].mean())
        return int(winner), scores[winner] / total, label_similarity

    def _remember(self, x, t, label):
        """Put (x, t, label) in the ring buffer; the oldest item drops out."""
        if self.mem_x is None:
            self.mem_x = np.zeros((self.window, len(x)))
        slot = t % self.window
        self.mem_x[slot] = x
        self.mem_t[slot] = t
        self.mem_label[slot] = label
        self.mem_n = min(self.mem_n + 1, self.window)

    def step(self, x):
        x = x / max(np.linalg.norm(x), 1e-10)
        t = len(self._labels)
        result = self.vote(x)
        accept = (
            result is not None
            and result[1] >= self.threshold
            and result[2] >= self.min_similarity
            and (self.max_skip is None or self._since_full < self.max_skip)
            and not self.backend.must_run_full()
        )
        self.confidences.append(np.nan if result is None else result[1])
        if accept:
            label = self.cheap_label(x, result[0])
            accept = label is not None
        all_labels = None
        if accept:
            # Cheap step: no re-cluster.
            self.backend.skip_step(x, label)
            self._labels.append(label)
            self._since_full += 1
        else:
            # Expensive step: re-cluster. Earlier labels may change, so the
            # labels in the memory are refreshed too.
            all_labels = np.asarray(self.backend.full_step(x), dtype=np.int64)
            self._labels = all_labels.tolist()
            if self.mem_n:
                self.mem_label[:self.mem_n] = all_labels[self.mem_t[:self.mem_n]]
            label = self._labels[-1]
            self.n_reclusters += 1
            self._since_full = 0
        self._remember(x, t, label)
        self.after_step(x, label, all_labels)
        return label

    def cheap_label(self, x, vote_label):
        """Label of a cheap step that the gate accepted, or None to re-cluster instead.

        P1 emits the winner of the vote. ``CentroidGatedClusterer`` (P2)
        overrides this method.
        """
        return vote_label

    def after_step(self, x, label, all_labels):
        """Called at the end of each step. ``all_labels`` is None after a cheap step.

        P1 does nothing here. ``CentroidGatedClusterer`` (P2) updates its
        centroids.
        """

    def labels(self):
        return np.array(self._labels, dtype=np.int64)


# ---------------------------------------------------------------------------
# Backend 1: multi-stage clustering (Wang et al. 2022)
# ---------------------------------------------------------------------------


class MultiStageBackend:
    """Gate the reference ``spectralcluster.MultiStageClusterer``.

    A cheap step must keep the clusterer state the same as if the clusterer
    had seen x_t. The method below repeats the bookkeeping of
    ``MultiStageClusterer.streaming_predict`` (spectralcluster 0.2.24) without
    the clustering: append x_t to the cache, extend the compression map, and
    append the voted label to the previous output (used by the Hungarian
    deflicker). It uses internal attributes, so keep the version pin.
    """

    def __init__(self, **multistage_kwargs):
        self.inner = MultiStageStreaming(**multistage_kwargs)
        self.ms = self.inner.ms

    def full_step(self, x):
        return self.inner.full_step(x)

    def must_run_full(self):
        # Dynamic compression happens inside a full step when the cache
        # reaches U2 rows. Do not let a cheap step pass that point.
        cache = self.ms.cache
        return cache is None or cache.shape[0] + 1 >= self.ms.U2

    def skip_step(self, x, label):
        ms = self.ms
        ms.num_embeddings += 1
        ms.cache = np.vstack([ms.cache, x])
        if ms.compression_labels is not None:
            # The new cache row is a new compressed item.
            ms.compression_labels = np.append(
                ms.compression_labels, max(ms.compression_labels) + 1)
        ms.previous_output = np.append(ms.previous_output, label)
        self.inner.append_cheap(label)


# ---------------------------------------------------------------------------
# Backend 2: any offline clusterer on the recent history
# ---------------------------------------------------------------------------


class WindowBackend:
    """Re-cluster the last ``history`` embeddings with an offline clusterer.

    The labels inside the history are matched to earlier labels with the
    Hungarian method (on overlap), so a speaker keeps its label. Labels
    older than the history do not change. ``history=None`` re-clusters
    everything.

    ``match`` sets the labels that a full step is matched to:

    * ``"emitted"`` (default, P4 and B5): the labels that were emitted (the
      causal label of every earlier item), as ``deflicker="emitted"`` does
      for B4. A speaker keeps the label that the method emitted for it, also
      when its cluster splits and merges again.
    * ``"previous"``: the corrected labels of the step before (the
      behaviour before the v3 experiments, as ``deflicker="stable"`` of
      B4). A cluster that splits and merges again can then get a new label.

    A cluster without a partner gets the smallest label that was never used.
    """

    MATCH_MODES = ("emitted", "previous")

    def __init__(self, offline_fn, history=None, match="emitted"):
        if match not in self.MATCH_MODES:
            raise ValueError(f"unknown match mode: {match}")
        self.offline_fn = offline_fn
        self.history = history
        self.match = match
        self.X = []
        self._labels = np.zeros(0, dtype=np.int64)
        self._emitted = []       # the causal label of every item so far
        self._next_id = 0        # the smallest label that was never used

    def must_run_full(self):
        return False

    def skip_step(self, x, label):
        self.X.append(x)
        self._labels = np.append(self._labels, label)
        self._emitted.append(int(label))
        self._next_id = max(self._next_id, int(label) + 1)

    def full_step(self, x):
        self.X.append(x)
        n = len(self.X)
        start = 0 if self.history is None else max(0, n - int(self.history))
        window_labels = np.asarray(self.offline_fn(np.asarray(self.X[start:])))
        if self.match == "emitted":
            previous = np.asarray(self._emitted[start:], dtype=np.int64)
        else:
            previous = self._labels[start:]
        matched = hungarian_match(window_labels, previous, next_label=self._next_id)
        self._next_id = max(self._next_id, int(matched.max()) + 1)
        self._labels = np.concatenate([self._labels[:start], matched]).astype(np.int64)
        self._emitted.append(int(self._labels[-1]))
        return self._labels


class FullStepStreaming:
    """Run a full step of ``backend`` for every new embedding (no gate).

    B5 is this object with a ``WindowBackend`` that runs average-linkage AHC
    on the most recent ``history`` embeddings. The interface is that of
    ``KNNGatedClusterer``, so ``run_streaming`` times it.
    """

    def __init__(self, backend):
        self.backend = backend
        self.n_reclusters = 0
        self._labels = np.zeros(0, dtype=np.int64)

    def step(self, x):
        x = x / max(np.linalg.norm(x), 1e-10)
        self._labels = np.asarray(self.backend.full_step(x), dtype=np.int64)
        self.n_reclusters += 1
        return int(self._labels[-1])

    def labels(self):
        return self._labels


# ---------------------------------------------------------------------------
# P2 (optional, not in the main run): the gate in front of B3 and B4
# ---------------------------------------------------------------------------


class CentroidGatedClusterer(KNNGatedClusterer):
    """P2: the vote gate of P1, with the nearest-centroid update of B3 as the cheap path.

    The gate is the same as in P1 (vote share >= ``threshold``, label
    similarity >= ``min_similarity``, ``max_skip``, backend limits). When the
    gate accepts, P2 does not emit the vote winner. It does what B3 does:
    it gives x the label of the nearest centroid and moves that centroid.
    If the nearest centroid has a cosine similarity below
    ``centroid_threshold`` (where B3 would open a new speaker), P2 runs a
    full backend step instead, because a new speaker is the case that the
    expensive clusterer must decide.

    The centroids follow the backend: after each full step, the embeddings
    whose label changed move to the centroid of their new label. So a
    re-cluster also corrects the cheap path. P2 keeps every embedding for
    this (n x d floats).

    P2 is a contingency method for the case that B3 beats P1. It is off in
    the main run (``Settings.enable_p2 = False``).
    """

    def __init__(self, backend, centroid_threshold=0.5, **kwargs):
        super().__init__(backend, **kwargs)
        self.centroid_threshold = float(centroid_threshold)
        self.n_new_speaker_escalations = 0   # accepted votes sent to the backend
        self._X = None                       # (capacity, d) buffer of all embeddings
        self._n = 0
        self._cur = np.zeros(0, dtype=np.int64)   # labels that the centroids use
        self._sums = {}                      # label -> sum of its embeddings
        self._counts = {}                    # label -> number of embeddings

    def nearest_centroid(self, x):
        """(label, cosine similarity) of the centroid nearest to x, or None if none exists."""
        if not self._sums:
            return None
        labels = list(self._sums)
        C = np.stack([self._sums[lab] for lab in labels])
        sims = (C @ x) / np.maximum(np.linalg.norm(C, axis=1), 1e-10)
        best = int(np.argmax(sims))
        return int(labels[best]), float(sims[best])

    def cheap_label(self, x, vote_label):
        near = self.nearest_centroid(x)
        if near is None:
            return None
        if near[1] < self.centroid_threshold:
            self.n_new_speaker_escalations += 1
            return None
        return near[0]

    def _append(self, x):
        if self._X is None:
            self._X = np.zeros((1024, len(x)))
        elif self._n == self._X.shape[0]:
            self._X = np.vstack([self._X, np.zeros_like(self._X)])
        self._X[self._n] = x
        self._n += 1

    def _move(self, idx, old, new):
        """Move the embeddings ``idx`` from the centroids ``old`` to ``new``."""
        for lab in np.unique(old):
            sel = idx[old == lab]
            self._sums[lab] = self._sums[lab] - self._X[sel].sum(axis=0)
            self._counts[lab] -= len(sel)
            if self._counts[lab] <= 0:
                del self._sums[lab], self._counts[lab]
        for lab in np.unique(new):
            sel = idx[new == lab]
            self._sums[lab] = self._sums.get(lab, 0.0) + self._X[sel].sum(axis=0)
            self._counts[lab] = self._counts.get(lab, 0) + len(sel)

    def after_step(self, x, label, all_labels):
        t = self._n
        self._append(x)
        if all_labels is not None:
            new = np.asarray(all_labels, dtype=np.int64)
            changed = np.flatnonzero(self._cur != new[:t])
            if changed.size:
                self._move(changed, self._cur[changed], new[changed])
            self._cur = new.copy()
        else:
            self._cur = np.append(self._cur, label)
        self._move(np.array([t]), np.zeros(0, dtype=np.int64), np.array([label]))

    def centroids(self):
        """{label: unit-length centroid} of the current labels."""
        return {lab: s / max(np.linalg.norm(s), 1e-10) for lab, s in self._sums.items()}


class CentroidThresholdGatedClusterer(CentroidGatedClusterer):
    """P3: an ablation of P1 without the kNN vote.

    The structure is that of P1: a cheap step without re-cluster, or a full
    backend step (B4 in the run). Only the gate is different. P1 asks "do
    the k nearest recent embeddings agree on a label?". P3 asks only "is
    the nearest speaker centroid similar enough?": if the cosine similarity
    of x to its nearest centroid is at least ``threshold``, P3 emits the
    label of that centroid and moves the centroid (as B3); otherwise it
    re-clusters. The centroids follow the backend, as in P2.

    A higher ``threshold`` gives more re-clusters, as the vote threshold of
    P1 does. ``max_skip`` and the backend limits work as in P1. P3 keeps
    no kNN memory. It is off in the main run (``Settings.enable_p3``).
    """

    def __init__(self, backend, threshold=0.8, max_skip=None):
        super().__init__(backend, centroid_threshold=threshold, k=1, threshold=threshold,
                         min_similarity=threshold, window=1, max_skip=max_skip)

    def vote(self, x):
        # The gate of the base class accepts if confidence >= threshold and
        # similarity >= min_similarity; both are the centroid similarity here.
        near = self.nearest_centroid(x)
        if near is None:
            return None
        return near[0], near[1], near[1]

    def cheap_label(self, x, vote_label):
        return vote_label           # the label of the nearest centroid

    def _remember(self, x, t, label):
        pass                        # no kNN memory


# ---------------------------------------------------------------------------
# Entry points used by diar.cluster.run_method
# ---------------------------------------------------------------------------


def make_backend(backend="multistage", ahc_threshold=0.5, history=None, **multistage_kwargs):
    """The expensive clusterer of P1 and P2 (see ``run_knn_gated``)."""
    if backend == "multistage":
        return MultiStageBackend(**multistage_kwargs)
    if backend == "ahc":
        return WindowBackend(lambda Y: ahc_labels(Y, ahc_threshold), history=history)
    raise ValueError(f"unknown backend: {backend}")


def _run_gated(gated, X):
    result = run_streaming(gated, X)
    conf = np.asarray(gated.confidences, dtype=np.float64)
    result.extra["mean_vote_confidence"] = float(np.nanmean(conf)) if np.isfinite(conf).any() else None
    return result


def run_knn_gated(X, k=10, threshold=0.8, min_similarity=0.5, window=600,
                  max_skip=None, backend="multistage", ahc_threshold=0.5,
                  history=None, **multistage_kwargs):
    """Run P1 on the rows of X (already L2-normalised).

    ``backend="multistage"`` gates B4 (extra keyword arguments go to
    ``MultiStageStreaming``). ``backend="ahc"`` gates offline AHC with
    distance threshold ``ahc_threshold`` on the last ``history`` items.
    """
    be = make_backend(backend, ahc_threshold, history, **multistage_kwargs)
    gated = KNNGatedClusterer(be, k=k, threshold=threshold,
                              min_similarity=min_similarity, window=window,
                              max_skip=max_skip)
    return _run_gated(gated, X)


def run_centroid_gated(X, centroid_threshold=0.5, k=10, threshold=0.8, min_similarity=0.5,
                       window=600, max_skip=None, backend="multistage", ahc_threshold=0.5,
                       history=None, **multistage_kwargs):
    """Run P2 on the rows of X (already L2-normalised).

    ``centroid_threshold`` is the cosine-similarity threshold of B3 (the
    main run uses the dev-selected B3 threshold). The other arguments are
    the same as for ``run_knn_gated``.
    """
    be = make_backend(backend, ahc_threshold, history, **multistage_kwargs)
    gated = CentroidGatedClusterer(be, centroid_threshold=centroid_threshold, k=k,
                                   threshold=threshold, min_similarity=min_similarity,
                                   window=window, max_skip=max_skip)
    result = _run_gated(gated, X)
    result.extra["n_new_speaker_escalations"] = int(gated.n_new_speaker_escalations)
    return result


def run_centroid_threshold_gated(X, threshold=0.8, max_skip=None, backend="multistage",
                                 ahc_threshold=0.5, history=None, **multistage_kwargs):
    """Run P3 on the rows of X (already L2-normalised).

    ``threshold`` is the minimum cosine similarity to the nearest speaker
    centroid for a cheap step. The backend arguments are those of
    ``run_knn_gated``.
    """
    be = make_backend(backend, ahc_threshold, history, **multistage_kwargs)
    gated = CentroidThresholdGatedClusterer(be, threshold=threshold, max_skip=max_skip)
    result = _run_gated(gated, X)
    result.extra.pop("mean_vote_confidence", None)
    sims = np.asarray(gated.confidences, dtype=np.float64)
    result.extra["mean_centroid_similarity"] = (float(np.nanmean(sims))
                                                if np.isfinite(sims).any() else None)
    return result


def run_window_ahc(X, ahc_threshold=0.5, history=600):
    """Run B5 on the rows of X (already L2-normalised): streaming window AHC.

    At every step, average-linkage AHC (cosine distance threshold
    ``ahc_threshold``) runs on the most recent ``history`` embeddings. The
    labels are matched to the emitted labels (``WindowBackend``). B5 is P4
    without the gate.
    """
    clusterer = FullStepStreaming(make_backend("ahc", ahc_threshold, history))
    return run_streaming(clusterer, X)


def run_fixed_schedule(X, period=1, k=10, window=600, backend="multistage", ahc_threshold=0.5,
                       history=None, **multistage_kwargs):
    """Run P5 on the rows of X (already L2-normalised): a fixed re-cluster schedule.

    P5 runs one full backend step on every ``period``-th embedding and emits
    the label of the kNN vote (``k`` neighbours in a memory of ``window``
    items) on the steps in between. This is the P1 gate with a vote that is
    always accepted (vote threshold 0, no similarity test) and
    ``max_skip = period - 1``. As in P1, a full step also runs when the
    memory has fewer than ``k`` items, when all vote weights are 0, and when
    the multi-stage backend must compress its cache. ``period=1`` re-clusters
    at every step. The run selects ``period`` from the dev re-cluster rate of
    the dev-selected P1 (``experiment.p5_period``).
    """
    period = int(period)
    if period < 1:
        raise ValueError("period must be at least 1")
    be = make_backend(backend, ahc_threshold, history, **multistage_kwargs)
    gated = KNNGatedClusterer(be, k=k, threshold=0.0, min_similarity=-np.inf, window=window,
                              max_skip=period - 1)
    return _run_gated(gated, X)
