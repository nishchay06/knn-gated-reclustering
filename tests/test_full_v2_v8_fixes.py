"""Tests of the fixes after version 8 of full-v2 (stopped by the author).

Failure: every dscore call raised "PermissionError: [Errno 13] Permission
denied: .../refs/dscore/scorelib/md-eval-22.pl". Cell 4 restored dscore from
the attached version 6 output, and Kaggle inputs do not keep the executable
bit. The B4 dev selection could not be scored, so P1, P2 and P3 silently used
the first B4 configuration (egratio).

Fixes under test:

1. ``run_dscore`` starts md-eval-22.pl with ``perl`` (a launcher, dscore's
   files do not change); a restored cache gets mode 0o755 on every program;
   cell 5 prefers a fresh dscore download and falls back to the cached copy.
2. A failed selection that feeds other methods (B1, B3, B4) raises
   ``SelectionError``; P1, P2 and P3 log a WARNING and fail the run at the end.
3. ``preflight`` scores small files end to end and checks the embedding count.
4. P1, P2 and P3 tags carry a hash of their upstream selections.

The dscore used here is a fake with the same structure as the real one
(score.py -> scorelib/metrics.py -> subprocess.check_output([md-eval-22.pl, ...])).
Its md-eval-22.pl is a small Perl script: DER 0 if the system RTTM equals
the reference, else 100.
"""

import io
import os
import shutil
import stat
import subprocess
import sys
import tarfile

import numpy as np
import pytest

from diar import data, experiment, pipeline
from diar.cluster import run_method
from diar.embed import save_embeddings
from diar.score import DscoreError, dscore_problems, run_dscore, write_rttm

needs_perl = pytest.mark.skipif(shutil.which("perl") is None, reason="perl is not installed")

FAKE_SCORE_PY = '''\
import argparse
import os

from scorelib import metrics

p = argparse.ArgumentParser()
p.add_argument("-R")
p.add_argument("-S")
p.add_argument("-u")
p.add_argument("--collar")
p.add_argument("--table_fmt")
p.add_argument("--ignore_overlaps", action="store_true")
a = p.parse_args()
refs = open(a.R).read().split()
syss = open(a.S).read().split()
print("File\\tDER\\tJER")
total = 0.0
for r, s in zip(refs, syss):
    der = metrics.der(r, s)
    total += der
    print(f"{os.path.basename(r)[:-5]}\\t{der:.2f}\\t0.00")
print(f"*** OVERALL ***\\t{total / len(refs):.2f}\\t0.00")
'''

FAKE_METRICS_PY = '''\
import os
import subprocess

SCRIPT_DIR = os.path.abspath(os.path.dirname(__file__))
MDEVAL_BIN = os.path.join(SCRIPT_DIR, "md-eval-22.pl")


def der(ref, sys_):
    cmd = [MDEVAL_BIN, ref, sys_]
    stdout = subprocess.check_output(cmd, stderr=subprocess.STDOUT)
    return float(stdout.decode().split()[-1])
'''

FAKE_MDEVAL_PL = '''\
#!/usr/bin/perl -w
use strict;
local $/;
open(my $a, '<', $ARGV[0]) or die "cannot read $ARGV[0]";
open(my $b, '<', $ARGV[1]) or die "cannot read $ARGV[1]";
my $x = <$a>;
my $y = <$b>;
printf("DER %.2f\\n", $x eq $y ? 0 : 100);
'''

BROKEN_MDEVAL_PL = '''\
#!/usr/bin/perl -w
die "md-eval: broken scorer\\n";
'''

ALWAYS_ZERO_MDEVAL_PL = '''\
#!/usr/bin/perl -w
print "DER 0.00\\n";
'''


