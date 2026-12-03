"""Tests of tools/analyze_results.py on the QUICK run quick-v5 and on synthetic results.

The synthetic results come from tools/make_synthetic_results.py. Each
scenario has known effects, so the statistics and the framing are known.
"""

import json
import os
import shutil
import subprocess
import sys
import zipfile

import numpy as np
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import analyze_results as ar  # noqa: E402
import make_synthetic_results as synth  # noqa: E402

QUICK_V5 = os.path.join(REPO, "kaggle", "runs", "quick-v5", "results")
N_BOOT = 2000   # fewer resamples than the default 10,000, to keep the tests fast
OUTPUTS = ("tables.md", "tables.tex", "stats.json", "stats.csv", "verdict.md")
FIGURES = ("fig_tradeoff", "fig_threshold_dev", "fig_paired_p1_b4")


def run(tmp_path, scenario, p2=False, figures=False, seed=0, name=None, p3=False):
    src = synth.make(scenario, str(tmp_path / (name or f"in_{scenario}")), with_p2=p2,
                     with_p3=p3)
    out = str(tmp_path / f"out_{name or scenario}")
    return src, ar.analyze(src, out, n_boot=N_BOOT, seed=seed, figures=figures)


# ---------------------------------------------------------------------------
# Real results: the QUICK run quick-v5 (older schema without p1_selection)
# ---------------------------------------------------------------------------


def test_quick_v5_gives_every_output(tmp_path):
    out = str(tmp_path / "q5")
    res = ar.analyze(QUICK_V5, out, n_boot=N_BOOT, figures=True)
    for name in OUTPUTS:
        assert os.path.getsize(os.path.join(out, name)) > 0, name
    for name in FIGURES:
        for ext in ("png", "pdf"):
            assert os.path.getsize(os.path.join(out, f"{name}.{ext}")) > 0
    # Same P1 selection as the * rows of quick-v5/results/summary.md.
    sel = res["selection"]
    assert sel["resemblyzer"]["voxconverse"]["P1"]["threshold"] == 0.6
    assert sel["resemblyzer"]["ami"]["P1"]["threshold"] == 0.8
    assert sel["ecapa"]["ami"]["P1"]["threshold"] == 0.6
    assert sel["ecapa"]["ami"]["B3"]["tag"] == "B3_thr0.15"
    verdict = open(os.path.join(out, "verdict.md")).read()
    assert "QUICK run" in verdict and "not reliable" in verdict
    # P1 vs B4 on 3 files per test set, with the compute ratio.
    st = ar.find_stat(res["stats"], "ecapa", "voxconverse", "P1", "B4")
    assert st["n_files"] == 3 and st["cost_ratio_b_over_a"] > 4


def test_zip_input_gives_the_same_tables(tmp_path):
    z = str(tmp_path / "results.zip")
    with zipfile.ZipFile(z, "w") as f:
        for name in ("results.json", "per_file.csv"):
            f.write(os.path.join(QUICK_V5, name), "results/" + name)
    a = ar.analyze(QUICK_V5, str(tmp_path / "a"), n_boot=200, figures=False)
    b = ar.analyze(z, str(tmp_path / "b"), n_boot=200, figures=False)
    assert a["framing"] == b["framing"]
    ta = open(tmp_path / "a" / "tables.md").read().split("\n", 3)[3]
    tb = open(tmp_path / "b" / "tables.md").read().split("\n", 3)[3]
    assert ta == tb


# ---------------------------------------------------------------------------
# Synthetic results: the framing rules
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("scenario", ["F1", "F2", "F3", "F4"])
def test_synthetic_scenario_gives_its_framing(tmp_path, scenario):
    _, res = run(tmp_path, scenario)
    assert res["framing"] == scenario
    verdict = open(os.path.join(res["out"], "verdict.md")).read()
    assert f"**{scenario}**" in verdict


