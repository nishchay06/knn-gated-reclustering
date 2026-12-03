"""Tests of the B4 and B2 audit after the full run full-v1.

Findings (see docs/framing.md, "Audit of B4 and B2 after full-v1"):

1. Causal labels of B4 (and of the expensive P1 steps): the library deflicker
   matches each step to the corrected labels of the step before. Labels
   then drift: the causal output of full-v1 has more speakers than the final
   output (VoxConverse, Resemblyzer: 5.5 against 3.0 per file; AMI: 6.4
   against 2.9). The "emitted" deflicker matches each step to the labels
   that were already emitted.
2. The library deflicker can give one label to two speakers (a label
   collision), see ``test_library_deflicker_can_give_two_speakers_one_label``.
3. The eigen-gap "ratio" of the B4 main clusterer selects 2 speakers when the
   speakers form two groups. full-v1: B4 had 2 speakers in 96 (ECAPA) and
   114 (Resemblyzer) of 232 VoxConverse test files.
4. B2 with the ICASSP 2018 refinement gives about one speaker per file.

The data are synthetic (numpy only); the spectralcluster tests are skipped
without the package.
"""

import numpy as np
import pytest

from diar import experiment
from diar.cluster import MultiStageStreaming, run_method

SMALL = {"L": 20, "U1": 40, "U2": 120}   # small bounds: the same code paths, fast tests


def accuracy(true, pred):
    from scipy.optimize import linear_sum_assignment
    t_ids, p_ids = np.unique(true), np.unique(pred)
    c = np.array([[np.sum((pred == p) & (true == t)) for t in t_ids] for p in p_ids])
    r, k = linear_sum_assignment(c, maximize=True)
    return c[r, k].sum() / len(true)


def stream(n_spk=4, n=400, dim=64, common=0.4, group=0.0, noise=1.5, rho=0.8, seed=0):
    """Speakers share a common direction (and optionally a group mean); AR(1) window noise."""
    rng = np.random.default_rng(seed)
    c = rng.normal(size=dim)
    c /= np.linalg.norm(c)
    g = rng.normal(size=(2, dim))
    g /= np.linalg.norm(g, axis=1, keepdims=True)
    means = rng.normal(size=(n_spk, dim))
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    means = means + group * g[np.arange(n_spk) % 2] + common * c
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    y, prev = [], -1
    while len(y) < n:
        s = int(rng.integers(n_spk))
        if s != prev:
            y += [s] * int(1 + rng.geometric(1 / 12))
            prev = s
    y = np.array(y[:n])
    X, e = np.zeros((n, dim)), rng.normal(size=dim)
    for t in range(n):
        e = rho * e + np.sqrt(1 - rho ** 2) * rng.normal(size=dim)
        X[t] = means[y[t]] + noise * e / np.sqrt(dim)
    return X / np.linalg.norm(X, axis=1, keepdims=True), y


def same_partition(a, b):
    pairs = set(zip(a.tolist(), b.tolist()))
    return len(pairs) == len(set(a.tolist())) == len(set(b.tolist()))


# ---------------------------------------------------------------------------
# 1 and 2: deflicker
# ---------------------------------------------------------------------------


def test_library_deflicker_can_give_two_speakers_one_label():
    pytest.importorskip("spectralcluster")
    from spectralcluster.multi_stage_clusterer import match_labels

    previous = np.array([0, 0, 2, 2])       # labels 0 and 2 after an earlier merge
    current = np.array([0, 0, 1, 1, 2])     # the new embedding starts a third cluster
    out = match_labels(current, previous)
    assert out[-1] == out[2] == 2           # collision: the new speaker gets the label 2


def test_emitted_deflicker_matches_new_ids_to_the_emitted_ids():
    """Same partitions, other names: the causal accuracy goes up, the final labels stay."""
    pytest.importorskip("spectralcluster")
    gains = []
    for seed in (0, 1, 2):
        X, y = stream(n_spk=4, n=400, seed=seed)
        old = run_method("multistage", X, {**SMALL, "fallback_threshold": 0.8,
                                           "deflicker": "library"})
        new = run_method("multistage", X, {**SMALL, "fallback_threshold": 0.8,
                                           "deflicker": "emitted"})
        assert same_partition(old.final, new.final)
        gains.append(accuracy(y, new.causal) - accuracy(y, old.causal))
    assert np.mean(gains) > 0.02 and min(gains) > -0.01


