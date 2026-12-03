"""Tests of the v3 experiments (docs/framing.md, section 8) on synthetic data.

* E1: P4 (the P1 gate in front of window AHC), B5 (window AHC at every step)
  and the matching of ``WindowBackend`` to the emitted labels.
* E2: the derived embedding sets (hop factor 4 and 8) and their labels.
* E3: P5 (one full step on every n-th embedding) and its period.
* E5: label changes and spurious label changes of a causal output.
* The v3 stages of ``experiment.run_v3``, their order and their tags.
"""

import os

import numpy as np
import pytest

from diar import experiment, pipeline
from diar.cluster import ahc_labels, run_method, run_streaming
from diar.embed import load_embeddings, save_embeddings
from diar.knn_gated import FullStepStreaming, KNNGatedClusterer, WindowBackend
from diar.score import (dominant_speakers, label_stability, labels_to_segments, read_rttm,
                        write_rttm)

from test_cluster import TURNS, accuracy, make_stream


# ---------------------------------------------------------------------------
# E1: WindowBackend, P4 and B5
# ---------------------------------------------------------------------------


def scripted(*calls):
    """An offline clusterer that returns the given label lists, one per call."""
    it = iter(calls)
    return lambda Y: np.asarray(next(it))[:len(Y)]


def run_backend(backend, n):
    return [int(backend.full_step(np.ones(2))[-1]) for _ in range(n)]


def test_window_backend_matches_the_emitted_labels():
    """A cluster that splits and merges again keeps the label that was emitted for it."""
    calls = ([0], [0, 1], [0, 0, 0], [0, 1, 0, 1])
    emitted = run_backend(WindowBackend(scripted(*calls)), 4)
    # Step 4: item 1 (emitted label 1) and item 3 form a cluster again: label 1.
    assert emitted == [0, 1, 0, 1]
    # Matched to the corrected labels of the step before (all 0), the cluster gets a
    # new label 2: the behaviour before the fix, now match="previous".
    previous = run_backend(WindowBackend(scripted(*calls), match="previous"), 4)
    assert previous == [0, 1, 0, 2]
    with pytest.raises(ValueError):
        WindowBackend(scripted(), match="other")


def test_window_backend_gives_never_used_labels_to_new_clusters():
    """A label that left the window is not given to a new cluster."""
    calls = ([0], [0, 1], [0, 0], [0, 1])          # history 2: the window drops item 0
    backend = WindowBackend(scripted(*calls), history=2)
    assert run_backend(backend, 4) == [0, 1, 1, 2]
    assert list(backend._labels) == [0, 1, 1, 2]


def test_b5_reclusters_at_every_step_and_finds_the_speakers():
    X, y = make_stream(TURNS, seed=1)
    res = run_method("window_ahc", X, {"ahc_threshold": 0.5, "history": 600})
    assert res.n_reclusters == len(y)
    assert accuracy(y, res.final) >= 0.98 and accuracy(y, res.causal) >= 0.95
    # B5 is the back end of P4 at every step.
    be = WindowBackend(lambda Y: ahc_labels(Y, 0.5), history=600)
    again = run_streaming(FullStepStreaming(be), X)
    assert np.array_equal(again.causal, res.causal)


def test_p4_gates_the_window_ahc_and_keeps_its_accuracy():
    X, y = make_stream(TURNS, seed=2)
    p4 = {"backend": "ahc", "ahc_threshold": 0.5, "history": 600, "k": 10, "threshold": 0.5,
          "min_similarity": 0.5, "window": 600, "max_skip": None, "upstream": "abcd1234"}
    gated = run_method("knn_gated", X, p4)
    full = run_method("window_ahc", X, {"ahc_threshold": 0.5, "history": 600})
    assert gated.n_reclusters < len(y) / 3
    assert accuracy(y, gated.causal) >= accuracy(y, full.causal) - 0.02


def test_p4_b5_p5_tags_and_upstream():
    s = experiment.Settings(root="r", refs_root="r", dscore_dir="d")
    b4 = {"L": 50, "U1": 100, "U2": 600, "deflicker": "emitted", "fallback_threshold": 0.35,
          "eigengap": "ratio"}
    chosen = {"B1": {"tag": "B1_thr0.35", "params": {"threshold": 0.35}},
              "B3": {"tag": "B3_thr0.7", "params": {"threshold": 0.7}},
              "B4": {"tag": "B4_fb0.35_L50_U1100_U2600_dfemitted_egratio", "params": b4}}
    # The P1 tag of full-v2 (VoxConverse, Resemblyzer) does not change.
    p1 = [experiment.make_tag(m, p) for m, _, p in experiment.p1_configs(s, chosen)]
    assert ("P1_thr0.4_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600_dfemitted_egratio"
            "_up795b29de") in p1
    p4 = [experiment.make_tag(m, p) for m, _, p in experiment.p4_configs(s, chosen)]
    assert len(p4) == len(experiment.DEFAULT_P1_TAUS)
    assert p4[3].startswith("P4_thr0.4_sim0.65_RNone_W600_k10_ahc0.35_H600_up")
    assert experiment.make_tag(*experiment.b5_config(s, chosen)[::2]) == "B5_ahc0.35_H600"
    p5 = experiment.make_tag(*experiment.p5_config(s, chosen, 7)[::2])
    assert p5.startswith("P5_fb0.35_W600_k10_L50_U1100_U2600_dfemitted_egratio_n7_up")
    # P4 depends on B1 only; P5 on B1 and B4.
    other_b4 = {**chosen, "B4": {"params": {**b4, "eigengap": "ndiff"}}}
    assert experiment.p4_configs(s, chosen)[0] == experiment.p4_configs(s, other_b4)[0]
    assert experiment.p5_config(s, chosen, 7) != experiment.p5_config(s, other_b4, 7)