def test_f1_claims_and_statistics(tmp_path):
    _, res = run(tmp_path, "F1", figures=True)
    for c in res["cells"]:
        assert c["claim_a"] and c["claim_b"] == "beats"
        st = c["p1_b4"]
        # The scenario has P1 = B4 + 0.1 points (plus noise): the estimate is close.
        assert abs(st["mean_diff"] - 0.1) < 0.15
        assert st["ci_low"] < st["mean_diff"] < st["ci_high"]
        assert st["ci_high"] <= ar.CLAIM_A_MAX_DER_DELTA
        assert 5.5 < st["cost_ratio_b_over_a"] < 8.0
        assert st["cost_ratio_ci_low"] <= st["cost_ratio_b_over_a"] <= st["cost_ratio_ci_high"]
        assert st["n_files"] == synth.N_FILES[(c["dataset"], "test")]
    for name in FIGURES:
        assert os.path.exists(os.path.join(res["out"], name + ".pdf"))


def test_f2_with_p2_reports_the_contingency_method(tmp_path):
    _, res = run(tmp_path, "F2", p2=True)
    assert res["framing"] == "F2"
    p2_b3 = ar.find_stat(res["stats"], "ecapa", "ami", "P2", "B3")
    assert p2_b3 is not None and p2_b3["outcome"] == "ties"
    assert res["selection"]["ecapa"]["ami"]["P2"]["threshold"] == 0.6
    verdict = open(os.path.join(res["out"], "verdict.md")).read()
    assert "## P2 (contingency method)" in verdict
    assert "P2 kNN-gated" in ar.METHOD_LABEL["P2"]
    assert "P2" in open(os.path.join(res["out"], "tables.md")).read()


def test_p3_ablation_is_compared_with_p1(tmp_path):
    """Synthetic P3 is 1 point worse than P1: P1 beats P3, in the tables, stats and figures."""
    _, res = run(tmp_path, "F1", p2=True, p3=True, figures=True)
    assert res["framing"] == "F1"           # P3 does not change the framing rules
    for emb in ("resemblyzer", "ecapa"):
        for ds in ("voxconverse", "ami"):
            st = ar.find_stat(res["stats"], emb, ds, "P1", "P3")
            assert st["outcome"] == "beats" and abs(st["mean_diff"] + 1.0) < 0.2
            assert ar.find_stat(res["stats"], emb, ds, "P3", "B4") is not None
            # P3 gate grid = B3 threshold + margins; the best is B3 threshold + 0.1.
            gate = res["selection"][emb][ds]["P3"]["threshold"]
            assert gate == pytest.approx(synth.NAIVE_T[emb] + 0.1)
    out = res["out"]
    verdict = open(os.path.join(out, "verdict.md")).read()
    assert "## P3 (ablation: does the kNN vote matter?)" in verdict
    assert "P1 beats P3" in verdict
    tables = open(os.path.join(out, "tables.md")).read()
    assert "P3 gate similarity on the dev subset" in tables and "| P1 - P3 |" in tables
    for name in ("fig_paired_p1_p3", "fig_threshold_dev_p3", "fig_threshold_dev_p2"):
        assert os.path.exists(os.path.join(out, name + ".png"))


def test_f3_names_the_failing_cells(tmp_path):
    _, res = run(tmp_path, "F3")
    by_ds = {(c["embedding"], c["dataset"]): c["claim_a"] for c in res["cells"]}
    assert by_ds[("ecapa", "voxconverse")] and not by_ds[("ecapa", "ami")]


def test_selection_never_looks_at_test(tmp_path):
    """Make the vote threshold 0.9 the best on test: the tables still use the dev choice 0.6."""
    src = synth.make("F1", str(tmp_path / "in"))
    path = os.path.join(src, "results.json")
    with open(path) as f:
        results = json.load(f)
    for c in results["configs"]:
        if c["method"] == "P1" and c["split"] == "test" and c["params"]["threshold"] == 0.9:
            c["der"] = 0.0
    with open(path, "w") as f:
        json.dump(results, f)
    res = ar.analyze(src, str(tmp_path / "out"), n_boot=200, figures=False)
    for emb in ("resemblyzer", "ecapa"):
        for ds in ("voxconverse", "ami"):
            assert res["selection"][emb][ds]["P1"]["threshold"] == 0.6