def test_emitted_deflicker_never_reuses_a_label_for_a_new_cluster():
    pytest.importorskip("spectralcluster")
    X, _ = stream(n_spk=4, n=300, seed=3)
    ms = MultiStageStreaming(**SMALL, fallback_threshold=0.8, deflicker="emitted")
    seen = set()
    for x in X:
        next_before = ms._next_id
        new = int(ms.full_step(x)[-1])
        # A label that was not emitted before is a label that was never used.
        assert new in seen or new >= next_before
        seen.add(new)
    assert len(ms._emitted) == len(X)
    assert len(seen) > 1


def test_p1_cheap_steps_are_part_of_the_emitted_history():
    pytest.importorskip("spectralcluster")
    from diar.knn_gated import KNNGatedClusterer, MultiStageBackend

    X, _ = stream(n_spk=3, n=200, seed=4)
    backend = MultiStageBackend(**SMALL, fallback_threshold=0.8, deflicker="emitted")
    gated = KNNGatedClusterer(backend, k=5, threshold=0.5, min_similarity=0.2, window=100)
    causal = [gated.step(x) for x in X]
    assert gated.n_reclusters < len(X)
    assert backend.inner._emitted == causal


def test_unknown_deflicker_mode_is_rejected():
    pytest.importorskip("spectralcluster")
    with pytest.raises(ValueError):
        MultiStageStreaming(deflicker="hungarian")


# ---------------------------------------------------------------------------
# 3: eigen-gap type
# ---------------------------------------------------------------------------


def grouped_stream(n_spk, n=1200, dim=192, common=0.9, group=1.2, noise=1.3, rho=0.8, seed=0):
    """Speakers in two groups (for example by gender): a group mean on top of the speaker mean."""
    rng = np.random.default_rng(seed)
    c = rng.normal(size=dim)
    c /= np.linalg.norm(c)
    g = rng.normal(size=(2, dim))
    g /= np.linalg.norm(g, axis=1, keepdims=True)
    means = rng.normal(size=(n_spk, dim))
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    means = means + group * g[np.arange(n_spk) % 2] + common * c
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    w = 1.0 / np.arange(1, n_spk + 1)
    w /= w.sum()
    y, prev = [], -1
    while len(y) < n:
        s = rng.choice(n_spk, p=w)
        if s == prev:
            continue
        y += [s] * (1 + rng.geometric(1.0 / 12))
        prev = s
    y = np.array(y[:n])
    X, e = np.zeros((n, dim)), rng.normal(size=dim)
    for t in range(n):
        e = rho * e + np.sqrt(1 - rho ** 2) * rng.normal(size=dim)
        X[t] = means[y[t]] + noise * e / np.sqrt(dim)
    return X / np.linalg.norm(X, axis=1, keepdims=True), y


def test_ratio_eigengap_merges_two_groups_of_speakers():
    """The full-v1 symptom (B4: 2 speakers in about half of the files) on synthetic data.

    "ndiff" recovers the speaker count here. It does not in every regime
    (and not after the dynamic compression of B4), so B4 selects the
    eigen-gap type on dev.
    """
    pytest.importorskip("spectralcluster")
    for seed, n_spk in ((0, 6), (1, 4)):
        X, y = grouped_stream(n_spk, seed=seed)
        b1 = run_method("ahc", X, {"threshold": 0.7}).final
        ratio = run_method("spectral", X, {"fallback_threshold": 0.7, "style": "turntodiarize",
                                           "eigengap": "ratio"}).final
        ndiff = run_method("spectral", X, {"fallback_threshold": 0.7, "style": "turntodiarize",
                                           "eigengap": "ndiff"}).final
        assert accuracy(y, b1) > 0.9                      # the speakers are separable
        assert len(np.unique(ratio)) == 2 and accuracy(y, ratio) < 0.75
        assert len(np.unique(ndiff)) == n_spk and accuracy(y, ndiff) > 0.95