def make_fake_dscore(path, mdeval=FAKE_MDEVAL_PL, mode=0o755):
    os.makedirs(os.path.join(path, "scorelib"))
    files = {"score.py": "#!/usr/bin/env python\n" + FAKE_SCORE_PY,
             os.path.join("scorelib", "__init__.py"): "",
             os.path.join("scorelib", "metrics.py"): FAKE_METRICS_PY,
             os.path.join("scorelib", "md-eval-22.pl"): mdeval}
    for name, text in files.items():
        with open(os.path.join(path, name), "w") as f:
            f.write(text)
        os.chmod(os.path.join(path, name), mode if name.endswith((".pl", "score.py")) else 0o644)
    open(os.path.join(path, ".complete"), "w").close()
    return path


def strip_exec_bits(root):
    """What a Kaggle input does to a file: no executable bit."""
    for path, _, files in os.walk(root):
        for name in files:
            os.chmod(os.path.join(path, name), 0o644)


def write_ref(path, fid, n_spk=2):
    turns = [(1.0 + 3 * i, 3.5 + 3 * i, i % n_spk) for i in range(6)]
    write_rttm(path, fid, turns)
    return path


def refs_fixture(tmp, datasets=("voxconverse",)):
    refs = os.path.join(tmp, "refs")
    for ds in datasets:
        for split in ("dev", "test"):
            for i in range(2):
                fid = f"{split}{i}"
                if ds == "voxconverse":
                    write_ref(os.path.join(refs, "voxconverse", split, fid + ".rttm"), fid)
                else:
                    write_ref(os.path.join(refs, "ami", "only_words", "rttms", split,
                                           fid + ".rttm"), fid)
                    uem = os.path.join(refs, "ami", "uems", split, fid + ".uem")
                    os.makedirs(os.path.dirname(uem), exist_ok=True)
                    with open(uem, "w") as f:
                        f.write(f"{fid} 1 0.000 30.000\n")
    return refs


# ---------------------------------------------------------------------------
# 1. A dscore copy without the executable bit still scores
# ---------------------------------------------------------------------------


@needs_perl
def test_direct_call_fails_without_the_executable_bit_as_in_version_8(tmp_path):
    """The root cause: dscore executes md-eval-22.pl, which needs the executable bit."""
    dscore = make_fake_dscore(str(tmp_path / "dscore"))
    strip_exec_bits(dscore)
    ref = write_ref(str(tmp_path / "f.rttm"), "f")
    (tmp_path / "r.scp").write_text(ref + "\n")
    proc = subprocess.run([sys.executable, os.path.join(dscore, "score.py"),
                           "-R", str(tmp_path / "r.scp"), "-S", str(tmp_path / "r.scp")],
                          capture_output=True, text=True, cwd=dscore)
    assert proc.returncode != 0 and "PermissionError" in proc.stderr


@needs_perl
def test_run_dscore_needs_no_executable_bit(tmp_path):
    dscore = make_fake_dscore(str(tmp_path / "dscore"))
    strip_exec_bits(dscore)
    ref = write_ref(str(tmp_path / "f.rttm"), "f")
    other = write_ref(str(tmp_path / "sys" / "f.rttm"), "f", n_spk=1)
    per_file, overall = run_dscore(dscore, [ref], [ref])
    assert overall["DER"] == 0.0 and per_file["f"]["DER"] == 0.0
    assert run_dscore(dscore, [ref], [other])[1]["DER"] == 100.0
    # dscore's own files did not change.
    assert stat.S_IMODE(os.stat(os.path.join(dscore, "scorelib", "md-eval-22.pl")).st_mode) == 0o644