def test_stored_p1_selection_wins_over_the_computed_one(tmp_path):
    src = synth.make("F1", str(tmp_path / "in"))
    path = os.path.join(src, "results.json")
    with open(path) as f:
        results = json.load(f)
    tag = next(c["tag"] for c in results["configs"] if c["method"] == "P1"
               and c["params"]["threshold"] == 0.5)
    results["p1_selection"] = {"ecapa": {"ami": {"tag": tag, "threshold": 0.5,
                                                 "dev_causal_der": 1.0, "grid_edge": None}}}
    with open(path, "w") as f:
        json.dump(results, f)
    res = ar.analyze(src, str(tmp_path / "out"), n_boot=200, figures=False)
    assert res["selection"]["ecapa"]["ami"]["P1"]["tag"] == tag
    assert res["selection"]["ecapa"]["voxconverse"]["P1"]["threshold"] == 0.6


def test_missing_p1_results_are_reported_not_guessed(tmp_path):
    src = synth.make("F1", str(tmp_path / "in"))
    path = os.path.join(src, "results.json")
    with open(path) as f:
        results = json.load(f)
    results["configs"] = [c for c in results["configs"]
                          if not (c["method"] == "P1" and c["dataset"] == "ami")]
    with open(path, "w") as f:
        json.dump(results, f)
    res = ar.analyze(src, str(tmp_path / "out"), n_boot=200, figures=False)
    ami = [c for c in res["cells"] if c["dataset"] == "ami"]
    assert all(c["claim_a"] is None for c in ami)
    verdict = open(os.path.join(res["out"], "verdict.md")).read()
    assert "not decidable" in verdict


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------


def rows(ders, cpus=None, n_emb=100):
    cpus = cpus if cpus is not None else [1.0] * len(ders)
    return {f"f{i}": {"der": d, "cpu_ms_total": c, "n_embeddings": n_emb}
            for i, (d, c) in enumerate(zip(ders, cpus))}


def test_paired_stats_known_values():
    rng = np.random.default_rng(1)
    b = rng.uniform(10, 20, 50)
    a = b + 1.0 + rng.normal(0, 0.2, 50)
    st = ar.paired_stats(rows(a, cpus=[10.0] * 50), rows(b, cpus=[60.0] * 50), n_boot=4000)
    assert st["n_files"] == 50
    assert st["mean_diff"] == pytest.approx(np.mean(a - b))
    assert st["ci_low"] < st["mean_diff"] < st["ci_high"]
    assert 0.85 < st["ci_low"] and st["ci_high"] < 1.15
    assert st["wilcoxon_p"] < 1e-6
    assert st["cost_ratio_b_over_a"] == pytest.approx(6.0)
    assert st["cpu_ms_step_a"] == pytest.approx(0.1) and st["cpu_ms_step_b"] == pytest.approx(0.6)
    assert ar.outcome(st) == "loses"


def test_paired_stats_use_only_common_files_and_a_fixed_seed():
    a = rows([1.0, 2.0, 3.0, 4.0])
    b = rows([1.5, 2.5, 3.5])
    st = ar.paired_stats(a, b, n_boot=500, seed=3)
    assert (st["n_files"], st["n_only_a"], st["n_only_b"]) == (3, 1, 0)
    again = ar.paired_stats(a, b, n_boot=500, seed=3)
    assert (st["ci_low"], st["ci_high"]) == (again["ci_low"], again["ci_high"])
    assert ar.outcome(st) == "beats"


