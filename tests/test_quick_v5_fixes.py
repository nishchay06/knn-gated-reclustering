"""Regression tests for the issues of the Kaggle QUICK run quick-v5 (2026-11-27).

1. No Hugging Face token: the log must say why, a required token must stop
   the run early, and a shard that cannot be downloaded must not stop it.
2. B2 had the same DER for both embeddings: auto-tune collapsed every file
   to one speaker. B2 must follow the embeddings.
3. "Spk count OK %" was 0 for B1 and B2: one stray embedding counted as a
   speaker. Speakers now need MIN_SPEAKER_S of speech.
4. The P1 vote threshold was on the lowest grid value: the grid goes lower,
   and selected values on a grid edge give a warning.
5. The final DER of P1 equals that of B4 by construction: the reports put
   the causal (online) DER first and label the final DER.

Synthetic data only. No audio, no GPU, no network.
"""

import os
import sys
import types

import numpy as np
import pytest

from diar import data, experiment, pipeline, report
from diar.cluster import make_spectral_clusterer, run_method
from diar.embed import save_embeddings
from diar.score import MIN_SPEAKER_S, count_speakers, write_rttm


def shared_component_stream(turns, common=2.0, noise=0.1, dim=64, seed=1):
    """Embeddings like real d-vectors: all speakers share a large common direction.

    Cosine similarity is about 0.6 inside a speaker and 0.5 between speakers.
    In this regime ICASSP 2018 spectral clustering with auto-tune returns one
    speaker, as B2 did on every file of the QUICK run quick-v5.
    """
    rng = np.random.default_rng(seed)
    n_spk = max(s for s, _ in turns) + 1
    c = rng.normal(size=dim)
    c /= np.linalg.norm(c)
    means = rng.normal(size=(n_spk, dim))
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    means = means + common * c
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    X, y = [], []
    for spk, n in turns:
        X.append(means[spk] + noise * 8 / np.sqrt(dim) * rng.normal(size=(n, dim)))
        y += [spk] * n
    X = np.vstack(X)
    return X / np.linalg.norm(X, axis=1, keepdims=True), np.array(y)


def accuracy(true, pred):
    from scipy.optimize import linear_sum_assignment
    t_ids, p_ids = np.unique(true), np.unique(pred)
    c = np.array([[np.sum((pred == p) & (true == t)) for t in t_ids] for p in p_ids])
    r, k = linear_sum_assignment(c, maximize=True)
    return c[r, k].sum() / len(true)


def random_turns(n_spk, n_turns=40, seed=0):
    rng = np.random.default_rng(seed)
    return [(int(rng.integers(n_spk)), int(rng.integers(5, 30))) for _ in range(n_turns)]


# ---------------------------------------------------------------------------
# Issue 2: B2 must use the embeddings
# ---------------------------------------------------------------------------


def test_b2_output_changes_when_the_embeddings_change():
    pytest.importorskip("spectralcluster")
    turns = random_turns(4, seed=4)
    X_a, y_a = shared_component_stream(turns, seed=4)
    # Same turn lengths, other speakers in each turn: other embeddings.
    rng = np.random.default_rng(9)
    turns_b = [(int(rng.integers(3)), n) for _, n in turns]
    X_b, y_b = shared_component_stream(turns_b, seed=9)
    params = {"fallback_threshold": 0.3, "p_percentile": 0.95}
    lab_a = run_method("spectral", X_a, params).final
    lab_b = run_method("spectral", X_b, params).final
    assert not np.array_equal(lab_a, lab_b)
    assert len(np.unique(lab_a)) == 4 and len(np.unique(lab_b)) == 3
    assert accuracy(y_a, lab_a) >= 0.95 and accuracy(y_b, lab_b) >= 0.95


