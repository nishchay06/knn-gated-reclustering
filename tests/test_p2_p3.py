"""Tests of the optional P2 and P3 on synthetic embeddings.

P2 (``CentroidGatedClusterer``) uses the vote gate of P1. Its cheap path is
the nearest-centroid update of B3, and its expensive path is a full backend
step (B4 in the run). P3 (``CentroidThresholdGatedClusterer``) is an
ablation of P1: a plain nearest-centroid similarity gate instead of the kNN
vote. Both are off in the main run (``Settings.enable_p2`` and
``enable_p3`` are False); these tests also check that the default
configuration and the tags of the main run do not change.
"""

import dataclasses

import numpy as np
import pytest

from diar import experiment
from diar.cluster import run_method, run_streaming
from diar.knn_gated import (CentroidGatedClusterer, CentroidThresholdGatedClusterer,
                            KNNGatedClusterer, WindowBackend, ahc_labels)

from test_cluster import TURNS, accuracy, make_stream


def ahc_backend(history=None):
    return WindowBackend(lambda Y: ahc_labels(Y, 0.6), history=history)


P2_AHC = {"backend": "ahc", "ahc_threshold": 0.6, "k": 5, "threshold": 0.8,
          "min_similarity": 0.5, "window": 100, "centroid_threshold": 0.5}
P2_MS = {"backend": "multistage", "k": 10, "threshold": 0.8, "min_similarity": 0.5,
         "window": 100, "centroid_threshold": 0.5}


@pytest.mark.parametrize("params", [P2_AHC, P2_MS], ids=["ahc", "multistage"])
def test_p2_recovers_well_separated_speakers(params):
    if params["backend"] == "multistage":
        pytest.importorskip("spectralcluster")
    X, y = make_stream(TURNS, seed=1)
    res = run_method("centroid_gated", X, params)
    assert len(res.final) == len(y) and len(res.causal) == len(y)
    assert len(np.unique(res.final)) == 4
    assert accuracy(y, res.final) >= 0.98
    assert accuracy(y, res.causal) >= 0.8
    assert res.n_reclusters < len(y) / 3
    assert "n_new_speaker_escalations" in res.extra


def test_p2_reclusters_less_than_b4():
    pytest.importorskip("spectralcluster")
    X, y = make_stream(TURNS, seed=5)
    full = run_method("multistage", X, {})
    p2 = run_method("centroid_gated", X, P2_MS)
    assert full.n_reclusters == len(y)
    assert p2.n_reclusters < len(y) / 3
    assert accuracy(y, p2.causal) >= accuracy(y, full.causal) - 0.02


def test_p2_centroids_follow_the_labels_after_each_step():
    """The running centroids always equal the means of the current labels.

    A window backend with a short history re-clusters and renames labels,
    so this also checks the update after a re-cluster.
    """
    turns = [(i % 3, 8) for i in range(25)]
    X, _ = make_stream(turns, noise=0.15, seed=7)
    gated = CentroidGatedClusterer(ahc_backend(history=60), centroid_threshold=0.4, k=5,
                                   threshold=0.7, min_similarity=0.3, window=80)
    for t, x in enumerate(X):
        gated.step(x)
        labels = gated.labels()
        assert len(labels) == t + 1
        expected = {}
        for lab in np.unique(labels):
            m = X[: t + 1][labels == lab].sum(axis=0)
            expected[int(lab)] = m / np.linalg.norm(m)
        got = gated.centroids()
        assert set(map(int, got)) == set(expected)
        for lab, c in got.items():
            assert np.allclose(c, expected[int(lab)], atol=1e-8)
    assert 0 < gated.n_reclusters < len(X)


def test_p2_cheap_path_uses_the_nearest_centroid_not_the_vote():
    """Gate accepts; the vote says 0, but the nearest centroid is 1: P2 emits 1."""
    gated = CentroidGatedClusterer(ahc_backend(), centroid_threshold=0.5, k=1)
    gated._sums = {0: np.array([1.0, 0.0]), 1: np.array([0.0, 3.0])}
    x = np.array([0.1, 1.0]) / np.linalg.norm([0.1, 1.0])
    assert gated.cheap_label(x, vote_label=0) == 1
    # No centroid is similar enough: B3 would open a new speaker, so P2 re-clusters.
    y = np.array([-1.0, -1.0]) / np.sqrt(2)
    assert gated.cheap_label(y, vote_label=0) is None
    assert gated.n_new_speaker_escalations == 1
    # P1 emits the vote winner.
    p1 = KNNGatedClusterer(ahc_backend(), k=1)
    assert p1.cheap_label(x, vote_label=0) == 0