@needs_perl
def test_restored_dscore_copy_gets_mode_755_and_scores(tmp_path):
    inp = tmp_path / "input" / "full-v1-output"
    cache = inp / "diar-cache"
    dscore = make_fake_dscore(str(cache / "refs" / "dscore"))
    np.savez(str(tmp_path / "x.npz"), a=np.zeros(1))
    emb_dir = cache / "full" / "emb" / "ecapa" / "voxconverse_dev"
    emb_dir.mkdir(parents=True)
    shutil.copy(str(tmp_path / "x.npz"), str(emb_dir / "f.npz"))
    strip_exec_bits(str(inp))
    for path, dirs, _ in os.walk(str(inp)):           # Kaggle inputs are read-only
        for d in dirs:
            os.chmod(os.path.join(path, d), 0o555)
    try:
        sources = data.find_caches(str(tmp_path / "input"))
        assert sources == [str(cache)]
        dest = str(tmp_path / "work" / "diar-cache")
        logs = []
        assert data.restore_caches(sources, dest, log=logs.append) == sources
    finally:
        for path, dirs, _ in os.walk(str(inp)):
            for d in dirs:
                os.chmod(os.path.join(path, d), 0o755)
    restored = os.path.join(dest, "refs", "dscore")
    mdeval = os.path.join(restored, "scorelib", "md-eval-22.pl")
    assert stat.S_IMODE(os.stat(mdeval).st_mode) == 0o755
    assert stat.S_IMODE(os.stat(os.path.join(restored, "score.py")).st_mode) == 0o755
    assert stat.S_IMODE(os.stat(os.path.join(restored, "scorelib", "metrics.py")).st_mode) == 0o644
    assert dscore_problems(restored) == []
    assert os.access(os.path.join(dest, "full", "emb", "ecapa", "voxconverse_dev", "f.npz"),
                     os.W_OK)
    ref = write_ref(str(tmp_path / "f.rttm"), "f")
    assert run_dscore(restored, [ref], [ref])[1]["DER"] == 0.0
    assert any("mode 0o755 on 2 programs" in line for line in logs)


def test_restore_warns_when_more_than_one_cache_is_attached(tmp_path):
    for name in ("v6", "v8"):
        (tmp_path / "in" / name / "diar-cache" / "full").mkdir(parents=True)
    logs = []
    data.restore_caches(data.find_caches(str(tmp_path / "in")), str(tmp_path / "work"),
                        log=logs.append)
    assert logs[0].startswith("WARNING: 2 earlier caches are attached")


def dscore_archive(tmp_path):
    src = make_fake_dscore(str(tmp_path / "archive-src" / "dscore-abc"))
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        tar.add(src, arcname="dscore-abc")
    return buf.getvalue()


def test_fetch_dscore_prefers_a_fresh_download(tmp_path, monkeypatch):
    refs = str(tmp_path / "refs")
    cached = make_fake_dscore(os.path.join(refs, "dscore"))
    strip_exec_bits(cached)
    (tmp_path / "refs" / "dscore" / "stale.txt").write_text("from the cache")
    blob = dscore_archive(tmp_path)
    monkeypatch.setattr(data.urllib.request, "urlretrieve",
                        lambda url, dest: open(dest, "wb").write(blob))
    logs = []
    dest = data.fetch_dscore(refs, log=logs.append)
    assert dest == cached and not os.path.exists(os.path.join(dest, "stale.txt"))
    assert os.path.exists(os.path.join(dest, ".complete"))
    assert dscore_problems(dest) == [] or shutil.which("perl") is None
    assert any("fresh copy" in line for line in logs)


def test_fetch_dscore_falls_back_to_the_cached_copy_without_network(tmp_path, monkeypatch):
    refs = str(tmp_path / "refs")
    cached = make_fake_dscore(os.path.join(refs, "dscore"))
    strip_exec_bits(cached)

    def offline(url, dest):
        raise data.urllib.error.URLError("network is off")

    monkeypatch.setattr(data.urllib.request, "urlretrieve", offline)
    monkeypatch.setattr(data, "with_retries", lambda fn, **kw: fn())
    logs = []
    dest = data.fetch_dscore(refs, log=logs.append)
    assert dest == cached
    assert any("using the copy in the cache" in line for line in logs)
    mdeval = os.path.join(dest, "scorelib", "md-eval-22.pl")
    assert stat.S_IMODE(os.stat(mdeval).st_mode) == 0o755


def test_fetch_dscore_without_network_and_without_a_copy_raises(tmp_path, monkeypatch):
    def offline(url, dest):
        raise data.urllib.error.URLError("network is off")

    monkeypatch.setattr(data.urllib.request, "urlretrieve", offline)
    monkeypatch.setattr(data, "with_retries", lambda fn, **kw: fn())
    with pytest.raises(data.urllib.error.URLError):
        data.fetch_dscore(str(tmp_path / "refs"), log=lambda *a: None)