def test_b2_auto_tune_is_the_cause_of_the_one_speaker_output():
    """Root cause of issue 2: with auto-tune, the same data gives one speaker."""
    pytest.importorskip("spectralcluster")
    X, y = shared_component_stream(random_turns(4, seed=4), seed=4)
    old = make_spectral_clusterer(style="icassp2018", fallback_threshold=0.3, autotune=True)
    assert len(np.unique(old.predict(X))) == 1          # the quick-v5 behaviour
    res = run_method("spectral", X, {"fallback_threshold": 0.3})
    assert res.extra["n_clusters"] == 4 and res.extra["p_percentile"] == 0.95


def test_b2_tag_changes_so_a_continued_cache_does_not_reuse_old_b2_output():
    offline, _ = experiment.main_configs(
        experiment.Settings(root="r", refs_root="r", dscore_dir="d"),
        {"B1": {"params": {"threshold": 0.35}}, "B3": {"params": {"threshold": 0.75}}},
        all_b4=True)   # B2 for every eigen-gap type; no B4 selection is necessary
    b2 = [c for c in offline if c[0] == "B2"][0]
    assert experiment.make_tag(*b2[::2]) == "B2_fb0.35_turntodiarize_egratio"
    # The full-v1 form of B2 keeps its full-v1 tag.
    offline, _ = experiment.main_configs(
        experiment.Settings(root="r", refs_root="r", dscore_dir="d", b2_style="icassp2018"),
        {"B1": {"params": {"threshold": 0.35}}, "B3": {"params": {"threshold": 0.75}}},
        all_b4=True)
    b2 = [c for c in offline if c[0] == "B2"][0]
    assert experiment.make_tag(*b2[::2]) == "B2_fb0.35_p0.95"


# ---------------------------------------------------------------------------
# Issue 3: speaker count
# ---------------------------------------------------------------------------


def test_count_speakers_needs_minimum_speech():
    turns = [(0.0, 10.0, "a"), (10.0, 20.0, "b"), (20.0, 20.4, "c"), (30.0, 31.0, "c")]
    assert count_speakers(turns, 0.0) == 3
    assert count_speakers(turns, MIN_SPEAKER_S) == 2
    assert count_speakers(turns, 0.0, max_seconds=15.0) == 2


def test_one_stray_embedding_does_not_make_the_speaker_count_wrong(tmp_path):
    rng = np.random.default_rng(0)
    refs, root = str(tmp_path / "refs"), str(tmp_path / "cache")
    turns = [(0.5, 20.0, 0), (20.5, 40.0, 1), (40.5, 58.0, 0)]
    rttm = os.path.join(refs, "voxconverse", "dev", "f0.rttm")
    write_rttm(rttm, "f0", turns)
    means = np.eye(16)[:3]
    centers = np.arange(0.8, 58.0, 0.4)
    emb = np.zeros((len(centers), 16))
    for j, c in enumerate(centers):
        spk = next((s for a, b, s in turns if a <= c < b), 0)
        emb[j] = means[spk] + 0.05 * rng.normal(size=16)
    emb[30] = means[2]  # one stray embedding: AHC puts it in its own cluster
    save_embeddings(os.path.join(root, "emb", "resemblyzer", "voxconverse_dev", "f0.npz"),
                    emb, centers, duration_s=58.0, wall_s=0.1, window_s=1.6, hop_s=0.4)
    job = {"root": root, "embedding": "resemblyzer", "dataset": "voxconverse", "split": "dev",
           "file_id": "f0", "tag": "B1_thr0.5", "method": "B1", "kind": "ahc",
           "params": {"threshold": 0.5}, "ref_rttm": rttm, "max_seconds": None}
    st = pipeline.cluster_job(job)
    assert st["n_speakers_sys_labels"] == 3          # the old metric: wrong
    assert st["n_speakers_sys"] == st["n_speakers_ref"] == 2
    summary = report.timing_summary({"f0": st})
    assert summary["speaker_count_correct_pct"] == 100.0
    assert summary["speaker_count_abs_error_mean"] == 0.0


def test_speaker_count_of_old_statistics_is_not_mixed_in():
    old = {"n_embeddings": 10, "cpu_ms_total": 1.0, "duration_s": 10.0, "peak_rss_mb": 1.0,
           "streaming": False, "n_speakers_sys": 5, "n_speakers_ref": 2}
    assert report.timing_summary({"x": old})["speaker_count_correct_pct"] is None