def test_p2_sends_a_new_speaker_to_the_backend():
    """With the similarity test of the gate off, the centroid test still catches a new speaker."""
    X, y = make_stream([(0, 40), (1, 40)], noise=0.05, seed=8)
    gated = CentroidGatedClusterer(ahc_backend(), centroid_threshold=0.6, k=5,
                                   threshold=0.5, min_similarity=-1.0, window=100)
    res = run_streaming(gated, X)
    assert gated.n_new_speaker_escalations >= 1
    assert len(np.unique(res.final)) == 2
    assert accuracy(y, res.final) == 1.0


# ---------------------------------------------------------------------------
# P3: the ablation without the kNN vote
# ---------------------------------------------------------------------------

P3_AHC = {"backend": "ahc", "ahc_threshold": 0.6, "threshold": 0.7}
P3_MS = {"backend": "multistage", "threshold": 0.7}


@pytest.mark.parametrize("params", [P3_AHC, P3_MS], ids=["ahc", "multistage"])
def test_p3_recovers_well_separated_speakers(params):
    if params["backend"] == "multistage":
        pytest.importorskip("spectralcluster")
    X, y = make_stream(TURNS, seed=1)
    res = run_method("centroid_threshold_gated", X, params)
    assert len(np.unique(res.final)) == 4
    assert accuracy(y, res.final) >= 0.98
    assert accuracy(y, res.causal) >= 0.8
    assert res.n_reclusters < len(y) / 3
    assert "mean_centroid_similarity" in res.extra and "mean_vote_confidence" not in res.extra


def test_p3_gate_is_the_nearest_centroid_similarity():
    """A higher gate gives more re-clusters; a gate above every similarity re-clusters always."""
    turns = [(i % 3, 6) for i in range(30)]
    X, y = make_stream(turns, noise=0.13, seed=4)
    counts = []
    for thr in (0.3, 0.6, 0.8, 1.01):
        gated = CentroidThresholdGatedClusterer(ahc_backend(history=200), threshold=thr)
        res = run_streaming(gated, X)
        counts.append(res.n_reclusters)
        assert gated.mem_n == 0          # no kNN memory
    assert counts[0] < counts[2] and counts[-1] == len(y), counts


def test_p3_cheap_step_emits_the_nearest_centroid():
    gated = CentroidThresholdGatedClusterer(ahc_backend(), threshold=0.5)
    gated._sums = {4: np.array([1.0, 0.0]), 9: np.array([0.0, 2.0])}
    x = np.array([0.2, 1.0]) / np.linalg.norm([0.2, 1.0])
    label, conf, sim = gated.vote(x)
    assert label == 9 and conf == sim and sim > 0.9
    assert gated.cheap_label(x, label) == 9


def test_p3_centroids_follow_the_labels():
    turns = [(i % 3, 8) for i in range(20)]
    X, _ = make_stream(turns, noise=0.15, seed=9)
    gated = CentroidThresholdGatedClusterer(ahc_backend(history=50), threshold=0.6)
    for t, x in enumerate(X):
        gated.step(x)
        labels = gated.labels()
        for lab, c in gated.centroids().items():
            m = X[: t + 1][labels == lab].sum(axis=0)
            assert np.allclose(c, m / np.linalg.norm(m), atol=1e-8)


# ---------------------------------------------------------------------------
# Configuration: P2 and P3 are off by default, and the main run does not change
# ---------------------------------------------------------------------------

B4_RATIO = {"L": 50, "U1": 100, "U2": 600, "deflicker": "emitted", "fallback_threshold": 0.35,
            "eigengap": "ratio"}
CHOSEN = {"B1": {"params": {"threshold": 0.35}}, "B3": {"params": {"threshold": 0.75}},
          "B4": {"params": B4_RATIO}}