# ---------------------------------------------------------------------------
# E3: P5
# ---------------------------------------------------------------------------


class CountingBackend(WindowBackend):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.full_at = []

    def full_step(self, x):
        self.full_at.append(len(self.X))
        return super().full_step(x)


@pytest.mark.parametrize("period", [1, 3, 8])
def test_p5_runs_a_full_step_on_every_nth_embedding(period):
    X, _ = make_stream(TURNS, seed=3)
    k = 10
    be = CountingBackend(lambda Y: ahc_labels(Y, 0.5), history=600)
    gated = KNNGatedClusterer(be, k=k, threshold=0.0, min_similarity=-np.inf, window=600,
                              max_skip=period - 1)
    res = run_streaming(gated, X)
    # The first k steps have no vote (memory < k), then one full step every period steps.
    want = list(range(k)) + list(range(k - 1 + period, len(X), period))
    assert be.full_at == want and res.n_reclusters == len(want)


def test_p5_entry_point_and_period():
    X, y = make_stream(TURNS, seed=4)
    res = run_method("fixed_schedule", X, {"backend": "ahc", "ahc_threshold": 0.5,
                                           "history": 600, "k": 10, "window": 600,
                                           "period": 5, "upstream": "x"})
    assert res.n_reclusters == 10 + (len(y) - 10) // 5
    assert accuracy(y, res.causal) > 0.9
    assert experiment.p5_period(0.123) == 8 and experiment.p5_period(0.14) == 7
    assert experiment.p5_period(0.168) == 6 and experiment.p5_period(0.4) == 3
    assert experiment.p5_period(1.0) == 1 and experiment.p5_period(0.0) is None
    assert experiment.p5_period(None) is None
    with pytest.raises(ValueError):
        run_method("fixed_schedule", X, {"backend": "ahc", "period": 0})


def test_p5_with_the_multistage_backend():
    pytest.importorskip("spectralcluster")
    X, _ = make_stream(TURNS, seed=5)
    res = run_method("fixed_schedule", X, {"L": 20, "U1": 40, "U2": 120, "k": 10,
                                           "window": 100, "period": 4})
    assert res.n_reclusters < len(X) / 2


# ---------------------------------------------------------------------------
# E2: derived embedding sets
# ---------------------------------------------------------------------------