@pytest.mark.skipif(not os.environ.get("DSCORE_DIR"), reason="set DSCORE_DIR to a dscore checkout")
def test_real_dscore_without_executable_bits_scores(tmp_path):
    copy = str(tmp_path / "dscore")
    shutil.copytree(os.environ["DSCORE_DIR"], copy)
    strip_exec_bits(copy)
    ref = write_ref(str(tmp_path / "f.rttm"), "f")
    assert run_dscore(copy, [ref], [ref])[1]["DER"] == 0.0


# ---------------------------------------------------------------------------
# 2. Selections never fall back silently
# ---------------------------------------------------------------------------

B4_RATIO = {"L": 50, "U1": 100, "U2": 600, "deflicker": "emitted", "fallback_threshold": 0.35,
            "eigengap": "ratio"}
B4_NDIFF = {**B4_RATIO, "eigengap": "ndiff"}
CHOSEN = {"B1": {"params": {"threshold": 0.35}}, "B3": {"params": {"threshold": 0.7}}}


def settings(**kw):
    return experiment.Settings(root="r", refs_root="r", dscore_dir="d", **kw)


def fake_cells(monkeypatch):
    monkeypatch.setattr(experiment, "cached_files", lambda *a: ["f1"])
    monkeypatch.setattr(experiment.data, "reference_files", lambda *a: ({"f1": "ref"}, {}))
    monkeypatch.setattr(experiment.data, "save_json", lambda *a: None)


def test_failed_b4_dev_scoring_raises_instead_of_using_the_first_configuration(monkeypatch):
    """Version 8: every dscore call failed; P1, P2 and P3 then used egratio."""
    s = settings(embeddings=("e",), datasets=("voxconverse",), enable_p2=True, enable_p3=True)
    fake_cells(monkeypatch)
    stages = {}
    monkeypatch.setattr(experiment, "_run_stage",
                        lambda name, jobs, *a: stages.setdefault(name, list(jobs)))

    def failing_score(failures, log, root, dscore, refs, emb, ds, split, tag, output, collar,
                      *a):
        failures.add("score", pipeline.score_job_id(emb, ds, split, tag, output, collar), None,
                     "PermissionError: [Errno 13] Permission denied: "
                     "'/kaggle/working/diar-cache/refs/dscore/scorelib/md-eval-22.pl'",
                     log=lambda *x: None)
        return None

    monkeypatch.setattr(experiment, "try_score_config", failing_score)
    selection = {"e": {"voxconverse": dict(CHOSEN)}}
    logs = []
    with pytest.raises(experiment.SelectionError, match="Permission denied"):
        experiment.run_main(s, selection, log=logs.append)
    assert list(stages) == ["B4 dev subset"]            # no P1, P2, P3 or test stage started
    assert "B4" not in selection["e"]["voxconverse"]
    assert any(line.startswith("SELECTION FAILED: the B4 eigen-gap selection") for line in logs)
    assert not any("first B4 configuration" in line and "use" in line for line in logs)


def test_b4_selection_with_one_failed_eigengap_raises(monkeypatch):
    s = settings(embeddings=("e",), datasets=("voxconverse",))
    fake_cells(monkeypatch)

    def score(failures, log, root, dscore, refs, emb, ds, split, tag, *a):
        return None if "egndiff" in tag else {"missing": [], "files": ["f1"],
                                              "overall": {"DER": 10.0}}

    monkeypatch.setattr(experiment, "try_score_config", score)
    with pytest.raises(experiment.SelectionError, match="egndiff"):
        experiment.select_b4(s, {"e": {"voxconverse": dict(CHOSEN)}}, log=lambda *a: None)


def test_b4_selection_with_missing_files_raises(monkeypatch):
    s = settings(embeddings=("e",), datasets=("voxconverse",))
    fake_cells(monkeypatch)
    monkeypatch.setattr(experiment, "try_score_config",
                        lambda *a: {"missing": ["f2"], "files": ["f1"], "overall": {"DER": 1.0}})
    with pytest.raises(experiment.SelectionError, match="1 of 2 files have no system RTTM"):
        experiment.select_b4(s, {"e": {"voxconverse": dict(CHOSEN)}}, log=lambda *a: None)