def up(method):
    return "_up" + experiment.upstream_stamp(CHOSEN, method)


def settings(**kw):
    return experiment.Settings(root="/nonexistent", refs_root="/nonexistent",
                               dscore_dir="/nonexistent", **kw)


def test_p2_is_off_by_default_and_main_tags_do_not_change():
    s = settings()
    assert s.enable_p2 is False and s.enable_p3 is False and s.extras_only is False
    offline, streaming = experiment.main_configs(s, CHOSEN)
    tags = [experiment.make_tag(m, p) for m, _, p in offline + streaming]
    assert not any(t.startswith(("P2", "P3")) for t in tags)
    # P2 and P3 do not change the tags of the main methods.
    on = settings(enable_p2=True, enable_p3=True)
    off2, st2 = experiment.main_configs(on, CHOSEN)
    assert tags == [experiment.make_tag(m, p) for m, _, p in off2 + st2]
    # Tags after the audit of full-v1 (B1 and B3 keep their full-v1 tags).
    assert "B1_thr0.35" in tags and "B3_thr0.75" in tags
    assert ("P1_thr0.6_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600_dfemitted_egratio" +
            up("P1")) in tags
    assert "B4_fb0.35_L50_U1100_U2600_dfemitted_egratio" in tags
    assert "B2_fb0.35_turntodiarize_egratio" in tags


def test_run_main_does_not_run_p2_or_p3_by_default(monkeypatch):
    calls = []
    monkeypatch.setattr(experiment, "_run_main_methods", lambda *a, **k: calls.append("main"))
    monkeypatch.setattr(experiment, "run_extra", lambda s, sel, m, *a, **k: calls.append(m))
    monkeypatch.setattr(experiment, "select_b4", lambda *a, **k: calls.append("select_b4"))
    monkeypatch.setattr(experiment, "run_b4_dev", lambda *a, **k: calls.append("b4_dev"))
    sel = {e: {d: CHOSEN for d in experiment.DATASETS} for e in ("resemblyzer", "ecapa")}
    assert experiment.run_main(settings(), sel) == {}
    assert calls == ["main"]
    calls.clear()
    experiment.run_main(settings(enable_p2=True), sel)
    assert calls == ["main", "P2"]
    calls.clear()
    experiment.run_main(settings(enable_p2=True, enable_p3=True, extras_only=True), sel)
    assert calls == ["b4_dev", "select_b4", "P2", "P3"]
    calls.clear()
    experiment.run_main(settings(extras_only=True), sel)   # nothing enabled: the main run
    assert calls == ["main"]


def test_p2_configs_use_the_b3_threshold_for_the_centroids():
    s = settings()
    configs = experiment.p2_configs(s, CHOSEN)
    assert len(configs) == len(s.p1_taus)
    for (m, kind, p), tau in zip(configs, s.p1_taus):
        assert (m, kind) == ("P2", "centroid_gated")
        assert p["centroid_threshold"] == 0.75 and p["threshold"] == tau
        assert p["min_similarity"] == 0.65 and p["fallback_threshold"] == 0.35
    assert experiment.make_tag(*configs[0][::2]) == (
        "P2_thr0_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600_c0.75_dfemitted_egratio" +
        up("P2"))
    assert experiment.p2_configs(settings(p2_taus=(0.5,)), CHOSEN)[0][2]["threshold"] == 0.5
    assert experiment.p2_configs(s, {}) == []