def write_case(tmp, fid="f0", duration=60.0, dim=16, seed=0, same_in_cell=None):
    """A reference with pauses (short and long) and base embeddings with a 0.4 s hop.

    With ``same_in_cell=f``, all base embeddings of one cell of f hops have the
    same vector (one random speaker per cell), so that labels are constant over
    each group of the derived set.
    """
    rng = np.random.default_rng(seed)
    turns, t = [], 0.3
    while t < duration - 2:
        d = rng.uniform(1.0, 5.0)
        turns.append((t, min(t + d, duration), int(rng.integers(3))))
        t += d + rng.choice([0.0, 0.15, 0.5, 2.5])
    ref = os.path.join(tmp, "refs", "voxconverse", "test", fid + ".rttm")
    write_rttm(ref, fid, turns)
    centers = 0.8 + 0.4 * np.arange(int((duration - 1.6) / 0.4))
    means = rng.normal(size=(3, dim))
    if same_in_cell:
        spk = rng.integers(3, size=len(centers) // same_in_cell + 1)
        emb = means[spk[np.arange(len(centers)) // same_in_cell]]
    else:
        emb = rng.normal(size=(len(centers), dim))
    emb = emb / np.linalg.norm(emb, axis=1, keepdims=True)
    root = os.path.join(tmp, "cache")
    save_embeddings(pipeline.emb_path(root, "resemblyzer", "voxconverse", "test", fid), emb,
                    centers, duration_s=duration, wall_s=0.1, window_s=1.6, hop_s=0.4)
    return root, os.path.join(tmp, "refs"), ref


def test_derived_file_groups_vad_kept_embeddings_on_the_base_grid(tmp_path):
    root, refs, ref = write_case(str(tmp_path))
    src = pipeline.emb_path(root, "resemblyzer", "voxconverse", "test", "f0")
    dst = pipeline.emb_path(root, "resemblyzer_h4", "voxconverse", "test", "f0")
    n = pipeline.derive_file(src, dst, ref, 4)
    base, d = load_embeddings(src), load_embeddings(dst)
    regions = pipeline.speech_regions(read_rttm(ref))
    keep = np.flatnonzero(pipeline.select_in_regions(base["centers"], regions))
    cells = np.unique(keep // 4)
    assert n == len(cells) == len(d["emb"]) == len(d["centers"])
    assert np.array_equal(d["member_centers"], base["centers"][keep])
    for j, c in enumerate(cells):
        members = keep[keep // 4 == c]
        mean = base["emb"][members].mean(axis=0)
        assert np.allclose(d["emb"][j], mean / np.linalg.norm(mean), atol=1e-6)
        assert d["centers"][j] == pytest.approx(
            (base["centers"][members[0]] + base["centers"][members[-1]]) / 2)
        assert members[-1] - members[0] < 4          # never more than f hops apart
    assert float(d["hop_s"]) == pytest.approx(1.6) and int(d["hop_factor"]) == 4
    # Fewer steps than the base set: about 1/4, plus the partial groups at region edges.
    assert len(keep) / 4 <= n < len(keep) / 2
    assert pipeline.parse_embedding("resemblyzer_h4") == ("resemblyzer", 4)
    assert pipeline.parse_embedding("ecapa") == ("ecapa", 1)
    assert pipeline.derived_name("ecapa", 8) == "ecapa_h8"


@pytest.mark.parametrize("factor", [4, 8])
@pytest.mark.parametrize("kind,params", [("ahc", {"threshold": 0.5}),
                                         ("naive", {"threshold": 0.5})])
def test_derived_set_scores_the_same_as_the_base_set_for_constant_labels(tmp_path, factor,
                                                                          kind, params):
    """Labels constant over each group: the base and the derived set give the same RTTMs."""
    root, refs, ref = write_case(str(tmp_path), same_in_cell=factor)
    pipeline.derive_split(root, refs, "resemblyzer", factor, "voxconverse", "test",
                          log=lambda *a: None)
    out = {}
    for emb in ("resemblyzer", pipeline.derived_name("resemblyzer", factor)):
        job = {"root": root, "embedding": emb, "dataset": "voxconverse", "split": "test",
               "file_id": "f0", "tag": "T", "method": "B", "kind": kind, "params": params,
               "ref_rttm": ref, "max_seconds": None, "merge_gap": 0.0}
        out[emb] = pipeline.cluster_job(job)
    base, derived = out["resemblyzer"], out[pipeline.derived_name("resemblyzer", factor)]
    assert derived["n_embeddings"] < base["n_embeddings"] / (factor / 2)
    outputs = ["final"] + (["causal"] if kind == "naive" else [])
    for output in outputs:
        texts = [open(os.path.join(pipeline.sys_dir(root, e, "voxconverse", "test", "T"),
                                   output, "f0.rttm")).read() for e in out]
        assert texts[0] == texts[1] and texts[0]
        # The same RTTM gives the same DER; check with a frame-level DER.
        ders = [frame_der(ref, os.path.join(pipeline.sys_dir(root, e, "voxconverse", "test",
                                                             "T"), output, "f0.rttm"))
                for e in out]
        assert ders[0] == ders[1]


def frame_der(ref_path, sys_path, step=0.01):
    """Frame error rate with the best one-to-one speaker mapping (no collar, no overlap)."""
    from scipy.optimize import linear_sum_assignment
    ref, sys_ = read_rttm(ref_path), read_rttm(sys_path)
    end = max(s + d for _, s, d, _ in ref + sys_)
    t = np.arange(0, end, step) + step / 2

    def frames(turns):
        names = sorted({spk for *_, spk in turns})
        lab = np.full(len(t), -1)
        for _, s, d, spk in turns:
            lab[(t >= s) & (t < s + d)] = names.index(spk)
        return lab, len(names)

    r, nr = frames(ref)
    h, nh = frames(sys_)
    c = np.zeros((nh, nr))
    for i in range(nh):
        for j in range(nr):
            c[i, j] = np.sum((h == i) & (r == j))
    rows, cols = linear_sum_assignment(c, maximize=True)
    speech = np.sum(r >= 0)
    return float(100.0 * (speech - c[rows, cols].sum()) / speech)


def test_derived_labels_cover_the_span_of_each_group(tmp_path):
    """Each derived embedding labels the frames of its members (not a nearest-centre guess)."""
    root, refs, ref = write_case(str(tmp_path), seed=3)
    pipeline.derive_split(root, refs, "resemblyzer", 8, "voxconverse", "test",
                          log=lambda *a: None)
    d = load_embeddings(pipeline.emb_path(root, "resemblyzer_h8", "voxconverse", "test", "f0"))
    regions = pipeline.speech_regions(read_rttm(ref))
    X, centers, times, group = pipeline.vad_select(d, regions)
    assert len(X) == len(d["emb"]) and np.array_equal(times, d["member_centers"])
    labels = np.arange(len(X))                     # one label per derived embedding
    segs = labels_to_segments(times, pipeline.expand_labels(labels, group), regions)
    # Every frame has the label of the group of its nearest member (the base hop), not
    # the label of the nearest group centre.
    n_checked, n_differ = 0, 0
    for a, b, lab in segs:
        for t in np.arange(a + 0.005, b, 0.01):
            assert lab == group[np.argmin(np.abs(times - t))]
            n_checked += 1
            n_differ += lab != np.argmin(np.abs(d["centers"] - t))
    assert n_checked > 1000 and n_differ > 0


def test_count_embeddings_and_check_derived(tmp_path):
    root, refs, ref = write_case(str(tmp_path))
    s = experiment.Settings(root=root, refs_root=refs, dscore_dir="d",
                            embeddings=("resemblyzer", "resemblyzer_h4"),
                            datasets=("voxconverse",))
    os.makedirs(os.path.join(refs, "voxconverse", "dev"), exist_ok=True)
    with pytest.raises(experiment.PreflightError, match="derived embedding files are missing"):
        experiment.check_derived(s, log=lambda *a: None)
    pipeline.derive_split(root, refs, "resemblyzer", 4, "voxconverse", "test",
                          log=lambda *a: None)
    assert experiment.check_derived(s, log=lambda *a: None) == {"resemblyzer_h4": 1}
    assert experiment.count_embeddings(root) == 2
    assert experiment.count_embeddings(root, ["resemblyzer"]) == 1
    assert experiment.sweep_grid(s, "resemblyzer_h4") == experiment.DERIVED_SWEEPS["resemblyzer"]
    assert experiment.sweep_grid(s, "resemblyzer") == experiment.DEFAULT_SWEEPS["resemblyzer"]


# ---------------------------------------------------------------------------
# E5: label stability
# ---------------------------------------------------------------------------


def test_label_stability_known_values():
    labels = [0, 0, 1, 1, 0, 2, 2]
    dom = [5, 5, 5, 6, 6, 6, -1]
    st = label_stability(labels, dom, speech_s=120.0)
    # Changes at 1->2 (ref 5->5: spurious), 3->4 (6->6: spurious), 4->5 (6->6: spurious).
    assert st["n_label_changes"] == 3 and st["n_spurious_changes"] == 3
    assert st["speech_min"] == 2.0 and st["label_changes_per_min"] == 1.5
    st = label_stability([0, 1, 1, 2], [0, 1, 1, 1], 60.0)
    assert (st["n_label_changes"], st["n_spurious_changes"]) == (2, 1)


def test_dominant_speakers_by_overlap():
    turns = [(0.0, 1.0, "a"), (0.9, 3.0, "b"), (2.0, 2.5, "a")]
    dom = dominant_speakers(turns, np.array([0.0, 0.8, 2.0, 5.0]), np.array([0.4, 1.2, 2.4, 5.4]))
    assert list(dom) == [0, 1, 0, -1]     # "a" = 0, "b" = 1; at 2.0-2.4 a tie goes to "a"
    grouped = dominant_speakers(turns, np.array([0.0, 0.4, 2.6]), np.array([0.4, 0.8, 3.0]),
                                groups=[0, 0, 1], n_groups=2)
    assert list(grouped) == [0, 1]


@pytest.mark.parametrize("emb", ["resemblyzer", "resemblyzer_h4"])
def test_causal_stability_from_the_rttm_equals_the_direct_count(tmp_path, emb):
    root, refs, ref = write_case(str(tmp_path), seed=5)
    pipeline.derive_split(root, refs, "resemblyzer", 4, "voxconverse", "test",
                          log=lambda *a: None)
    job = {"root": root, "embedding": emb, "dataset": "voxconverse", "split": "test",
           "file_id": "f0", "tag": "B3_thr0.1", "method": "B3", "kind": "naive",
           "params": {"threshold": 0.1}, "ref_rttm": ref, "max_seconds": None}
    pipeline.cluster_job(job)
    d = load_embeddings(pipeline.emb_path(root, emb, "voxconverse", "test", "f0"))
    regions = pipeline.speech_regions(read_rttm(ref))
    X, _, times, group = pipeline.vad_select(d, regions)
    causal = run_method("naive", X, {"threshold": 0.1}).causal
    steps = pipeline.file_steps(root, emb, "voxconverse", "test", "f0", ref)
    assert steps["n_steps"] == len(X)
    rttm = os.path.join(pipeline.sys_dir(root, emb, "voxconverse", "test", "B3_thr0.1"),
                        "causal", "f0.rttm")
    got = pipeline.causal_stability(rttm, steps)
    turns = [(s, s + du, spk) for _, s, du, spk in read_rttm(ref)]
    hop = 0.4
    if group is None:
        dom = dominant_speakers(turns, times - hop / 2, times + hop / 2)
    else:
        dom = dominant_speakers(turns, times - hop / 2, times + hop / 2, groups=group,
                                n_groups=len(X))
    want = label_stability(causal, dom, sum(b - a for a, b in regions))
    assert got == want and got["n_label_changes"] > 0


def test_report_adds_e5_to_causal_test_rows(tmp_path):
    from diar import report
    root, refs, ref = write_case(str(tmp_path), seed=6)
    job = {"root": root, "embedding": "resemblyzer", "dataset": "voxconverse", "split": "test",
           "file_id": "f0", "tag": "B3_thr0.1", "method": "B3", "kind": "naive",
           "params": {"threshold": 0.1}, "ref_rttm": ref, "max_seconds": None}
    pipeline.cluster_job(job)
    score = {"embedding": "resemblyzer", "dataset": "voxconverse", "split": "test",
             "tag": "B3_thr0.1", "collar": 0.25, "files": ["f0"], "missing": [],
             "overall": {"DER": 10.0}, "per_file": {"f0": {"DER": 10.0}}}
    rows, per_file = report.build_rows([dict(score, output="causal"), dict(score, output="final")],
                                       root, refs)
    causal = [r for r in per_file if r["output"] == "causal"][0]
    final = [r for r in per_file if r["output"] == "final"][0]
    assert causal["n_label_changes"] > 0 and causal["spurious_changes_per_min"] is not None
    assert final["n_label_changes"] is None
    assert rows[0]["label_changes_per_min"] == pytest.approx(causal["label_changes_per_min"])
    # Without the reference root (an older call), the columns are empty.
    _, old = report.build_rows([dict(score, output="causal")], root)
    assert old[0]["n_label_changes"] is None


# ---------------------------------------------------------------------------
# run_v3: stages, order, selections and expected tags
# ---------------------------------------------------------------------------

B4P = {"L": 50, "U1": 100, "U2": 600, "deflicker": "emitted", "fallback_threshold": 0.35,
       "eigengap": "ratio"}


def v3_fixture(monkeypatch, scores=None):
    s = experiment.Settings(root="r", refs_root="r", dscore_dir="d", run_v3=True,
                            embeddings=("ecapa", "ecapa_h4", "ecapa_h8"),
                            datasets=("voxconverse",), p1_taus=(0.3, 0.6))
    monkeypatch.setattr(experiment, "cached_files", lambda *a: ["f1"])
    monkeypatch.setattr(experiment.data, "reference_files", lambda *a: ({"f1": "ref"}, {}))
    monkeypatch.setattr(experiment.data, "save_json", lambda *a: None)
    stages = []
    monkeypatch.setattr(experiment, "_run_stage",
                        lambda name, jobs, *a: stages.append((name, list(jobs))))
    monkeypatch.setattr(experiment, "run_jobs", lambda jobs, *a: (stages.append(
        ("run_jobs", list(jobs))), ([], 0))[1])
    monkeypatch.setattr(experiment, "dev_recluster_rate", lambda s, emb, ds, tag, files:
                        0.14 if emb == "ecapa" else 0.3)

    def score(failures, log, root, dscore, refs, emb, ds, split, tag, *a):
        der = (scores or {}).get(tag[:6], 10.0)
        if tag.startswith("B4") and "ndiff" in tag:
            der = 12.0
        return {"missing": [], "files": ["f1"], "overall": {"DER": der}}

    monkeypatch.setattr(experiment, "try_score_config", score)
    selection = {e: {"voxconverse": {"B1": {"tag": "B1_thr0.35", "params": {"threshold": 0.35}},
                                     "B3": {"tag": "B3_thr0.7", "params": {"threshold": 0.7}}}}
                 for e in s.embeddings}
    return s, selection, stages


def test_run_v3_runs_the_most_important_stages_first(monkeypatch):
    s, selection, stages = v3_fixture(monkeypatch, scores={"P1_thr": 9.0, "P4_thr": 8.0})
    logs = []
    out = experiment.run_main(s, selection, log=logs.append)
    names = [n for n, _ in stages]
    assert names == ["v3 derived: B4 dev subset", "v3 derived: P1 and P4 dev subset",
                     "v3 derived: offline test (B1, B3)",
                     "v3 derived: streaming test (B4, P1, P4, B5)", "v3 derived: P5 test",
                     "run_jobs", "run_jobs",                   # P3 dev subset and test
                     "v3 hop 1: B4 dev subset", "v3 hop 1: P4 and P1 dev subset",
                     "v3 hop 1: P4 and P5 test"]
    jobs = dict(stages)

    def methods(name, emb=None):
        return sorted({j["method"] for j in jobs[name] if emb is None or j["embedding"] == emb})

    assert methods("v3 derived: streaming test (B4, P1, P4, B5)") == ["B4", "B5", "P1", "P4"]
    assert {j["embedding"] for j in jobs["v3 derived: B4 dev subset"]} == {"ecapa_h4",
                                                                           "ecapa_h8"}
    assert methods("v3 hop 1: P4 and P5 test") == ["P4", "P5"]
    assert {j["embedding"] for j in jobs["v3 hop 1: P4 and P5 test"]} == {"ecapa"}
    all_methods = {j["method"] for _, js in stages for j in js}
    assert not all_methods & {"B2", "P2"}
    # B4 eigen-gap: ratio has the lower dev DER. P5 periods: round(1 / 0.3) = 3 for the
    # derived sets and round(1 / 0.14) = 7 at hop 1.
    for emb in s.embeddings:
        chosen = selection[emb]["voxconverse"]
        assert chosen["B4"]["params"]["eigengap"] == "ratio"
        assert chosen["P5"]["period"] == (7 if emb == "ecapa" else 3)
        assert chosen["P5"]["tag"].endswith(f"_n{chosen['P5']['period']}_up"
                                            + experiment.upstream_stamp(chosen, "P5"))
    p5_jobs = jobs["v3 derived: P5 test"]
    assert {j["params"]["period"] for j in p5_jobs} == {3}
    assert out["P5"]["ecapa"]["voxconverse"]["period"] == 7
    assert any(line.startswith("P5 period on voxconverse dev (ecapa_h4): n = round(1 / 0.3000)")
               for line in logs)
    assert any(line.startswith("P4 selected on voxconverse dev (ecapa_h8)") for line in logs)


def test_v3_expected_tags(monkeypatch):
    s, selection, _ = v3_fixture(monkeypatch)
    experiment.run_v3(s, selection, log=lambda *a: None)
    tags = experiment.expected_tags(s, selection)
    h4, h1 = tags[("ecapa_h4", "voxconverse")], tags[("ecapa", "voxconverse")]
    for prefix in ("B1_", "B3_", "B4_", "P1_", "P3_", "P4_", "P5_", "B5_"):
        assert any(t.startswith(prefix) for t in h4), prefix
    assert not any(t.startswith(("B2_", "P2_")) for t in h4)
    assert any(t.startswith("P4_") for t in h1) and any(t.startswith("P5_") for t in h1)
    assert not any(t.startswith("B5_") for t in h1)
    # Without run_v3 the hop-1 tags are those of full-v2.
    s2 = experiment.Settings(root="r", refs_root="r", dscore_dir="d", embeddings=("ecapa",),
                             datasets=("voxconverse",), p1_taus=(0.3, 0.6))
    old = experiment.expected_tags(s2, selection)[("ecapa", "voxconverse")]
    assert h1 - old and all(t.startswith(("P4_", "P5_")) for t in h1 - old)


def test_v3_failed_p4_selection_is_soft(monkeypatch):
    s, selection, stages = v3_fixture(monkeypatch)
    failures = experiment.Failures()
    real = experiment.try_score_config

    def score(f, log, root, dscore, refs, emb, ds, split, tag, *a):
        if tag.startswith("P4_thr0.3"):
            return None
        return real(f, log, root, dscore, refs, emb, ds, split, tag, *a)

    monkeypatch.setattr(experiment, "try_score_config", score)
    experiment.run_v3(s, selection, log=lambda *a: None, failures=failures)
    rows = [r for r in failures.rows if r["stage"] == "select"]
    assert rows and all(r["job_id"].endswith("/P4-selection") for r in rows)
    failures.check(1.0, log=lambda *a: None)        # soft: does not raise


def test_stage_estimate_counts_only_jobs_without_cached_statistics(tmp_path):
    root, refs, ref = write_case(str(tmp_path))
    s = experiment.Settings(root=root, refs_root=refs, dscore_dir="d", n_workers=2)
    job = {"root": root, "embedding": "resemblyzer", "dataset": "voxconverse", "split": "test",
           "file_id": "f0", "tag": "B4_x", "method": "B4", "kind": "multistage",
           "params": {}, "ref_rttm": ref, "max_seconds": None}
    n, steps, cpu_h = experiment.estimate_jobs([job])
    assert n == 1 and steps > 50
    assert cpu_h == pytest.approx(steps * experiment.EST_B4_MS[1] / 3.6e6)
    logs = []
    experiment.log_estimate("B4 test", [job], s, logs.append)
    assert logs[0].startswith("B4 test: estimate ") and "on 2 workers" in logs[0]
    stats = os.path.join(pipeline.sys_dir(root, "resemblyzer", "voxconverse", "test", "B4_x"),
                         "stats", "f0.json")
    os.makedirs(os.path.dirname(stats))
    open(stats, "w").write("{}")
    assert experiment.estimate_jobs([job])[0] == 0
    assert experiment.est_ms_per_step("window_ahc", {}, 4) == experiment.EST_AHC_MS[4]
    assert experiment.est_ms_per_step("fixed_schedule", {"period": 7}, 1) == pytest.approx(
        70.0 / 7 + 0.3)


# ---------------------------------------------------------------------------
# End to end: derived sets, dev sweep, run_v3, scoring, report and analysis
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("session", ["S2", "S3"])
def test_v3_end_to_end_on_synthetic_files(tmp_path, monkeypatch, session):
    """The v3 flow of the notebook (cells 6b to 10) on 2 + 2 short synthetic files.

    S2: the hop-1 set gets P4 and P5 only. S3: the hop-1 set has the full flow
    (as wespeaker in S3), and P6 runs for every set.
    """
    pytest.importorskip("spectralcluster")
    import sys

    from diar import report
    tmp = str(tmp_path)
    rng = np.random.default_rng(7)
    refs, root = os.path.join(tmp, "refs"), os.path.join(tmp, "cache")
    means = rng.normal(size=(3, 16))
    for split in ("dev", "test"):
        for i in range(2):
            fid = f"{split}{i}"
            turns, t = [], 0.5
            while t < 70:
                d = rng.uniform(3.0, 8.0)
                turns.append((t, t + d, int(rng.integers(3))))
                t += d + rng.choice([0.0, 0.3, 1.5])
            write_rttm(os.path.join(refs, "voxconverse", split, fid + ".rttm"), fid, turns)
            centers = 0.8 + 0.4 * np.arange(180)
            emb = rng.normal(size=(len(centers), 16))
            for j, c in enumerate(centers):
                for a, b, spk in turns:
                    if a <= c < b:
                        emb[j] = means[spk] + 0.3 * rng.normal(size=16)
            save_embeddings(pipeline.emb_path(root, "resemblyzer", "voxconverse", split, fid),
                            emb, centers, duration_s=73.0, wall_s=0.1, window_s=1.6, hop_s=0.4)

    def fake_dscore(dscore_dir, ref_paths, sys_paths, collar=0.25, uem_lines=None):
        per = {os.path.basename(s_)[:-5]: {"DER": frame_der(r, s_), "JER": 0.0}
               for r, s_ in zip(ref_paths, sys_paths)}
        return per, {"DER": float(np.mean([v["DER"] for v in per.values()])), "JER": 0.0}

    monkeypatch.setattr(pipeline, "run_dscore", fake_dscore)
    derived = []
    for f in (4, 8):
        for split in ("dev", "test"):
            pipeline.derive_split(root, refs, "resemblyzer", f, "voxconverse", split,
                                  log=lambda *a: None)
        derived.append(pipeline.derived_name("resemblyzer", f))
    logs = []
    s = experiment.Settings(
        root=root, refs_root=refs, dscore_dir="unused",
        embeddings=("resemblyzer",) + tuple(derived), datasets=("voxconverse",),
        stream_dev_files={}, n_workers=2, run_v3=True, enable_p3=True,
        v3_full_sets=("resemblyzer",) if session == "S3" else (), enable_p6=session == "S3",
        p1_taus=(0.3, 0.6), p3_margins=(0.0, 0.1),
        sweeps={"resemblyzer": {"ahc": [0.3, 0.6], "naive": [0.5, 0.7]},
                "resemblyzer_h4": {"ahc": [0.3, 0.6], "naive": [0.5, 0.7]},
                "resemblyzer_h8": {"ahc": [0.3, 0.6], "naive": [0.5, 0.7]}},
        multistage={"L": 10, "U1": 20, "U2": 60, "deflicker": "emitted"})
    experiment.check_derived(s, log=logs.append)
    failures = experiment.Failures()
    selection = experiment.run_dev_sweep(s, log=logs.append, failures=failures)
    experiment.run_main(s, selection, log=logs.append, failures=failures)
    scores = experiment.score_all(s, log=logs.append, failures=failures, selection=selection)
    out = os.path.join(tmp, "results")
    report.write_results(out, scores, s.to_dict(), selection, root, False, failures=failures)
    failures.check(s.max_failure_share, log=logs.append)
    assert not failures.rows, failures.rows
    assert any("estimate" in line and "CPU h" in line for line in logs)
    for emb in s.embeddings:
        assert selection[emb]["voxconverse"]["P5"]["period"] >= 1
    import json
    res = json.load(open(os.path.join(out, "results.json")))
    methods = {(c["embedding"], c["method"]) for c in res["configs"] if c["split"] == "test"}
    assert {("resemblyzer", "P4"), ("resemblyzer", "P5")} <= methods
    for emb in derived:
        assert {(emb, m) for m in ("B1", "B3", "B4", "P1", "P3", "P4", "B5", "P5")} <= methods
        assert (emb, "B2") not in methods
    if session == "S3":
        assert {("resemblyzer", m) for m in ("B1", "B3", "B4", "P1", "P3", "P6")} <= methods
        assert ("resemblyzer", "B5") not in methods and ("resemblyzer", "B2") not in methods
        p6 = [c for c in res["configs"] if c["method"] == "P6" and c["output"] == "causal"]
        assert len(p6) == 3 * 2 * 3 and all(c["recluster_fraction"] > 0 for c in p6)
    else:
        assert not {m for e, m in methods if e == "resemblyzer"} & {"B1", "B4", "P1", "P6"}
    assert res["p4_selection"]["resemblyzer_h4"]["voxconverse"]["tag"].startswith("P4_")
    import csv
    rows = list(csv.DictReader(open(os.path.join(out, "per_file.csv"))))
    e5 = [r for r in rows if r["output"] == "causal" and r["split"] == "test"]
    assert e5 and all(r["label_changes_per_min"] not in ("", None) for r in e5)
    # The analysis tool reads the results of the run.
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
    import analyze_results as ar
    res = ar.analyze(out, os.path.join(tmp, "analysis"), n_boot=100, figures=False)
    assert {(c["embedding"]) for c in res["v3"]["cells"]} == set(s.embeddings)
    assert bool(res["claim_f"]) == (session == "S3")
    tables = open(os.path.join(tmp, "analysis", "tables.md")).read()
    assert "Label stability (E5)" in tables and "(E2)" in tables


# ---------------------------------------------------------------------------
# E3b (P6 fixed timers) and E6 (a hop-1 set with the full flow)
# ---------------------------------------------------------------------------


def test_p6_periods_and_tags():
    assert [experiment.p6_period(t, 0.4) for t in (60, 120, 300)] == [150, 300, 750]
    assert [experiment.p6_period(t, 1.6) for t in (60, 120, 300)] == [38, 75, 188]
    assert [experiment.p6_period(t, 3.2) for t in (60, 120, 300)] == [19, 38, 94]
    s = experiment.Settings(root="r", refs_root="r", dscore_dir="d")
    chosen = {"B1": {"params": {"threshold": 0.35}}, "B3": {"params": {"threshold": 0.7}},
              "B4": {"params": dict(B4P)}}
    assert experiment.p6_configs(s, "ecapa", {"B1": chosen["B1"]}) == []
    configs = experiment.p6_configs(s, "ecapa_h4", chosen)
    tags = [experiment.make_tag(m, p) for m, _, p in configs]
    assert len(tags) == len(set(tags)) == 6
    up = experiment.upstream_stamp(chosen, "P6")
    assert ("P6_fb0.35_W600_k10_L50_U1100_U2600_dfemitted_egratio_n38_T60_up" + up) in tags
    assert ("P6_W600_k10_ahc0.35_H600_n188_T300_up" + up) in tags
    # "timer_s" is only a tag key: the clusterer gets the period.
    X, _ = make_stream(TURNS, seed=8)
    ahc = [p for _, _, p in configs if p["backend"] == "ahc"][0]
    res = run_method("fixed_schedule", X, {**ahc, "period": 20})
    assert res.n_reclusters == 10 + (len(X) - 10) // 20


def test_run_v3_with_a_full_flow_hop1_set_and_p6(monkeypatch):
    s, selection, stages = v3_fixture(monkeypatch)
    s = experiment.Settings(**{**s.to_dict(), "embeddings": ("ecapa", "wespeaker",
                                                              "wespeaker_h4"),
                               "v3_full_sets": ("wespeaker",), "enable_p6": True})
    selection = {e: {"voxconverse": dict(selection["ecapa"]["voxconverse"])}
                 for e in s.embeddings}
    logs = []
    experiment.run_v3(s, selection, log=logs.append)
    names = [n for n, _ in stages]
    assert names == ["v3 full-flow: B4 dev subset", "v3 full-flow: P1 and P4 dev subset",
                     "v3 full-flow: offline test (B1, B3)",
                     "v3 full-flow: streaming test (B4, P1, P4, B5)", "v3 full-flow: P5 test",
                     "v3 hop 1: B4 dev subset", "v3 P6 timers test (all sets)",
                     "run_jobs", "run_jobs",
                     "v3 hop 1: B4 dev subset", "v3 hop 1: P4 and P1 dev subset",
                     "v3 hop 1: P4 and P5 test"]
    jobs = dict(stages)
    test = jobs["v3 full-flow: streaming test (B4, P1, P4, B5)"]
    assert {(j["embedding"], j["method"]) for j in test} == {
        ("wespeaker", "B4"), ("wespeaker", "P1"), ("wespeaker", "P4"),
        ("wespeaker_h4", "B4"), ("wespeaker_h4", "P1"), ("wespeaker_h4", "P4"),
        ("wespeaker_h4", "B5")}
    p6 = jobs["v3 P6 timers test (all sets)"]
    assert {j["embedding"] for j in p6} == set(s.embeddings) and len(p6) == 3 * 6
    assert {j["params"]["period"] for j in p6 if j["embedding"] == "wespeaker_h4"} == {38, 75, 188}
    assert any(line.startswith("P6 periods on voxconverse (ecapa): 60 s = 150 steps")
               for line in logs)
    tags = experiment.expected_tags(s, selection)
    for emb in s.embeddings:
        assert sum(t.startswith("P6_") for t in tags[(emb, "voxconverse")]) == 6
    assert any(t.startswith("B1_") for t in tags[("wespeaker", "voxconverse")])
    assert not any(t.startswith(("B2_", "P2_", "B5_")) for t in tags[("wespeaker", "voxconverse")])


def test_report_breaks_a_dev_tie_as_the_run_does():
    """Regression (S2): rows come in tag order, "thr0.15" before "thr0_"; a tie goes to 0."""
    from diar import report
    rows = [{"method": "P4", "split": "dev", "output": "causal", "collar": 0.25,
             "missing_files": [], "embedding": "e", "dataset": "ami", "tag": tag,
             "der": 17.09, "params": {"threshold": tau}}
            for tag, tau in (("P4_thr0.15_x", 0.15), ("P4_thr0.4_x", 0.4), ("P4_thr0_x", 0.0))]
    sel = report.select_p1(rows, (0.0, 0.15, 0.4), "P4")
    assert sel["e"]["ami"]["tag"] == "P4_thr0_x" and sel["e"]["ami"]["threshold"] == 0.0
    rows[1]["der"] = 17.0
    assert report.select_p1(rows, (0.0, 0.15, 0.4), "P4")["e"]["ami"]["threshold"] == 0.4
