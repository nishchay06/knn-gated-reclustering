"""Regression tests for the Kaggle QUICK run quick-v1 (2026-11-27).

That run stopped in the dev sweep: dscore rejected a system RTTM with a turn
of 0.000 s ("SPEAKER vmaiq 1 26.200 0.000 ... spk24"). The tests here use
synthetic data and the 8 bad RTTMs of that run (kaggle/runs/quick-v1/bad-rttms).
No audio, no GPU, no network.
"""

import glob
import os
import shutil

import numpy as np
import pytest

from diar import data, experiment, pipeline, report
from diar.embed import save_embeddings
from diar.score import (DscoreError, clean_turns, labels_to_segments, read_rttm, repair_rttm,
                        speech_regions, write_rttm)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD_RTTMS = sorted(glob.glob(os.path.join(REPO, "kaggle", "runs", "quick-v1", "bad-rttms",
                                          "*", "*.rttm")))


# ---------------------------------------------------------------------------
# (a) A label change on the last frame of a region gives no 0 s turn
# ---------------------------------------------------------------------------


def test_float_error_label_change_gives_no_zero_length_turn(tmp_path):
    # The reference turn 0.013 + 26.187 ends at 26.200000000000003 in float.
    # So (b - a) / 0.01 is a little more than 2620, and a plain ceil adds an
    # extra last frame from 26.2 to 26.200000000000003. Its centre (26.205)
    # is nearest to the embedding at 26.4 (speaker 1), the frame before it is
    # nearest to 26.0 (speaker 0): the old code wrote "26.200 0.000 spk1".
    b = 0.013 + 26.187
    assert b > 26.2 and int(np.ceil(b / 0.01)) == 2621  # the float trap is there
    regions = [(0.0, b), (26.24, 27.0)]
    centers = np.array([25.6, 26.0, 26.4, 26.8])
    labels = np.array([0, 0, 1, 1])
    segs = labels_to_segments(centers, labels, regions)
    assert all(end - start >= 0.001 for start, end, _ in segs), segs
    assert segs[0] == (0.0, b, 0)            # the region ends with speaker 0 ...
    assert segs[1][:2] == (26.24, 27.0)      # ... and speaker 1 starts in the next region
    path = os.path.join(str(tmp_path), "vmaiq.rttm")
    write_rttm(path, "vmaiq", segs)
    turns = read_rttm(path)
    assert [round(d, 3) for _, _, d, _ in turns] == [26.2, 0.76]
    assert all(d >= 0.001 for _, _, d, _ in turns)


def test_random_regions_and_labels_never_give_short_turns():
    rng = np.random.default_rng(7)
    for _ in range(200):
        # 3-decimal reference turns (as in VoxConverse), with float sums for the ends.
        starts = np.round(np.cumsum(rng.uniform(0.0, 3.0, size=8)), 3)
        durs = np.round(rng.uniform(0.001, 2.0, size=8), 3)
        ref = [("f", float(s), float(d), "a") for s, d in zip(starts, durs)]
        regions = speech_regions(ref)
        centers = np.sort(rng.uniform(0, starts[-1] + 2, size=40))
        labels = rng.integers(0, 3, size=40)
        segs = labels_to_segments(centers, labels, regions)
        assert all(end - start >= 0.001 - 1e-9 for start, end, _ in segs)
        # The segments still cover all speech.
        speech = sum(b - a for a, b in regions)
        assert abs(sum(end - start for start, end, _ in segs) - speech) < 1e-6
        written = clean_turns([(a, b, f"spk{l}") for a, b, l in segs])
        assert all(round(b - a, 3) >= 0.001 for a, b, _ in written)


def test_touching_reference_turns_make_one_region():
    # 27.0 + 0.12 = 27.119999999999997 in float: without rounding, the
    # region splits at 27.12 and the writer gets two touching turns.
    ref = [("f", 27.0, 0.12, "a"), ("f", 27.12, 1.08, "b")]
    assert speech_regions(ref) == [(27.0, 28.2)]


