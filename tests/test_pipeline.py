"""End-to-end check of the experiment on synthetic data (no audio, no network).

It builds a small fake copy of the reference repositories (RTTM and UEM
files), writes synthetic embeddings in the cache layout, and then runs the
dev sweep, the main runs, scoring and the report, as the notebook does.

Needs ``spectralcluster`` and a dscore checkout. Set DSCORE_DIR to the
dscore directory (for example a clone of https://github.com/nryant/dscore);
the test is skipped otherwise.
"""

import json
import os

import numpy as np
import pytest

from diar.embed import save_embeddings
from diar.score import write_rttm

pytest.importorskip("spectralcluster")
DSCORE_DIR = os.environ.get("DSCORE_DIR")
pytestmark = pytest.mark.skipif(not DSCORE_DIR or not os.path.exists(
    os.path.join(DSCORE_DIR or "", "score.py")), reason="set DSCORE_DIR to a dscore checkout")


def fake_file(rng, n_spk, duration=90.0, dim=32):
    """Random speaker turns and matching synthetic embeddings (0.4 s hop)."""
    turns, t = [], 0.5
    while t < duration - 3:
        d = rng.uniform(2.0, 8.0)
        turns.append((t, min(t + d, duration), int(rng.integers(n_spk))))
        t += d + rng.uniform(0.0, 1.0)
    means = rng.normal(size=(n_spk, dim))
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    centers = np.arange(0.8, duration - 0.8, 0.4)
    emb = rng.normal(size=(len(centers), dim))
    for i, c in enumerate(centers):
        for a, b, spk in turns:
            if a <= c < b:
                emb[i] = means[spk] + 0.08 * rng.normal(size=dim)
                break
    emb /= np.linalg.norm(emb, axis=1, keepdims=True)
    return turns, emb, centers


def build_fixture(tmp, rng):
    refs, root = os.path.join(tmp, "refs"), os.path.join(tmp, "cache")
    files = {}
    for ds in ("voxconverse", "ami"):
        for split in ("dev", "test"):
            for i in range(2):
                fid = f"{ds[:3]}{split}{i}"
                turns, emb, centers = fake_file(rng, n_spk=2 + i)
                if ds == "voxconverse":
                    rttm = os.path.join(refs, "voxconverse", split, fid + ".rttm")
                else:
                    rttm = os.path.join(refs, "ami", "only_words", "rttms", split, fid + ".rttm")
                    uem = os.path.join(refs, "ami", "uems", split, fid + ".uem")
                    os.makedirs(os.path.dirname(uem), exist_ok=True)
                    with open(uem, "w") as f:
                        f.write(f"{fid} 1 0.000 90.000\n")
                write_rttm(rttm, fid, [(a, b, s) for a, b, s in turns])
                save_embeddings(os.path.join(root, "emb", "resemblyzer", f"{ds}_{split}",
                                             fid + ".npz"), emb, centers, duration_s=90.0,
                                wall_s=0.1, window_s=1.6, hop_s=0.4)
                files[(ds, split, fid)] = rttm
    return refs, root, files