def test_gated_methods_need_a_dev_selected_b4():
    s = settings()
    for fn in (experiment.backend_params, experiment.p1_configs, experiment.p2_configs,
               experiment.p3_configs):
        with pytest.raises(experiment.SelectionError):
            fn(s, CHOSEN)
    # main_configs for the tests runs does not invent a B4 either.
    with pytest.raises(experiment.SelectionError):
        experiment.main_configs(s, CHOSEN)
    # The set of expected tags (scoring) has the B4 dev runs, but no P1 on a B4
    # that was not dev-selected.
    _, streaming = experiment.main_configs(s, CHOSEN, all_b4=True)
    assert {m for m, _, _ in streaming} == {"B4"}


def test_run_main_needs_the_b1_and_b3_selection():
    with pytest.raises(experiment.SelectionError, match="no B1 selection"):
        experiment.run_main(settings(embeddings=("e",), datasets=("ami",)), {"e": {"ami": {}}})


def test_failed_p1_value_is_logged_and_fails_the_run_at_the_end(monkeypatch):
    s = settings(embeddings=("e",), datasets=("voxconverse",), p1_taus=(0.3, 0.6))
    fake_cells(monkeypatch)
    chosen = {**CHOSEN, "B4": {"params": dict(B4_NDIFF)}}
    _, streaming = experiment.main_configs(s, chosen)
    failures = experiment.Failures()

    def score(f, log, root, dscore, refs, emb, ds, split, tag, *a):
        return None if tag.startswith("P1_thr0.3_") else {"missing": [], "files": ["f1"],
                                                            "overall": {"DER": 5.0}}

    monkeypatch.setattr(experiment, "try_score_config", score)
    logs = []
    best = experiment.select_p1_on_dev(s, "e", "voxconverse", streaming, ["f1"], logs.append,
                                       failures)
    assert best[2]["threshold"] == 0.6
    assert any(line.startswith("WARNING SELECTION FAILED: P1") for line in logs)
    (row,) = failures.rows
    assert row["stage"] == "select" and "incomplete grid" in row["error"]
    with pytest.raises(RuntimeError, match="dev selections failed"):
        failures.check(0.5, log=lambda *a: None)


def test_failed_dev_sweep_stops_the_run(tmp_path, monkeypatch):
    from test_rttm_regressions import build_dev_fixture

    refs, root = build_dev_fixture(str(tmp_path))

    def fake_dscore(dscore_dir, ref_paths, sys_paths, collar=0.25, uem_lines=None):
        if any("B3_thr0.5" in p for p in sys_paths):
            raise DscoreError("ERROR: PermissionError: [Errno 13] Permission denied")
        return {os.path.basename(p)[:-5]: {"DER": 1.0} for p in sys_paths}, {"DER": 1.0}

    monkeypatch.setattr(pipeline, "run_dscore", fake_dscore)
    s = experiment.Settings(root=root, refs_root=refs, dscore_dir="unused",
                            embeddings=("resemblyzer",), datasets=("voxconverse",), n_workers=1,
                            sweeps={"resemblyzer": {"ahc": [0.3, 0.6], "naive": [0.5, 0.7]}})
    with pytest.raises(experiment.SelectionError, match="B3_thr0.5"):
        experiment.run_dev_sweep(s, log=lambda *a: None)


# ---------------------------------------------------------------------------
# 4. Tags of P1, P2 and P3 carry the upstream selection
# ---------------------------------------------------------------------------