def test_clean_turns_drops_short_turns_and_merges_one_speaker():
    turns = [(25.0, 26.2, "spk23"), (26.2, 26.200000000000003, "spk24"),
             (26.24, 27.0, "spk24"), (27.0, 27.12, "spk25"), (27.12, 28.2, "spk25"),
             (28.0, 29.0, "spk26")]  # spk26 overlaps spk25: overlap is kept
    assert clean_turns(turns) == [(25.0, 26.2, "spk23"), (26.24, 27.0, "spk24"),
                                  (27.0, 28.2, "spk25"), (28.0, 29.0, "spk26")]
    # A gap of 0.04 s merges only with merge_gap >= 0.04.
    assert (26.2, 27.0, "spk24") not in clean_turns(turns, merge_gap=0.03)
    merged = clean_turns([(26.1, 26.2, "spk24")] + turns, merge_gap=0.04)
    assert (26.1, 27.0, "spk24") in merged


# ---------------------------------------------------------------------------
# (b) The 8 bad RTTMs of the run are repaired
# ---------------------------------------------------------------------------


def speech_by_speaker(turns):
    out = {}
    for _, start, dur, spk in turns:
        out.setdefault(spk, []).append((start, start + dur))
    return {spk: sum(b - a for a, b in data_merge(v)) for spk, v in out.items()}


def data_merge(intervals):
    from diar.score import merge_intervals
    return merge_intervals(intervals)


def test_the_bad_rttms_of_run_quick_v1_are_there():
    assert len(BAD_RTTMS) == 8
    for path in BAD_RTTMS:
        assert any(d <= 0 for _, _, d, _ in read_rttm(path)), path


@pytest.mark.parametrize("path", BAD_RTTMS, ids=lambda p: os.path.basename(os.path.dirname(p)))
def test_bad_rttm_of_run_quick_v1_is_repaired(path, tmp_path):
    local = os.path.join(str(tmp_path), "vmaiq.rttm")
    shutil.copy(path, local)
    before = read_rttm(local)
    assert repair_rttm(local) is True
    after = read_rttm(local)
    # dscore's check: every turn is longer than 0 s. Ours: at least 1 ms.
    assert all(d >= 0.001 for _, _, d, _ in after)
    assert "26.200 0.000" not in open(local).read()
    # No two turns of one speaker touch or overlap any more.
    by_spk = {}
    for _, start, dur, spk in after:
        by_spk.setdefault(spk, []).append((start, start + dur))
    for spk, items in by_spk.items():
        items.sort()
        assert all(b0 < a1 for (_, b0), (a1, _) in zip(items, items[1:])), spk
    # The speech of each speaker does not change (the dropped turns have 0 s).
    old, new = speech_by_speaker(before), speech_by_speaker(after)
    assert set(new) <= set(old)
    for spk in old:
        assert abs(old[spk] - new.get(spk, 0.0)) < 1e-6, spk
    # A second repair changes nothing.
    assert repair_rttm(local) is False


def test_dscore_accepts_repaired_rttms(tmp_path):
    dscore_dir = os.environ.get("DSCORE_DIR")
    if not dscore_dir or not os.path.exists(os.path.join(dscore_dir, "score.py")):
        pytest.skip("set DSCORE_DIR to a dscore checkout")
    from diar.score import run_dscore
    local = os.path.join(str(tmp_path), "vmaiq.rttm")
    shutil.copy(BAD_RTTMS[0], local)
    with pytest.raises(DscoreError) as err:
        run_dscore(dscore_dir, [local], [local])
    assert err.value.file_id == "vmaiq" and "Turn duration <= 0" in err.value.message
    repair_rttm(local)
    _, overall = run_dscore(dscore_dir, [local], [local])
    assert overall["DER"] == 0.0


# ---------------------------------------------------------------------------
# (c) A failing dscore call or cluster job is recorded (a failed sweep then stops)
# ---------------------------------------------------------------------------