# ---------------------------------------------------------------------------
# 4: B2
# ---------------------------------------------------------------------------


def test_b2_icassp2018_style_gives_one_speaker_and_turntodiarize_style_does_not():
    pytest.importorskip("spectralcluster")
    X, y = stream(n_spk=4, n=500, seed=5)
    old = run_method("spectral", X, {"fallback_threshold": 0.8, "p_percentile": 0.95})
    new = run_method("spectral", X, {"fallback_threshold": 0.8, "style": "turntodiarize",
                                     "eigengap": "ndiff"})
    assert len(np.unique(old.final)) <= 2
    assert len(np.unique(new.final)) == 4 and accuracy(y, new.final) > 0.95


# ---------------------------------------------------------------------------
# Experiment: tags, grids, test runs, scoring
# ---------------------------------------------------------------------------


CHOSEN = {"B1": {"params": {"threshold": 0.35}}, "B3": {"params": {"threshold": 0.7}}}


def settings(**kw):
    return experiment.Settings(root="r", refs_root="r", dscore_dir="d", **kw)


def test_b1_b3_tags_are_unchanged_and_b2_b4_p1_tags_are_new():
    chosen = {**CHOSEN, "B4": {"params": {"L": 50, "U1": 100, "U2": 600, "deflicker": "emitted",
                                          "fallback_threshold": 0.35, "eigengap": "ratio"}}}
    offline, streaming = experiment.main_configs(settings(), chosen)
    tags = {experiment.make_tag(m, p) for m, _, p in offline + streaming}
    assert {"B1_thr0.35", "B3_thr0.7"} <= tags                 # full-v1 cache entries stay valid
    full_v1 = {"B2_fb0.35_p0.95", "B4_fb0.35_L50_U1100_U2600",
               "P1_thr0.5_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600"}
    assert not tags & full_v1
    assert "B4_fb0.35_L50_U1100_U2600_dfemitted_egratio" in tags
    assert "B2_fb0.35_turntodiarize_egratio" in tags


def test_b4_runs_one_configuration_per_eigengap_and_p1_uses_the_selected_one():
    chosen = {**CHOSEN, "B4": {"params": {"L": 50, "U1": 100, "U2": 600, "deflicker": "emitted",
                                          "fallback_threshold": 0.35, "eigengap": "ndiff"}}}
    assert [c[2]["eigengap"] for c in experiment.b4_configs(settings(), chosen)] == ["ratio",
                                                                                      "ndiff"]
    offline, streaming = experiment.main_configs(settings(), chosen)
    assert {c[2]["eigengap"] for c in streaming} == {"ndiff"}
    assert [c for c in offline if c[0] == "B2"][0][2]["eigengap"] == "ndiff"
    p3 = experiment.p3_configs(settings(), chosen)
    assert all(c[2]["eigengap"] == "ndiff" for c in p3)


def test_p1_grid_reaches_below_0_3():
    taus = settings().p1_taus
    assert min(taus) == 0.0 and 0.15 in taus and 0.3 in taus