def test_wilcoxon_matches_scipy_and_handles_ties():
    from scipy.stats import wilcoxon
    d = np.random.default_rng(2).normal(0.3, 1.0, 30)
    assert ar.wilcoxon_p(d) == pytest.approx(wilcoxon(d).pvalue)
    assert ar.wilcoxon_p(np.zeros(5)) == 1.0
    assert ar.wilcoxon_p([0.4]) is None


def test_outcome_from_the_ci():
    assert ar.outcome({"n_files": 5, "ci_low": -2.0, "ci_high": -0.1}) == "beats"
    assert ar.outcome({"n_files": 5, "ci_low": 0.1, "ci_high": 2.0}) == "loses"
    assert ar.outcome({"n_files": 5, "ci_low": -0.1, "ci_high": 0.1}) == "ties"
    assert ar.outcome(None) is None


def test_same_seed_gives_identical_statistics(tmp_path):
    src = synth.make("F3", str(tmp_path / "in"))
    a = ar.analyze(src, str(tmp_path / "a"), n_boot=500, seed=7, figures=False)
    b = ar.analyze(src, str(tmp_path / "b"), n_boot=500, seed=7, figures=False)
    assert open(tmp_path / "a" / "stats.csv").read() == open(tmp_path / "b" / "stats.csv").read()
    assert a["framing"] == b["framing"]


# ---------------------------------------------------------------------------
# LaTeX output
# ---------------------------------------------------------------------------


def test_latex_is_plain_tabular(tmp_path):
    _, res = run(tmp_path, "F2", p2=True)
    tex = open(os.path.join(res["out"], "tables.tex")).read()
    for cmd in (r"\toprule", r"\midrule", r"\bottomrule", r"\usepackage", "\u2020", "\u00d7"):
        assert cmd not in tex
    assert tex.count(r"\begin{tabular}") == tex.count(r"\end{tabular}") >= 6
    assert tex.count("{") == tex.count("}")
    assert all(ord(ch) < 128 for ch in tex)
    assert r"$^\dagger$" in tex and r"\hline" in tex
    assert "Table 1:" not in tex  # LaTeX numbers the captions itself


def test_latex_compiles(tmp_path):
    if shutil.which("pdflatex") is None:
        pytest.skip("pdflatex is not installed")
    _, res = run(tmp_path, "F1", p2=True, p3=True)
    doc = tmp_path / "main.tex"
    doc.write_text("\\documentclass[10pt,twocolumn]{article}\n\\begin{document}\n"
                   f"\\input{{{os.path.join(res['out'], 'tables.tex')}}}\n\\end{{document}}\n")
    proc = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                           "main.tex"], cwd=tmp_path, capture_output=True, text=True,
                          timeout=120)
    assert proc.returncode == 0, proc.stdout[-2000:]
    assert (tmp_path / "main.pdf").exists()