DSCORE_STDERR = ("Loading speaker turns from reference RTTMs...\n"
                 "Loading speaker turns from system RTTMs...\n"
                 "ERROR: Invalid RTTM file: {path}. Turn duration <= 0 seconds. "
                 "LINE: \"SPEAKER {fid} 1 26.200 0.000 <NA> <NA> spk24 <NA> <NA>\"\n")


def build_dev_fixture(tmp, n_files=2, duration=60.0, dim=16):
    """VoxConverse-style dev split with synthetic references and embeddings."""
    rng = np.random.default_rng(0)
    refs, root = os.path.join(tmp, "refs"), os.path.join(tmp, "cache")
    for i in range(n_files):
        fid = f"dev{i}"
        turns, t = [], 0.5
        while t < duration - 3:
            d = rng.uniform(2.0, 6.0)
            turns.append((t, min(t + d, duration), int(rng.integers(2))))
            t += d + rng.uniform(0.0, 1.0)
        write_rttm(os.path.join(refs, "voxconverse", "dev", fid + ".rttm"), fid, turns)
        means = rng.normal(size=(2, dim))
        centers = np.arange(0.8, duration - 0.8, 0.4)
        emb = rng.normal(size=(len(centers), dim))
        for j, c in enumerate(centers):
            for a, b, spk in turns:
                if a <= c < b:
                    emb[j] = means[spk] + 0.05 * rng.normal(size=dim)
        emb /= np.linalg.norm(emb, axis=1, keepdims=True)
        save_embeddings(os.path.join(root, "emb", "resemblyzer", "voxconverse_dev",
                                     fid + ".npz"), emb, centers, duration_s=duration,
                        wall_s=0.1, window_s=1.6, hop_s=0.4)
    return refs, root


def test_failing_dscore_call_is_recorded_and_the_sweep_stops_after_scoring(tmp_path, monkeypatch):
    refs, root = build_dev_fixture(str(tmp_path))
    calls = []

    def fake_dscore(dscore_dir, ref_paths, sys_paths, collar=0.25, uem_lines=None):
        calls.append(sys_paths)
        bad = [p for p in sys_paths if "B1_thr0.3" in p]
        if bad:
            raise DscoreError(DSCORE_STDERR.format(path=bad[-1], fid="dev1"))
        der = 10.0 if "B1_thr0.6" in sys_paths[0] else 20.0
        per_file = {os.path.basename(p)[:-5]: {"DER": der, "JER": der} for p in sys_paths}
        return per_file, {"DER": der, "JER": der}

    monkeypatch.setattr(pipeline, "run_dscore", fake_dscore)
    s = experiment.Settings(root=root, refs_root=refs, dscore_dir="unused",
                            embeddings=("resemblyzer",), datasets=("voxconverse",), n_workers=2,
                            sweeps={"resemblyzer": {"ahc": [0.3, 0.6], "naive": [0.5, 0.7]}})
    failures = experiment.Failures()
    logs = []
    # All four configurations are scored, and the failure is recorded. B1 feeds B2, B4
    # and P1, so the sweep then stops instead of selecting from an incomplete grid
    # (after full-v2, version 8: no silent fallback on a failed selection).
    with pytest.raises(experiment.SelectionError, match="B1_thr0.3"):
        experiment.run_dev_sweep(s, log=logs.append, failures=failures)
    assert len(calls) == 4
    assert any(line.startswith("SELECTION FAILED: B1 and B3 dev sweep") for line in logs)
    selection = {}
    # The failure has the job ID, the file and the dscore message.
    (row,) = failures.rows
    assert row["stage"] == "score"
    assert row["job_id"] == "resemblyzer/voxconverse_dev/B1_thr0.3/final/collar0.25"
    assert row["file_id"] == "dev1"
    assert "Turn duration <= 0 seconds" in row["error"]
    assert any("FAILED score job resemblyzer/voxconverse_dev/B1_thr0.3" in m for m in logs)
    # 8 cluster jobs + 4 scoring sets, 1 failed: below the 5% limit? No: 1/12 > 5%.
    assert len(failures.attempted) == 12
    with pytest.raises(RuntimeError, match="1 of 12 jobs failed"):
        failures.check(s.max_failure_share, log=logs.append)
    failures.check(0.10, log=logs.append)  # 8.3% <= 10%: no error
    assert "failures: 1 of 12 jobs" in logs[-1]
    # The report writes failures.csv and a "failed" field in results.json.
    out = os.path.join(str(tmp_path), "results")
    res = report.write_results(out, [], s.to_dict(), selection, root, quick=True,
                               failures=failures)
    assert res["failed"] == failures.rows and res["n_jobs_attempted"] == 12
    with open(os.path.join(out, "failures.csv")) as f:
        lines = f.read().splitlines()
    assert lines[0] == "stage,job_id,file_id,error" and len(lines) == 2
    assert "B1_thr0.3" in lines[1] and "dev1" in lines[1]
    with open(os.path.join(out, "summary.md")) as f:
        assert "1 failed jobs" in f.read()


