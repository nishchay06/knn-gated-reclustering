"""Unit tests for the clusterers on synthetic Gaussian embeddings.

The data needs only numpy. Each synthetic speaker has a random unit mean
vector; each embedding is the mean plus Gaussian noise, scaled to unit
length. In 64 dimensions random means are almost orthogonal, so speakers are
well separated. The spectral (B2) and multi-stage (B4, P1 with the
multi-stage backend) tests need the ``spectralcluster`` package; they are
skipped if it is not installed.
"""

import numpy as np
import pytest
from scipy.optimize import linear_sum_assignment

from diar.cluster import (NaiveOnlineClusterer, ahc_labels, hungarian_match,
                          run_method, run_streaming)
from diar.knn_gated import KNNGatedClusterer, WindowBackend, run_knn_gated

DIM = 64


def make_stream(turns, noise=0.06, seed=0, dim=DIM):
    """Synthetic stream: ``turns`` is a list of (speaker, n_embeddings)."""
    rng = np.random.default_rng(seed)
    n_spk = max(s for s, _ in turns) + 1
    means = rng.normal(size=(n_spk, dim))
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    X, y = [], []
    for spk, n in turns:
        e = means[spk] + noise * rng.normal(size=(n, dim))
        X.append(e)
        y += [spk] * n
    X = np.vstack(X)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    return X, np.array(y)


def accuracy(true, pred):
    """Fraction of items with the right label after the best one-to-one mapping."""
    t_ids, p_ids = np.unique(true), np.unique(pred)
    c = np.zeros((len(p_ids), len(t_ids)))
    for i, p in enumerate(p_ids):
        for j, t in enumerate(t_ids):
            c[i, j] = np.sum((pred == p) & (true == t))
    r, k = linear_sum_assignment(c, maximize=True)
    return c[r, k].sum() / len(true)


# Speakers come back after other speakers, so label consistency matters.
TURNS = [(0, 40), (1, 30), (0, 25), (2, 40), (1, 20), (3, 35), (0, 30), (2, 20), (3, 25)]

OFFLINE = [
    ("ahc", {"threshold": 0.5}),
    ("spectral", {}),
]
STREAMING = [
    ("naive", {"threshold": 0.5}),
    ("multistage", {}),  # Wang et al. 2022 bounds: L=50, U1=100, U2=600
    ("knn_gated", {"backend": "ahc", "ahc_threshold": 0.5, "k": 5,
                   "threshold": 0.8, "min_similarity": 0.5, "window": 100}),
    ("knn_gated", {"backend": "multistage", "k": 10, "threshold": 0.8,
                   "min_similarity": 0.5, "window": 100}),
]


def needs_spectralcluster(kind, params):
    return kind in ("spectral", "multistage") or params.get("backend") == "multistage"


@pytest.mark.parametrize("kind,params", OFFLINE + STREAMING)
def test_recovers_well_separated_speakers(kind, params):
    if needs_spectralcluster(kind, params):
        pytest.importorskip("spectralcluster")
    X, y = make_stream(TURNS, seed=1)
    res = run_method(kind, X, params)
    assert len(res.final) == len(y) and len(res.causal) == len(y)
    assert len(np.unique(res.final)) == 4
    assert accuracy(y, res.final) >= 0.98


def turn_slices(turns):
    """(speaker, slice) for each turn of a TURNS list."""
    out, start = [], 0
    for spk, n in turns:
        out.append((spk, slice(start, start + n)))
        start += n
    return out