def test_command_line(tmp_path):
    src = synth.make("F1", str(tmp_path / "in"))
    proc = subprocess.run([sys.executable, os.path.join(REPO, "tools", "analyze_results.py"),
                           src, "--out", str(tmp_path / "out"), "--n-boot", "200",
                           "--no-figures"], capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stderr
    assert "framing: F1" in proc.stdout


def test_b2_and_b4_tables_use_the_dev_selected_b4_not_the_longest_tag():
    """After full-v2, version 8: the tables follow the B4 dev selection, never a guess."""
    def row(m, tag, eg):
        return {"embedding": "ecapa", "dataset": "ami", "split": "test", "tag": tag,
                "output": "final", "collar": 0.25, "method": m, "der": 10.0,
                "params": {"fallback_threshold": 0.5, "eigengap": eg}}
    b4_ndiff = "B4_fb0.5_L50_U1100_U2600_dfemitted_egndiff"
    configs = [row("B4", "B4_fb0.5_L50_U1100_U2600_dfemitted_egratio", "ratio"),
               row("B4", b4_ndiff, "ndiff"),
               row("B2", "B2_fb0.5_turntodiarize_egratio", "ratio"),
               row("B2", "B2_fb0.5_turntodiarize_egndiff", "ndiff")]
    selection = {"ecapa": {"ami": {
        "B1": {"tag": "B1_thr0.5", "params": {"threshold": 0.5}},
        "B4": {"tag": b4_ndiff, "params": {"eigengap": "ndiff"}}}}}
    sel, _ = ar.select_settings(ar.Index({"configs": configs, "selection": selection}, []))
    assert sel["ecapa"]["ami"]["B4"]["tag"] == b4_ndiff
    assert sel["ecapa"]["ami"]["B2"]["tag"] == "B2_fb0.5_turntodiarize_egndiff"
    # The selected B4 has no test result: a warning, and no guess.
    sel2, warnings = ar.select_settings(ar.Index({"configs": configs[:1] + configs[2:3],
                                                  "selection": selection}, []))
    assert "B4" not in sel2["ecapa"]["ami"] and any("no B4 test result" in w for w in warnings)


FULL_V2_MERGED = os.path.join(REPO, "kaggle", "runs", "full-v2-merged", "results")


def _check_star_at_curve_minimum(idx, sel, methods):
    """Each dev-sweep panel: the star is at the minimum of the plotted (pooled) curve."""
    n_panels = 0
    for m in methods:
        for emb in idx.embeddings():
            for ds in idx.datasets():
                d = ar.dev_sweep_figure_data(idx, sel, emb, ds, m)
                if d is None:
                    continue
                n_panels += 1
                s = d["selected"]
                assert s is not None, (m, emb, ds)
                assert s["der"] == pytest.approx(min(d["der"])), (m, emb, ds)
                i = d["threshold"].index(s["threshold"])
                assert d["der"][i] == s["der"]
                # The plotted curve is the pooled DER, the value of the "DER pooled" column.
                for tau, der in zip(d["threshold"], d["der"]):
                    tag = [p["tag"] for p in ar.dev_sweep(idx, sel, emb, ds, m)
                           if p["threshold"] == tau][0]
                    assert der == idx.config(emb, ds, "dev", tag, "causal")["der"]
                # B3 has no pooled dev value on the subset: always the file mean.
                if "B3" in d["references"]:
                    assert d["references"]["B3"]["kind"] == "file mean"
    return n_panels


def test_dev_sweep_figure_star_is_at_the_minimum_synthetic(tmp_path):
    src = synth.make("F1", str(tmp_path / "in"), with_p2=True, with_p3=True)
    idx = ar.Index(*ar.load(src))
    sel, _ = ar.select_settings(idx)
    assert _check_star_at_curve_minimum(idx, sel, ("P1", "P2", "P3")) > 0


@pytest.mark.skipif(not os.path.exists(os.path.join(FULL_V2_MERGED, "results.json")),
                    reason="no full-v2-merged results")
def test_dev_sweep_figure_star_is_at_the_minimum_full_v2_merged():
    """In full-v2-merged, the file-mean curve has its minimum at another threshold in
    some panels (for example P1, AMI, Resemblyzer). The pooled curve does not."""
    idx = ar.Index(*ar.load(FULL_V2_MERGED))
    sel, _ = ar.select_settings(idx)
    assert _check_star_at_curve_minimum(idx, sel, ("P1", "P2", "P3")) == 12
    d = ar.dev_sweep_figure_data(idx, sel, "resemblyzer", "ami", "P1")
    assert d["references"]["B4"]["kind"] == "pooled"


# ---------------------------------------------------------------------------
# v3 experiments: P4, B5, P5, the derived sets, CLAIM-C, CLAIM-D, CLAIM-E, regime, E5
# ---------------------------------------------------------------------------


def test_v3_claims_on_synthetic_results(tmp_path):
    """The known v3 effects of make_synthetic_results.py --v3 give the known verdict."""
    src = synth.make("F1", str(tmp_path / "in"), with_p3=True, with_v3=True)
    res = ar.analyze(src, str(tmp_path / "out"), n_boot=N_BOOT, figures=True)
    assert res["framing"] == "F1"            # the hop-1 rules do not change
    assert {c["embedding"] for c in res["cells"]} == {"resemblyzer", "ecapa"}
    g = res["v3"]["groups"]
    assert {k for k in g} == {(b, f) for b in ("resemblyzer", "ecapa") for f in (1, 4, 8)}
    assert [k for k, v in g.items() if v["claim_c"]] == [("ecapa", 4)]
    assert all(v["claim_c"] is False for k, v in g.items() if k != ("ecapa", 4))
    assert {k: v["claim_d"] for k, v in g.items()} == {
        ("resemblyzer", 1): None, ("ecapa", 1): None, ("resemblyzer", 4): True,
        ("ecapa", 4): True, ("resemblyzer", 8): False, ("ecapa", 8): True}
    assert {k: v["regime"] for k, v in g.items()} == {
        k: k[1] != 8 for k in g}
    for c in res["v3"]["cells"]:
        assert c["claim_e"] == ("ties" if c["embedding"] == "ecapa_h8" else "beats")
        assert c["p5"]["period"] == 4 and abs(c["p5_test_recluster"] - 0.25) < 0.01
        d = c["p4_b5"]
        if c["hop_factor"] > 1:
            assert 5.5 < d["cost_ratio_b_over_a"] < 8.0
        else:
            assert d is None
    assert res["v3"]["headline"] == "gated AHC"
    assert res["v3"]["main_hop"] == {"resemblyzer": 8, "ecapa": 8}
    sel = res["selection"]
    assert sel["ecapa_h4"]["ami"]["P4"]["threshold"] == 0.6
    assert sel["ecapa_h4"]["ami"]["B5"]["tag"] == "B5_ahc_threshold0.8_history600"
    assert "B5" not in sel["ecapa"]["ami"] and "B2" not in sel["ecapa_h8"]["voxconverse"]
    out = res["out"]
    verdict = open(os.path.join(out, "verdict.md")).read()
    for text in ("## v3: gated AHC", "**Lead with gated AHC (CLAIM-D).**",
                 "ECAPA, 1.6 s hop", "Main setting for ECAPA: hop 3.2 s",
                 "CLAIM-C (a reported result; cite Zhang et al. 2022): holds for ECAPA, 1.6 s hop",
                 "| ECAPA, 3.2 s hop | AMI |"):
        assert text in verdict, text
    tables = open(os.path.join(out, "tables.md")).read()
    for text in ("Causal DER and CPU against the embedding hop (E2)", "Label stability (E5)",
                 "P4 vote threshold on the dev subset", "| P4 - B5 |", "| P1 - P5 |",
                 "Table 3: VoxConverse test, Resemblyzer, 1.6 s hop embeddings"):
        assert text in tables, text
    # E5: the known label changes per minute (half of them spurious).
    idx = ar.Index(*ar.load(src))
    t = ar.stability_table(idx, sel, 1)
    rows = {(r[1], r[2]): r for r in t.rows if r[0] == "VoxC."}
    assert abs(float(rows[("ECAPA 1.6s", "B3 online")][3]) - 4.0) < 0.1
    assert abs(float(rows[("ECAPA 1.6s", "P4 gated AHC{star}")][3]) - 2.0) < 0.1
    assert abs(float(rows[("ECAPA 1.6s", "B5 str. AHC")][5]) - 50.0) < 2.0
    # The figures keep the hop-1 panels only.
    for name in FIGURES:
        assert os.path.exists(os.path.join(out, name + ".png"))
    tex = open(os.path.join(out, "tables.tex")).read()
    assert tex.count(r"\begin{tabular}") == tex.count(r"\end{tabular}")
    assert all(ord(ch) < 128 for ch in tex)


def test_v3_headline_falls_back_to_f3_when_claim_d_fails(tmp_path):
    src = synth.make("F1", str(tmp_path / "in"), with_p3=True, with_v3=True)
    path = os.path.join(src, "per_file.csv")
    import csv
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r["method"] == "B5":
            r["der"] = str(float(r["der"]) - 3.0)       # B5 much better than P4
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    res = ar.analyze(src, str(tmp_path / "out"), n_boot=500, figures=False)
    assert res["v3"]["headline"] == "present framing (F3)" and not res["v3"]["claim_d"]
    verdict = open(os.path.join(res["out"], "verdict.md")).read()
    assert "**CLAIM-D fails everywhere.** Keep the present framing (F3)." in verdict


def test_results_without_v3_have_no_v3_section(tmp_path):
    _, res = run(tmp_path, "F1", p3=True)
    assert res["v3"]["cells"] == [] and res["v3"]["headline"] is None
    assert "## v3" not in open(os.path.join(res["out"], "verdict.md")).read()
    tables = open(os.path.join(res["out"], "tables.md")).read()
    assert "(E2)" not in tables and "(E5)" not in tables


def test_v3_paper_names_and_embedding_labels(tmp_path):
    src = synth.make("F1", str(tmp_path / "in"), with_p3=True, with_v3=True)
    proc = subprocess.run([sys.executable, os.path.join(REPO, "tools", "analyze_results.py"),
                           src, "--out", str(tmp_path / "out"), "--n-boot", "200",
                           "--no-figures", "--paper-names"], capture_output=True, text=True,
                          timeout=300)
    assert proc.returncode == 0, proc.stderr
    tables = open(tmp_path / "out" / "tables.md").read()
    for name in ("kNN-gated AHC", "Streaming AHC", "Fixed sched.", "ECAPA 3.2s"):
        assert name in tables, name
    assert ar.parse_embedding("ecapa_h8") == ("ecapa", 8)
    assert ar.parse_embedding("resemblyzer") == ("resemblyzer", 1)
    ar.register_embedding("ecapa_h4")
    assert ar.EMBEDDING_LABEL["ecapa_h4"] == "ECAPA, 1.6 s hop"


def test_claim_f_against_the_fixed_timers(tmp_path):
    """P6 (8.6): a claim only against a timer that re-clusters at least as often as the gate."""
    src = synth.make("F1", str(tmp_path / "in"), with_p3=True, with_v3=True, with_p6=True)
    res = ar.analyze(src, str(tmp_path / "out"), n_boot=N_BOOT, figures=False)
    rows = res["claim_f"]
    sets = {"resemblyzer", "ecapa", "resemblyzer_h4", "resemblyzer_h8", "ecapa_h4", "ecapa_h8"}
    assert len(rows) == len(sets) * 2 * 6            # sets x datasets x (3 timers x 2 back ends)
    for r in rows:
        assert r["a"] == ("P4" if r["b"].endswith("AHC") else "P1")
        assert r["eligible"] == (r["timer_s"] == 60)
        if r["timer_s"] == 60:
            assert r["claim_f"] == ("loses" if r["a"] == "P4" else "beats")
        else:
            assert r["claim_f"] is None and r.get("cost_ratio_b_over_a") is not None
    assert {r["period"] for r in rows if r["embedding"] == "ecapa_h8"} == {19, 38, 94}
    verdict = open(os.path.join(res["out"], "verdict.md")).read()
    assert "## CLAIM-F: the gate against fixed timers" in verdict
    assert "no claim (the timer re-clusters less)" in verdict
    assert ("CLAIM-F holds for: Resemblyzer, P1; Resemblyzer, 1.6 s hop, P1; Resemblyzer, "
            "3.2 s hop, P1; ECAPA, P1; ECAPA, 1.6 s hop, P1; ECAPA, 3.2 s hop, P1 (24 of 72")\
        in verdict
    stats = open(os.path.join(res["out"], "stats.csv")).read()
    assert "claim_f" in stats.splitlines()[0] and "P6 300 s AHC" in stats
    tables = open(os.path.join(res["out"], "tables.md")).read()
    assert "| P1 - P6 60 s MS |" in tables


def test_wespeaker_is_a_base_set_outside_the_framing_rules():
    configs = [{"embedding": e, "dataset": "ami", "split": "test", "tag": "B1_thr0.5",
                "output": "final", "collar": 0.25, "method": "B1", "der": 1.0}
               for e in ("wespeaker", "ecapa", "wespeaker_h4", "resemblyzer")]
    idx = ar.Index({"configs": configs}, [])
    assert idx.embeddings() == ["resemblyzer", "ecapa", "wespeaker", "wespeaker_h4"]
    assert idx.embeddings(hop1=True) == ["resemblyzer", "ecapa", "wespeaker"]
    assert idx.embeddings(framing=True) == ["resemblyzer", "ecapa"]
    assert ar.EMBEDDING_LABEL["wespeaker_h4"] == "WeSpeaker, 1.6 s hop"


def test_dev_ties_go_to_the_lowest_threshold_as_in_the_run(tmp_path):
    """Regression (S2, Kaggle version 12): the report stored the vote threshold 0.15 where
    the run had selected 0 (the same dev DER); only 0 ran on test, so the v3 table showed
    "no data". The analysis now breaks a tie as the run does (the lowest threshold)."""
    import csv
    src = synth.make("F1", str(tmp_path / "in"), with_p3=True, with_v3=True)
    path = os.path.join(src, "results.json")
    with open(path) as f:
        results = json.load(f)
    cell = ("ecapa_h4", "ami")

    def p4(c, tau):
        return (c["method"] == "P4" and (c["embedding"], c["dataset"]) == cell
                and c["params"]["threshold"] == tau)

    best = next(c for c in results["configs"] if p4(c, 0.6) and c["split"] == "dev"
                and c["output"] == "causal" and c["collar"] == 0.25)
    low = next(c for c in results["configs"] if p4(c, 0.3) and c["split"] == "dev"
               and c["output"] == "causal" and c["collar"] == 0.25)
    low["der"] = best["der"]                     # a tie on dev
    stale = best["tag"]
    # Only the lower threshold ran on test (the run selected it).
    results["configs"] = [c for c in results["configs"]
                          if not (c["method"] == "P4" and (c["embedding"], c["dataset"]) == cell
                                  and c["split"] == "test" and c["tag"] != low["tag"])]
    results["p4_selection"] = {"ecapa_h4": {"ami": {"tag": stale, "threshold": 0.6,
                                                     "dev_causal_der": best["der"]}}}
    with open(path, "w") as f:
        json.dump(results, f)
    pf = os.path.join(src, "per_file.csv")
    with open(pf) as f:
        rows = list(csv.DictReader(f))
    rows = [r for r in rows if not (r["method"] == "P4" and r["embedding"] == cell[0]
                                    and r["dataset"] == cell[1] and r["split"] == "test"
                                    and r["tag"] != low["tag"])]
    with open(pf, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    res = ar.analyze(src, str(tmp_path / "out"), n_boot=500, figures=False)
    chosen = res["selection"]["ecapa_h4"]["ami"]["P4"]
    assert chosen["tag"] == low["tag"] and chosen["tie_fixed"] == stale
    c = [x for x in res["v3"]["cells"] if (x["embedding"], x["dataset"]) == cell][0]
    assert c["claim_c"] is not None and c["claim_d"] is not None and c["p4_b5"]["n_files"] == 16
    assert any("ties on dev with" in w for w in res["warnings"])
    # No cell with results shows "no data" (hop 1 has no B5 by design, 8.4).
    verdict = open(os.path.join(res["out"], "verdict.md")).read()
    for line in verdict.splitlines():
        if line.startswith("| ECAPA, 1.6 s hop | AMI |"):
            assert "no data" not in line
    # B2 does not run for the derived sets: no warning about it.
    assert not any("B2 is left out" in w for w in res["warnings"])