def test_gated_tags_carry_the_upstream_selection():
    s = settings()
    ratio = {**CHOSEN, "B4": {"params": dict(B4_RATIO)}}
    ndiff = {**CHOSEN, "B4": {"params": dict(B4_NDIFF)}}
    for fn in (experiment.p1_configs, experiment.p2_configs, experiment.p3_configs):
        a = [experiment.make_tag(m, p) for m, _, p in fn(s, ratio)]
        b = [experiment.make_tag(m, p) for m, _, p in fn(s, ndiff)]
        assert all("_up" in t for t in a + b) and not set(a) & set(b)
    # Another B1 or B3 selection also gives other tags.
    other_b3 = {**ratio, "B3": {"params": {"threshold": 0.75}}}
    assert (experiment.make_tag(*experiment.p2_configs(s, ratio)[0][::2]) !=
            experiment.make_tag(*experiment.p2_configs(s, other_b3)[0][::2]))
    # A tag of version 8 (P1 on egratio, without the stamp) is never expected, so it is
    # not scored and not reused.
    v8 = "P1_thr0.4_fb0.35_sim0.65_RNone_W600_k10_L50_U1100_U2600_dfemitted_egratio"
    sel = {"ecapa": {"voxconverse": ratio}}
    expected = experiment.expected_tags(
        settings(embeddings=("ecapa",), datasets=("voxconverse",)), sel)[("ecapa", "voxconverse")]
    assert v8 not in expected and any(t.startswith(v8 + "_up") for t in expected)


def test_run_method_ignores_the_upstream_stamp():
    pytest.importorskip("spectralcluster")
    X = np.random.default_rng(0).normal(size=(60, 8))
    params = {"backend": "multistage", "L": 20, "U1": 40, "U2": 120, "fallback_threshold": 0.5,
              "threshold": 0.5, "min_similarity": 0.5}
    a = run_method("knn_gated", X, params)
    b = run_method("knn_gated", X, {**params, "upstream": "0123abcd"})
    assert np.array_equal(a.final, b.final) and np.array_equal(a.causal, b.causal)


# ---------------------------------------------------------------------------
# 3. Preflight
# ---------------------------------------------------------------------------