def test_failing_cluster_job_is_recorded_and_the_others_run(tmp_path):
    refs, root = build_dev_fixture(str(tmp_path))
    s = experiment.Settings(root=root, refs_root=refs, dscore_dir="unused",
                            embeddings=("resemblyzer",), datasets=("voxconverse",), n_workers=2)
    jobs = list(experiment.make_jobs(s, "resemblyzer", "voxconverse", "dev",
                                     [("B1", "ahc", {"threshold": 0.5})], ["dev0", "dev1"]))
    os.remove(pipeline.emb_path(root, "resemblyzer", "voxconverse", "dev", "dev1"))
    failures = experiment.Failures()
    results, not_started = pipeline.run_jobs(jobs, 2, log=lambda *a: None, failures=failures)
    assert not_started == 0 and [r["file_id"] for r in results] == ["dev0"]
    (row,) = failures.rows
    assert row["stage"] == "cluster" and row["file_id"] == "dev1"
    assert row["job_id"] == "resemblyzer/voxconverse_dev/B1_thr0.5/dev1"
    assert "FileNotFoundError" in row["error"]


def test_scoring_repairs_old_rttms_in_a_continued_cache(tmp_path, monkeypatch):
    """A cache from the failed run has stats and a bad RTTM: scoring repairs the RTTM."""
    refs, root = build_dev_fixture(str(tmp_path), n_files=1)
    out = pipeline.sys_dir(root, "resemblyzer", "voxconverse", "dev", "B1_thr0.15")
    bad = os.path.join(out, "final", "dev0.rttm")
    os.makedirs(os.path.dirname(bad))
    shutil.copy(BAD_RTTMS[0], bad)
    seen = []

    def fake_dscore(dscore_dir, ref_paths, sys_paths, collar=0.25, uem_lines=None):
        seen.extend(read_rttm(p) for p in sys_paths)
        return {"dev0": {"DER": 1.0}}, {"DER": 1.0}

    monkeypatch.setattr(pipeline, "run_dscore", fake_dscore)
    sc = pipeline.score_config(root, "unused", refs, "resemblyzer", "voxconverse", "dev",
                               "B1_thr0.15", "final", 0.25, ["dev0"])
    assert sc["overall"]["DER"] == 1.0
    assert seen and all(d >= 0.001 for _, _, d, _ in seen[0])


# ---------------------------------------------------------------------------
# Downloads: retries and the Hugging Face token
# ---------------------------------------------------------------------------


class FakeHTTPError(Exception):
    def __init__(self, status, retry_after=None):
        super().__init__(f"HTTP {status}")
        headers = {"Retry-After": str(retry_after)} if retry_after is not None else {}
        self.response = type("R", (), {"status_code": status, "headers": headers})()