# ---------------------------------------------------------------------------
# Issue 4: P1 grid and grid-edge warnings
# ---------------------------------------------------------------------------


def test_p1_grid_reaches_down_to_0_3():
    taus = experiment.Settings(root="r", refs_root="r", dscore_dir="d").p1_taus
    assert min(taus) <= 0.3 and 0.6 in taus and max(taus) >= 0.9


def test_grid_edge_and_warning():
    grid = [0.3, 0.4, 0.6, 0.9]
    assert experiment.grid_edge(0.3, grid) == "low"
    assert experiment.grid_edge(0.9, grid) == "high"
    assert experiment.grid_edge(0.6, grid) is None
    w = experiment.edge_warning("P1 vote threshold", 0.3, grid)
    assert "lowest" in w and "extend the grid down" in w
    assert experiment.edge_warning("x", 0.4, grid) is None


def p1_row(tau, der, split="dev", output="causal", collar=0.25, method="P1"):
    return {"embedding": "e", "dataset": "voxconverse", "split": split, "method": method,
            "tag": f"{method}_thr{tau}", "params": {"threshold": tau}, "output": output,
            "der_kind": report.der_kind(True, output), "collar": collar, "der": der,
            "missing_files": [], "n_files_scored": 3, "cpu_ms_per_step_mean": 1.0 + tau,
            "recluster_fraction": tau / 2, "speaker_count_correct_pct": 50.0,
            "cpu_s_per_audio_hour": 1.0}


def test_select_p1_uses_causal_dev_der_and_flags_the_grid_edge():
    rows = [p1_row(0.3, 10.0), p1_row(0.6, 12.0), p1_row(0.9, 11.0),
            p1_row(0.9, 1.0, output="final"),   # final DER must not decide
            p1_row(0.6, 1.0, split="test")]     # test DER must not decide
    sel = report.select_p1(rows, (0.3, 0.6, 0.9))
    assert sel["e"]["voxconverse"]["threshold"] == 0.3
    assert sel["e"]["voxconverse"]["grid_edge"] == "low"
    warnings = report.grid_warnings({}, sel)
    assert len(warnings) == 1 and "lowest" in warnings[0]


def test_dev_sweep_records_grid_edge(tmp_path, monkeypatch):
    from test_rttm_regressions import build_dev_fixture

    refs, root = build_dev_fixture(str(tmp_path))

    def fake_dscore(dscore_dir, ref_paths, sys_paths, collar=0.25, uem_lines=None):
        der = 5.0 if "thr0.2" in sys_paths[0] else 20.0   # lowest grid value wins
        return {os.path.basename(p)[:-5]: {"DER": der} for p in sys_paths}, {"DER": der}

    monkeypatch.setattr(pipeline, "run_dscore", fake_dscore)
    logs = []
    s = experiment.Settings(root=root, refs_root=refs, dscore_dir="unused",
                            embeddings=("resemblyzer",), datasets=("voxconverse",),
                            n_workers=1, sweeps={"resemblyzer": {"ahc": [0.2, 0.4, 0.6],
                                                                 "naive": [0.2, 0.5, 0.8]}})
    sel = experiment.run_dev_sweep(s, log=logs.append)
    assert sel["resemblyzer"]["voxconverse"]["B1"]["grid_edge"] == "low"
    assert any(line.startswith("WARNING B1 threshold") for line in logs)


# ---------------------------------------------------------------------------
# Issue 5: P1 final DER is B4's by construction; causal DER is the primary result
# ---------------------------------------------------------------------------