def test_p1_runs_on_test_only_with_the_dev_selected_threshold(monkeypatch):
    s = settings(embeddings=("e",), datasets=("voxconverse",))
    stages = {}
    monkeypatch.setattr(experiment, "cached_files", lambda *a: ["f1"])
    monkeypatch.setattr(experiment.data, "reference_files", lambda *a: ({"f1": "ref"}, {}))
    monkeypatch.setattr(experiment.data, "save_json", lambda *a: None)

    def fake_stage(name, jobs, *a):
        stages[name] = sorted({j["tag"] for j in jobs})

    def fake_score(failures, log, root, dscore, refs, emb, ds, split, tag, output, collar,
                   files, *a):
        if tag.startswith("B4"):
            der = 10.0 if "egndiff" in tag else 20.0
        else:
            der = 5.0 if tag.startswith("P1_thr0.4_") else 9.0
        return {"missing": [], "overall": {"DER": der}}

    monkeypatch.setattr(experiment, "_run_stage", fake_stage)
    monkeypatch.setattr(experiment, "try_score_config", fake_score)
    selection = {"e": {"voxconverse": dict(CHOSEN)}}
    experiment.run_main(s, selection, log=lambda *a: None)
    assert len(stages["B4 dev subset"]) == 2
    assert all("egndiff" in t for t in stages["P1 dev subset"])
    assert len(stages["P1 dev subset"]) == len(s.p1_taus)
    test_p1 = [t for t in stages["streaming test"] if t.startswith("P1")]
    up = experiment.upstream_stamp(selection["e"]["voxconverse"], "P1")
    assert test_p1 == [
        "P1_thr0.4_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600_dfemitted_egndiff_up" + up]
    assert [t for t in stages["streaming test"] if t.startswith("B4")] == [
        "B4_fb0.35_L50_U1100_U2600_dfemitted_egndiff"]
    assert selection["e"]["voxconverse"]["B4"]["params"]["eigengap"] == "ndiff"


def test_score_all_skips_configurations_of_other_settings(tmp_path, monkeypatch):
    s = experiment.Settings(root=str(tmp_path), refs_root="r", dscore_dir="d",
                            embeddings=("ecapa",), datasets=("voxconverse",), n_workers=1)
    for tag in ("B1_thr0.35", "B4_fb0.35_L50_U1100_U2600",
                "B4_fb0.35_L50_U1100_U2600_dfemitted_egratio"):
        d = tmp_path / "sys" / "ecapa" / "voxconverse_test" / tag / "stats"
        d.mkdir(parents=True)
        (d / "f1.json").write_text("{}")
    scored = []
    monkeypatch.setattr(experiment, "try_score_config",
                        lambda failures, log, root, dscore, refs, emb, ds, split, tag, *a:
                        scored.append(tag) or {"tag": tag})
    experiment.score_all(s, log=lambda *a: None,
                         selection={"ecapa": {"voxconverse": dict(CHOSEN)}})
    assert sorted(set(scored)) == ["B1_thr0.35", "B4_fb0.35_L50_U1100_U2600_dfemitted_egratio"]
    scored.clear()
    experiment.score_all(s, log=lambda *a: None)          # no selection: everything
    assert len(set(scored)) == 3


# ---------------------------------------------------------------------------
# tools/synthetic_deflicker_audit.py (the table of docs/framing.md, 4.1)
# ---------------------------------------------------------------------------


def _audit_tool():
    import importlib
    import os
    import sys
    tools = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    return importlib.import_module("synthetic_deflicker_audit")


def test_audit_stream_generator_is_the_stream_of_these_tests():
    audit = _audit_tool()
    for seed, n_spk in ((0, 3), (5, 8)):
        Xa, ya = audit.make_stream(n_spk=n_spk, n=200, seed=seed)
        Xb, yb = stream(n_spk=n_spk, n=200, seed=seed)
        assert np.array_equal(ya, yb) and np.allclose(Xa, Xb)


def test_synthetic_deflicker_audit_runs_on_small_streams():
    pytest.importorskip("spectralcluster")
    audit = _audit_tool()
    res, text = audit.main(n_streams=2, n_steps=120, hard_steps=150, bounds=SMALL, workers=1)
    assert res["speakers"] == [3, 4]
    assert res["same_final_partition"]
    for m in audit.B4_MODES:
        assert 0 < res["b4"][m]["causal"] <= 100
        # The deflicker only renames clusters: the final accuracy is the same.
        assert res["b4"][m]["final"] == pytest.approx(res["b4"]["library"]["final"])
    assert res["b4"]["emitted"]["causal"] >= res["b4"]["library"]["causal"]
    assert set(res["hard"]) == {"library", "emitted", "oracle"}
    assert "| per-step oracle |" in text and "Harder regime (150 steps" in text