def test_with_retries_backs_off_on_rate_limits():
    calls, sleeps = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise FakeHTTPError(429, retry_after=30 if len(calls) == 2 else None)
        return "ok"

    assert data.with_retries(flaky, log=lambda *a: None, sleep=sleeps.append) == "ok"
    assert len(calls) == 3 and len(sleeps) == 2
    assert 3.0 <= sleeps[0] <= 7.0 and sleeps[1] >= 30  # backoff, then Retry-After


def test_with_retries_does_not_retry_not_found_and_gives_up():
    sleeps = []
    with pytest.raises(FakeHTTPError):
        data.with_retries(lambda: (_ for _ in ()).throw(FakeHTTPError(404)),
                          log=lambda *a: None, sleep=sleeps.append)
    assert sleeps == []
    with pytest.raises(ConnectionError):
        data.with_retries(lambda: (_ for _ in ()).throw(ConnectionError("reset")), attempts=3,
                          log=lambda *a: None, sleep=sleeps.append)
    assert len(sleeps) == 2


def test_hf_token_from_env_or_kaggle_secret_is_never_printed(monkeypatch, capsys):
    import sys
    import types

    secret = "hf_test_not_a_real_token"
    monkeypatch.delenv("HF_TOKEN", raising=False)
    data.hf_token.cache_clear()
    monkeypatch.setitem(sys.modules, "kaggle_secrets", None)  # not on Kaggle
    assert data.hf_token() is None

    class Client:
        def get_secret(self, name):
            assert name == "HF_TOKEN"
            return secret

    data.hf_token.cache_clear()
    monkeypatch.setitem(sys.modules, "kaggle_secrets",
                        types.SimpleNamespace(UserSecretsClient=Client))
    assert data.hf_token() == secret
    assert data.setup_hf_auth() is True
    assert os.environ["HF_TOKEN"] == secret
    assert secret not in capsys.readouterr().out

    class NoSecret:
        def get_secret(self, name):
            raise KeyError(name)  # the secret is not attached to the notebook

    monkeypatch.delenv("HF_TOKEN")
    data.hf_token.cache_clear()
    monkeypatch.setitem(sys.modules, "kaggle_secrets",
                        types.SimpleNamespace(UserSecretsClient=NoSecret))
    assert data.hf_token() is None
    monkeypatch.setenv("HF_TOKEN", "hf_env")
    data.hf_token.cache_clear()
    assert data.hf_token() == "hf_env"
    data.hf_token.cache_clear()


# ---------------------------------------------------------------------------
# Continue from a cache: no download, no model
# ---------------------------------------------------------------------------


def test_embed_split_with_complete_cache_needs_no_network_and_no_model(tmp_path, monkeypatch):
    refs, root = build_dev_fixture(str(tmp_path))
    # Mapping file as an earlier run wrote it (without the "shards" list).
    data.save_json(os.path.join(root, "mapping", "voxconverse_dev.json"),
                   {"files": {f"dev{i}": {"shard": "s0"} for i in range(2)},
                    "shards_done": []})

    def no_network(*a, **k):
        raise AssertionError("no Hugging Face request expected")

    monkeypatch.setattr(data, "hf_shards", no_network)
    monkeypatch.setattr(data, "download_shard", no_network)

    class NoModel:
        window_s = hop_s = 0.0

        def embed(self, wav):
            raise AssertionError("no model expected")

    files = pipeline.embed_split("voxconverse", "dev", {"resemblyzer": NoModel()}, root, refs,
                                 str(tmp_path), max_files=2, log=lambda *a: None)
    assert sorted(files) == ["dev0", "dev1"]
    # Full mode: the stored shard list says that every shard is complete.
    data.save_json(os.path.join(root, "mapping", "voxconverse_dev.json"),
                   {"files": {f"dev{i}": {"shard": "s0"} for i in range(2)},
                    "shards_done": ["s0"], "shards": ["s0"]})
    files = pipeline.embed_split("voxconverse", "dev", {"resemblyzer": NoModel()}, root, refs,
                                 str(tmp_path), log=lambda *a: None)
    assert sorted(files) == ["dev0", "dev1"]