def test_p1_final_labels_equal_b4_final_labels_for_every_vote_threshold():
    pytest.importorskip("spectralcluster")
    X, y = shared_component_stream(random_turns(4, n_turns=30, seed=3), common=1.0,
                                   noise=0.12, seed=3)
    b4 = run_method("multistage", X, {"fallback_threshold": 0.5})
    for tau in (0.3, 0.9):
        p1 = run_method("knn_gated", X, {"backend": "multistage", "fallback_threshold": 0.5,
                                         "threshold": tau, "min_similarity": 0.5})
        assert p1.n_reclusters < len(X)
        assert np.mean(p1.final == b4.final) >= 0.99


def test_reports_put_causal_der_first_and_label_the_final_der():
    rows = [p1_row(0.6, 20.0, split="test"), p1_row(0.6, 8.0, split="test", output="final"),
            p1_row(0.6, 19.0), p1_row(0.6, 7.0, output="final")]
    settings = {"embeddings": ["e"], "datasets": ["voxconverse"], "p1_taus": (0.3, 0.6, 0.9)}
    sel = report.select_p1(rows, settings["p1_taus"])
    md = report.summary_markdown(rows, {}, settings, quick=True, p1_selection=sel)
    header = next(line for line in md.splitlines() if line.startswith("| Method"))
    assert header.index("Causal DER (online)") < header.index("CPU ms/step") < \
        header.index("Final DER (offline, or after re-cluster)")
    row = next(line for line in md.splitlines() if line.startswith("| P1"))
    cells = [c.strip() for c in row.split("|")[1:-1]]
    assert cells[2] == "20.00" and cells[5] == "8.00"
    assert "end of the stream" in md and "P1 matches B4" in md
    comp = report.streaming_comparison(rows, sel)
    assert len(comp) == 1
    keys = list(comp[0])
    assert keys.index("causal_der") < keys.index("final_der_after_recluster")
    assert comp[0]["causal_der"] == 20.0 and comp[0]["final_der_after_recluster"] == 8.0
    assert report.der_kind(True, "final") == "final_after_recluster"
    assert report.der_kind(True, "causal") == "causal_online"
    assert report.der_kind(False, "final") == "offline"


# ---------------------------------------------------------------------------
# Issue 1: Hugging Face token and downloads
# ---------------------------------------------------------------------------


def test_missing_kaggle_secret_is_explained_and_can_stop_the_run(monkeypatch, capsys):
    class NotAttached:
        def get_secret(self, name):
            raise ConnectionError("No user secrets exist for kernel")

    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setenv("KAGGLE_KERNEL_RUN_TYPE", "Batch")
    monkeypatch.setitem(sys.modules, "kaggle_secrets",
                        types.SimpleNamespace(UserSecretsClient=NotAttached))
    token, why = data.hf_token_info()
    assert token is None and "kaggle kernels push" in why and "Batch" in why
    logs = []
    assert data.setup_hf_auth(log=logs.append) is False
    assert "not available to this notebook version" in logs[0]
    with pytest.raises(RuntimeError, match="REQUIRE_HF_TOKEN"):
        data.setup_hf_auth(log=logs.append, require=True)

    secret = "hf_test_not_a_real_token"

    class Attached:
        def get_secret(self, name):
            return secret

    monkeypatch.setitem(sys.modules, "kaggle_secrets",
                        types.SimpleNamespace(UserSecretsClient=Attached))
    logs.clear()
    assert data.setup_hf_auth(log=logs.append, require=True) is True
    assert secret not in "".join(logs) + capsys.readouterr().out
    assert "Kaggle secret" in logs[0]
    monkeypatch.delenv("HF_TOKEN")
    data.hf_token.cache_clear()


def test_rate_limit_pauses_long_enough_for_the_hub_window():
    sleeps, calls = [], []

    class RateLimited(Exception):
        response = type("R", (), {"status_code": 429, "headers": {}})()

    def flaky():
        calls.append(1)
        if len(calls) < data.HF_ATTEMPTS:
            raise RateLimited()
        return "ok"

    logs = []
    assert data.with_retries(flaky, attempts=data.HF_ATTEMPTS, max_delay=data.HF_MAX_DELAY_S,
                             log=logs.append, sleep=sleeps.append) == "ok"
    assert sum(sleeps) > 15 * 60          # longer than three 5-minute windows
    assert max(sleeps) <= data.HF_MAX_DELAY_S
    assert "rate limit" in logs[0]