def test_run_p2_runs_test_only_for_the_dev_selected_threshold(monkeypatch):
    s = settings(embeddings=("ecapa",), datasets=("ami",), p2_taus=(0.4, 0.6, 0.8))
    monkeypatch.setattr(experiment, "cached_files",
                        lambda s, e, d, split: [f"{split}{i}" for i in range(3)])
    monkeypatch.setattr(experiment.data, "reference_files",
                        lambda refs, d, split: ({f"{split}{i}": "x.rttm" for i in range(3)}, {}))
    monkeypatch.setattr(experiment.data, "save_json", lambda *a: None)
    ran = []

    def fake_run_jobs(jobs, *a, **k):
        ran.append(list(jobs))
        return [], 0

    monkeypatch.setattr(experiment, "run_jobs", fake_run_jobs)
    dev_der = {0.4: 12.0, 0.6: 9.5, 0.8: 10.0}

    def fake_score(failures, log, root, dscore, refs, emb, ds, split, tag, output, collar,
                   files, *a):
        assert (split, output, collar) == ("dev", "causal", 0.25)
        tau = float(tag.split("_")[1][3:])
        return {"missing": [], "overall": {"DER": dev_der[tau]}}

    monkeypatch.setattr(experiment, "try_score_config", fake_score)
    sel = experiment.run_p2(s, {"ecapa": {"ami": CHOSEN}}, log=lambda *a: None)
    dev_jobs, test_jobs = ran
    assert {j["params"]["threshold"] for j in dev_jobs} == {0.4, 0.6, 0.8}
    assert {j["split"] for j in dev_jobs} == {"dev"}
    assert {j["params"]["threshold"] for j in test_jobs} == {0.6}
    assert {j["split"] for j in test_jobs} == {"test"} and len(test_jobs) == 3
    assert sel["ecapa"]["ami"]["threshold"] == 0.6
    assert sel["ecapa"]["ami"]["grid_edge"] is None


def test_p3_configs_use_margins_above_the_b3_threshold():
    s = settings()
    assert experiment.p3_grid(s, CHOSEN) == [0.75, 0.8, 0.85, 0.9, 0.95, 0.99]
    configs = experiment.p3_configs(s, CHOSEN)
    assert [p["threshold"] for _, _, p in configs] == [0.75, 0.8, 0.85, 0.9, 0.95, 0.99]
    m, kind, p = configs[0]
    assert (m, kind) == ("P3", "centroid_threshold_gated")
    assert p["fallback_threshold"] == 0.35 and "k" not in p and "min_similarity" not in p
    assert experiment.make_tag(m, p) == ("P3_thr0.75_fb0.35_RNone_L50_U1100_U2600_dfemitted_egratio"
                                         + up("P3"))
    assert experiment.p3_configs(s, {}) == []


def test_run_extra_for_p3_runs_test_only_for_the_dev_selected_gate(monkeypatch):
    s = settings(embeddings=("ecapa",), datasets=("voxconverse",), p3_margins=(0.0, 0.1, 0.2))
    monkeypatch.setattr(experiment, "cached_files",
                        lambda s, e, d, split: [f"{split}{i}" for i in range(2)])
    monkeypatch.setattr(experiment.data, "reference_files",
                        lambda refs, d, split: ({f"{split}{i}": "x.rttm" for i in range(2)}, {}))
    monkeypatch.setattr(experiment.data, "save_json", lambda *a: None)
    ran = []

    def fake_run_jobs(jobs, *a, **k):
        ran.append(list(jobs))
        return [], 0

    monkeypatch.setattr(experiment, "run_jobs", fake_run_jobs)
    dev_der = {0.75: 11.0, 0.85: 12.0, 0.95: 9.0}
    monkeypatch.setattr(experiment, "try_score_config",
                        lambda f, l, root, d, r, e, ds, split, tag, *a:
                        {"missing": [], "overall": {"DER": dev_der[float(tag.split("_")[1][3:])]}})
    sel = experiment.run_extra(s, {"ecapa": {"voxconverse": CHOSEN}}, "P3", log=lambda *a: None)
    assert {j["params"]["threshold"] for j in ran[0]} == {0.75, 0.85, 0.95}
    assert {j["params"]["threshold"] for j in ran[1]} == {0.95}
    assert sel["ecapa"]["voxconverse"]["threshold"] == 0.95
    assert sel["ecapa"]["voxconverse"]["grid_edge"] == "high"


def test_p3_low_margins_extend_the_grid_below_the_b3_threshold():
    s = settings()
    assert experiment.p3_grid(s, CHOSEN)[0] == 0.75   # default: no change
    low = dataclasses.replace(s, p3_low_margins=(-0.15, -0.1, -0.05))
    grid = experiment.p3_grid(low, CHOSEN)
    assert grid[:4] == [0.6, 0.65, 0.7, 0.75]