@pytest.mark.parametrize("kind,params", STREAMING)
def test_streaming_labels_stay_consistent_over_time(kind, params):
    """A returning speaker gets its old label back in the causal output."""
    if needs_spectralcluster(kind, params):
        pytest.importorskip("spectralcluster")
    X, y = make_stream(TURNS, seed=2)
    res = run_method(kind, X, params)
    # The bound is below 1: a streaming method needs some embeddings of a new
    # speaker before it opens a new cluster (B4 can lag by 20 or more steps).
    assert accuracy(y, res.causal) >= 0.8
    # Final label of each speaker (the most frequent one).
    final_label = {s: np.bincount(res.final[y == s]).argmax() for s in range(4)}
    assert len(set(final_label.values())) == 4
    seen = set()
    for spk, sl in turn_slices(TURNS):
        if spk in seen:
            # Returning speaker: most causal labels of this turn are its label.
            assert np.mean(res.causal[sl] == final_label[spk]) >= 0.8, (spk, sl)
        seen.add(spk)


def test_offline_methods_have_equal_final_and_causal_labels():
    X, _ = make_stream(TURNS, seed=3)
    res = run_method("ahc", X, {"threshold": 0.5})
    assert np.array_equal(res.final, res.causal)
    assert res.n_reclusters == 1


def test_knn_gate_reclusters_less_as_threshold_drops():
    # More noise and quick speaker changes, so that votes are not always unanimous.
    turns = [(i % 3, 6) for i in range(40)]
    X, y = make_stream(turns, noise=0.13, seed=4)
    counts = []
    for thr in (1.0, 0.95, 0.8, 0.6, 0.4):
        backend = WindowBackend(lambda Y: ahc_labels(Y, 0.8), history=200)
        gated = KNNGatedClusterer(backend, k=10, threshold=thr,
                                  min_similarity=0.3, window=200)
        res = run_streaming(gated, X)
        counts.append(res.n_reclusters)
        assert accuracy(y, res.final) >= 0.98
    # Non-increasing as the threshold drops, and a real reduction overall.
    assert all(a >= b for a, b in zip(counts, counts[1:])), counts
    assert counts[-1] < counts[0] / 2, counts
    # Even a threshold of 1.0 skips the unanimous votes.
    assert counts[0] < len(y)


def test_knn_gate_with_multistage_backend_reclusters_less():
    pytest.importorskip("spectralcluster")
    X, y = make_stream(TURNS, seed=5)
    full = run_method("multistage", X, {})
    gated = run_knn_gated(X, k=10, threshold=0.8, min_similarity=0.5, window=100,
                          backend="multistage")
    assert full.n_reclusters == len(y)
    assert gated.n_reclusters < len(y) / 3
    assert accuracy(y, gated.final) >= 0.98
    # On this data the gate costs no causal accuracy against B4.
    assert accuracy(y, gated.causal) >= accuracy(y, full.causal) - 0.02


def test_cheap_steps_keep_multistage_cache_bounded():
    pytest.importorskip("spectralcluster")
    from diar.knn_gated import MultiStageBackend
    U2 = 120
    X, _ = make_stream([(0, 150), (1, 150)], seed=6)
    backend = MultiStageBackend(L=20, U1=40, U2=U2)
    gated = KNNGatedClusterer(backend, k=5, threshold=0.8, min_similarity=0.5, window=100)
    for x in X:
        gated.step(x)
        assert backend.ms.cache.shape[0] <= U2
        assert len(backend.ms.previous_output) == backend.ms.num_embeddings
    assert len(gated.labels()) == len(X)
    assert gated.n_reclusters < len(X)


def test_naive_opens_new_cluster_below_threshold():
    c = NaiveOnlineClusterer(threshold=0.9)
    a = np.array([1.0, 0.0, 0.0])
    b = np.array([0.0, 1.0, 0.0])
    assert c.step(a) == 0
    assert c.step(a) == 0
    assert c.step(b) == 1
    assert c.step(a) == 0


def test_hungarian_match_keeps_previous_names():
    previous = np.array([5, 5, 7, 7])
    current = np.array([0, 0, 1, 1, 2])
    out = hungarian_match(current, previous)
    assert list(out[:4]) == [5, 5, 7, 7]
    assert out[4] == 8
    out = hungarian_match(current, previous, next_label=20)
    assert out[4] == 20