def test_failed_shard_download_is_recorded_and_the_split_continues(tmp_path, monkeypatch):
    from test_rttm_regressions import build_dev_fixture

    refs, root = build_dev_fixture(str(tmp_path))
    monkeypatch.setattr(data, "hf_shards", lambda ds, split: ["s0", "s1"])

    def download(dataset, shard, dest):
        raise ConnectionError("rate limited for too long")

    monkeypatch.setattr(data, "download_shard", download)
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        cuda=types.SimpleNamespace(is_available=lambda: False)))
    logs = []
    files = pipeline.embed_split("voxconverse", "dev", {"resemblyzer": object()}, root, refs,
                                 str(tmp_path), log=logs.append)
    assert files == {}
    state = data.load_json(os.path.join(root, "mapping", "voxconverse_dev.json"))
    assert state["shards_failed"] == ["s0", "s1"] and state["shards_done"] == []
    assert sum("could not download" in line for line in logs) == 2


def test_end_to_end_reports_with_a_fake_scorer(tmp_path, monkeypatch):
    """The whole flow without dscore: the new report fields are written."""
    pytest.importorskip("spectralcluster")
    import json

    from test_pipeline import build_fixture

    def fake_dscore(dscore_dir, ref_paths, sys_paths, collar=0.25, uem_lines=None):
        der = 10.0 if "/causal/" in sys_paths[0] else 5.0
        return {os.path.basename(p)[:-5]: {"DER": der, "JER": der} for p in sys_paths}, \
            {"DER": der, "JER": der}

    monkeypatch.setattr(pipeline, "run_dscore", fake_dscore)
    refs, root, _ = build_fixture(str(tmp_path), np.random.default_rng(0))
    s = experiment.Settings(
        root=root, refs_root=refs, dscore_dir="unused", embeddings=("resemblyzer",),
        n_workers=2, stream_dev_files={"voxconverse": 1, "ami": 1},
        sweeps={"resemblyzer": {"ahc": [0.3, 0.6], "naive": [0.5, 0.7]}},
        p1_taus=(0.3, 0.8), p1_window=100, multistage={"L": 20, "U1": 40, "U2": 120})
    selection = experiment.run_dev_sweep(s, log=lambda *a: None)
    experiment.run_main(s, selection, log=lambda *a: None)
    scores = experiment.score_all(s, log=lambda *a: None)
    out = str(tmp_path / "results")
    report.write_results(out, scores, s.to_dict(), selection, root, quick=True,
                         extra={"file_mapping": {"ami_test": {"shards_failed": ["x.parquet"]}}})
    with open(os.path.join(out, "results.json")) as f:
        res = json.load(f)
    comp = res["streaming_comparison"]
    assert {e["method"] for e in comp} == {"B3", "B4", "P1"}
    assert all(e["causal_der"] == 10.0 and e["final_der_after_recluster"] == 5.0 for e in comp)
    assert sum(e["p1_dev_selected"] for e in comp) == 2          # one per dataset
    assert res["grid_warnings"]                                  # 2-value grids: always an edge
    assert {r["der_kind"] for r in res["configs"]} == set(report.DER_KINDS)
    assert all(r["speaker_count_correct_pct"] is not None for r in res["configs"])
    b2 = [r for r in res["configs"] if r["method"] == "B2"]
    assert b2 and all("_turntodiarize_eg" in r["tag"] for r in b2)
    assert {r["tag"].rsplit("_", 1)[1] for r in res["configs"]
            if r["method"] == "B4" and r["split"] == "dev"} == {"egratio", "egndiff"}
    with open(os.path.join(out, "summary.md")) as f:
        md = f.read()
    assert "ami_test: x.parquet" in md and "Grid warnings" in md
    with open(os.path.join(out, "per_file.csv")) as f:
        assert "der_kind" in f.readline()