def test_experiment_end_to_end(tmp_path):
    from diar import experiment, report

    rng = np.random.default_rng(0)
    refs, root, files = build_fixture(str(tmp_path), rng)
    s = experiment.Settings(
        root=root, refs_root=refs, dscore_dir=DSCORE_DIR, embeddings=("resemblyzer",),
        n_workers=2, stream_dev_files={"voxconverse": 1, "ami": 1},
        sweeps={"resemblyzer": {"ahc": [0.3, 0.6], "naive": [0.5, 0.7]}},
        p1_taus=(0.8,), p1_window=100, multistage={"L": 20, "U1": 40, "U2": 120})
    selection = experiment.run_dev_sweep(s, log=lambda *a: None)
    for ds in ("voxconverse", "ami"):
        assert set(selection["resemblyzer"][ds]) == {"B1", "B3"}
    experiment.run_main(s, selection, log=lambda *a: None)
    scores = experiment.score_all(s, log=lambda *a: None)
    out = os.path.join(str(tmp_path), "results")
    res = report.write_results(out, scores, s.to_dict(), selection, root, quick=True)
    for name in ("results.json", "per_file.csv", "timing.csv", "summary.md"):
        assert os.path.getsize(os.path.join(out, name)) > 0
    with open(os.path.join(out, "results.json")) as f:
        assert json.load(f)["configs"]
    methods = {(r["dataset"], r["split"], r["method"], r["output"]) for r in res["configs"]}
    for ds in ("voxconverse", "ami"):
        for m in ("B1", "B2", "B3", "B4", "P1"):
            assert (ds, "test", m, "final") in methods
        assert (ds, "test", "P1", "causal") in methods
        assert (ds, "dev", "P1", "causal") in methods
    # Well-separated synthetic speakers: the offline AHC result is near perfect.
    best = min(r["der"] for r in res["configs"]
               if r["method"] == "B1" and r["split"] == "test" and r["collar"] == 0.25)
    assert best < 5.0
    # AMI is also scored with collar 0.
    assert any(r["dataset"] == "ami" and r["collar"] == 0.0 for r in res["configs"])
    # Streaming methods report per-step CPU time and the re-cluster fraction.
    p1 = [r for r in res["configs"] if r["method"] == "P1" and r["split"] == "test"]
    assert all(r["cpu_ms_per_step_mean"] > 0 and 0 < r["recluster_fraction"] <= 1 for r in p1)


def test_second_run_with_p2_and_p3_reuses_the_cache(tmp_path):
    """The second-run recipe of docs/framing.md: P2 and P3 only, on a cached main run."""
    import dataclasses
    import sys

    from diar import experiment, report

    rng = np.random.default_rng(1)
    refs, root, _ = build_fixture(str(tmp_path), rng)
    s = experiment.Settings(
        root=root, refs_root=refs, dscore_dir=DSCORE_DIR, embeddings=("resemblyzer",),
        n_workers=2, stream_dev_files={"voxconverse": 1, "ami": 1},
        sweeps={"resemblyzer": {"ahc": [0.3, 0.6], "naive": [0.5, 0.7]}},
        p1_taus=(0.6, 0.8), p1_window=100, multistage={"L": 20, "U1": 40, "U2": 120},
        p3_margins=(0.0, 0.1))
    quiet = lambda *a: None  # noqa: E731
    selection = experiment.run_dev_sweep(s, log=quiet)
    assert experiment.run_main(s, selection, log=quiet) == {}
    stats_dir = os.path.join(root, "sys")
    before = {os.path.join(d, f): os.path.getmtime(os.path.join(d, f))
              for d, _, fs in os.walk(stats_dir) for f in fs}
    s2 = dataclasses.replace(s, enable_p2=True, enable_p3=True, extras_only=True)
    chosen = experiment.run_main(s2, experiment.run_dev_sweep(s2, log=quiet), log=quiet)
    assert set(chosen) == {"P2", "P3"}
    for path, mtime in before.items():      # the main-run outputs are not computed again
        assert os.path.getmtime(path) == mtime, path
    scores = experiment.score_all(s2, log=quiet)
    out = os.path.join(str(tmp_path), "results")
    res = report.write_results(out, scores, s2.to_dict(), selection, root, quick=False)
    methods = {(r["dataset"], r["split"], r["method"]) for r in res["configs"]}
    for ds in ("voxconverse", "ami"):
        for m in ("P2", "P3"):
            assert (ds, "test", m) in methods and (ds, "dev", m) in methods
            # Only the dev-selected value runs on test.
            assert len({r["tag"] for r in res["configs"] if r["method"] == m
                        and r["dataset"] == ds and r["split"] == "test"}) == 1
    assert res["p2_selection"] and res["p3_selection"]
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
    import analyze_results
    a = analyze_results.analyze(out, os.path.join(str(tmp_path), "paper"), n_boot=200,
                                figures=False)
    assert analyze_results.find_stat(a["stats"], "resemblyzer", "ami", "P1", "P3")