def preflight_fixture(tmp_path, mdeval=FAKE_MDEVAL_PL, n_emb=8):
    refs = refs_fixture(str(tmp_path), datasets=("voxconverse", "ami"))
    root = str(tmp_path / "cache")
    dscore = make_fake_dscore(str(tmp_path / "dscore"), mdeval=mdeval)
    for i in range(n_emb):
        split = ("dev", "test")[i % 2]
        ds = ("voxconverse", "ami")[(i // 2) % 2]
        save_embeddings(pipeline.emb_path(root, "ecapa", ds, split, f"{split}{i // 4}"),
                        np.zeros((2, 4)), np.array([1.0, 1.4]), duration_s=2.0, wall_s=0.1,
                        window_s=1.6, hop_s=0.4)
    return refs, root, dscore


@needs_perl
def test_preflight_passes_with_a_working_scorer(tmp_path):
    refs, root, dscore = preflight_fixture(tmp_path)
    expected = experiment.expected_embedding_count(refs, ("ecapa",), ("voxconverse", "ami"))
    assert expected == 8
    logs = []
    out = experiment.preflight(dscore, refs, root, ("ecapa",), ("voxconverse", "ami"),
                               expected_embeddings=expected, log=logs.append)
    assert out["n_embeddings"] == 8
    assert out["voxconverse_reference_check"]["der_self"] == 0.0
    assert out["ami_reference_check"]["der_one_speaker"] == 100.0
    assert any("as expected: OK" in line for line in logs)


def test_expected_embedding_count_of_the_full_v1_output(monkeypatch):
    counts = {("voxconverse", "dev"): 216, ("voxconverse", "test"): 232, ("ami", "dev"): 18,
              ("ami", "test"): 16}
    monkeypatch.setattr(experiment.data, "reference_files",
                        lambda refs, ds, split: ({str(i): "x" for i in range(counts[ds, split])},
                                                 {}))
    assert experiment.expected_embedding_count("r", ("resemblyzer", "ecapa"),
                                               ("voxconverse", "ami")) == 964
    assert experiment.expected_embedding_count("r", ("resemblyzer", "ecapa"),
                                               ("voxconverse", "ami"), max_files=3) == 24


@needs_perl
@pytest.mark.parametrize("mdeval, match", [(BROKEN_MDEVAL_PL, "dscore failed"),
                                           (ALWAYS_ZERO_MDEVAL_PL, "wrong DER")])
def test_preflight_aborts_on_a_broken_scorer(tmp_path, mdeval, match):
    refs, root, dscore = preflight_fixture(tmp_path, mdeval=mdeval)
    with pytest.raises(experiment.PreflightError, match=match) as err:
        experiment.preflight(dscore, refs, root, ("ecapa",), ("voxconverse",),
                             log=lambda *a: None)
    assert "Do not start the long run" in str(err.value)


def test_preflight_aborts_on_missing_executable_bits_or_scorer_files(tmp_path):
    refs, root, dscore = preflight_fixture(tmp_path)
    strip_exec_bits(dscore)                    # a restored copy without the chmod
    with pytest.raises(experiment.PreflightError, match="no executable bit"):
        experiment.preflight(dscore, refs, root, ("ecapa",), ("voxconverse",),
                             log=lambda *a: None)
    os.remove(os.path.join(dscore, "scorelib", "md-eval-22.pl"))
    with pytest.raises(experiment.PreflightError, match="missing file"):
        experiment.preflight(dscore, refs, root, ("ecapa",), ("voxconverse",),
                             log=lambda *a: None)


@needs_perl
def test_preflight_aborts_on_a_wrong_embedding_count(tmp_path):
    refs, root, dscore = preflight_fixture(tmp_path, n_emb=6)
    with pytest.raises(experiment.PreflightError, match="6 embedding files, expected 8"):
        experiment.preflight(dscore, refs, root, ("ecapa",), ("voxconverse", "ami"),
                             expected_embeddings=8, log=lambda *a: None)
    # Without an attached cache there is no count check.
    experiment.preflight(dscore, refs, root, ("ecapa",), ("voxconverse", "ami"),
                         log=lambda *a: None)


@needs_perl
def test_preflight_scores_a_cached_b1_dev_file_and_compares_the_cached_score(tmp_path):
    refs, root, dscore = preflight_fixture(tmp_path)
    tag_dir = pipeline.sys_dir(root, "ecapa", "voxconverse", "dev", "B1_thr0.5")
    os.makedirs(os.path.join(tag_dir, "final"))
    shutil.copy(os.path.join(refs, "voxconverse", "dev", "dev0.rttm"),
                os.path.join(tag_dir, "final", "dev0.rttm"))
    score = os.path.join(root, "scores", "ecapa", "voxconverse_dev", "B1_thr0.5",
                         "final_collar0.25.json")
    data.save_json(score, {"per_file": {"dev0": {"DER": 0.0}}})
    out = experiment.preflight(dscore, refs, root, ("ecapa",), ("voxconverse",),
                               log=lambda *a: None)
    assert out["cached_b1_check"]["der"] == 0.0 and out["cached_b1_check"]["cached_der"] == 0.0
    data.save_json(score, {"per_file": {"dev0": {"DER": 12.0}}})
    with pytest.raises(experiment.PreflightError, match="cached score has 12.00"):
        experiment.preflight(dscore, refs, root, ("ecapa",), ("voxconverse",),
                             log=lambda *a: None)


def test_failed_p3_selection_does_not_fail_the_version():
    """Kaggle attaches only versions without an error, so the extras must not fail a version."""
    failures = experiment.Failures()
    failures.add("select", "ecapa/ami_dev/P3-selection", None, "no complete value", log=lambda *a: None)
    failures.add("select", "ecapa/voxconverse_dev/P2-selection", None, "incomplete grid",
                 log=lambda *a: None)
    logs = []
    failures.check(1.0, log=logs.append)
    assert any(line.startswith("EXTRAS INCOMPLETE: 2 dev selections") for line in logs)
    assert len(failures.rows) == 2   # still in failures.csv
    failures.add("select", "ecapa/ami_dev/P1-selection", None, "incomplete grid", log=lambda *a: None)
    with pytest.raises(RuntimeError, match="1 dev selections failed"):
        failures.check(1.0, log=lambda *a: None)
