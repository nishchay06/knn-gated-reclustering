"""Tests of tools/merge_results.py (P3 of full-v2b into the results of full-v2)."""
import copy
import csv
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import merge_results  # noqa: E402
from diar.experiment import upstream_stamp  # noqa: E402

HEADER = ["embedding", "dataset", "split", "method", "tag", "output", "collar", "file_id", "der"]
B4P = {"L": 50, "U1": 100, "U2": 600, "deflicker": "emitted", "fallback_threshold": 0.8,
       "eigengap": "ratio"}
SEL = {"ecapa": {"ami": {"B1": {"tag": "B1_thr0.8", "params": {"threshold": 0.8}},
                         "B3": {"tag": "B3_thr0.15", "params": {"threshold": 0.15}},
                         "B4": {"tag": "B4_fb0.8_egratio", "params": B4P}}}}
UP = upstream_stamp(SEL["ecapa"]["ami"], "P3")


def row(method, tag, der="10.0", split="test"):
    return dict(zip(HEADER, ["ecapa", "ami", split, method, tag, "causal", "0.25", "f1", der]))


def write(path, results, rows):
    os.makedirs(path)
    with open(os.path.join(path, "results.json"), "w") as f:
        json.dump(results, f)
    with open(os.path.join(path, "per_file.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER)
        w.writeheader()
        w.writerows(rows)
    return str(path)


def results(method_rows, p3=None, failed=()):
    return {"created_utc": "x", "selection": copy.deepcopy(SEL), "environment": {"cpu_model": "c"},
            "configs": [{"method": m, "tag": t} for m, t in method_rows],
            "streaming_comparison": [{"method": m, "tag": t} for m, t in method_rows],
            "p3_selection": p3 or {}, "failed": list(failed), "grid_warnings": []}


def runs(tmp_path, extra_hash=None):
    extra_hash = extra_hash or UP
    base_rows = [row("B4", "B4_fb0.8_egratio"), row("P1", "P1_thr0.5_upab12"),
                 row("P3", "P3_thr0.15_upab12", split="dev")]
    base = write(tmp_path / "base", results(
        [("B4", "B4_fb0.8_egratio"), ("P1", "P1_thr0.5_upab12"), ("P3", "P3_thr0.15_upab12")],
        failed=[{"stage": "select", "job_id": "ecapa/ami_dev/P3-selection", "file_id": "",
                 "error": "no complete value"}]), base_rows)
    tag = f"P3_thr0.2_up{extra_hash}"
    extra_rows = [row("B4", "B4_fb0.8_egratio", der="99"), row("P3", tag, der="12.0")]
    extra = write(tmp_path / "extra", results(
        [("B4", "B4_fb0.8_egratio"), ("P3", tag)],
        p3={"ecapa": {"ami": {"tag": tag, "threshold": 0.2}}}), extra_rows)
    return base, extra


def read(out):
    with open(os.path.join(out, "results.json")) as f:
        res = json.load(f)
    with open(os.path.join(out, "per_file.csv"), newline="") as f:
        return res, list(csv.DictReader(f))


def test_merge_takes_p3_from_extra_and_the_rest_from_base(tmp_path):
    base, extra = runs(tmp_path)
    out = str(tmp_path / "out")
    merge_results.main([base, extra, "--out", out])
    res, rows = read(out)
    assert [(r["method"], r["tag"], r["der"]) for r in rows] == [
        ("B4", "B4_fb0.8_egratio", "10.0"), ("P1", "P1_thr0.5_upab12", "10.0"),
        ("P3", f"P3_thr0.2_up{UP}", "12.0")]
    assert res["p3_selection"]["ecapa"]["ami"]["tag"] == f"P3_thr0.2_up{UP}"
    assert [c["tag"] for c in res["configs"] if c["method"] == "P3"] == [f"P3_thr0.2_up{UP}"]
    assert res["failed"] == []   # the P3 failure of BASE is replaced by EXTRA (none)
    assert res["merged"]["methods"] == ["P3"]


def test_merge_stops_if_the_b4_selection_differs(tmp_path):
    base, extra = runs(tmp_path)
    path = os.path.join(extra, "results.json")
    with open(path) as f:
        res = json.load(f)
    res["selection"]["ecapa"]["ami"]["B4"]["tag"] = "B4_fb0.8_egndiff"
    with open(path, "w") as f:
        json.dump(res, f)
    with pytest.raises(SystemExit, match="B4: BASE B4_fb0.8_egratio against EXTRA"):
        merge_results.main([base, extra, "--out", str(tmp_path / "out")])


def test_merge_stops_if_the_upstream_hash_differs(tmp_path):
    base, extra = runs(tmp_path, extra_hash="ffff")
    with pytest.raises(SystemExit, match="upstream hash"):
        merge_results.main([base, extra, "--out", str(tmp_path / "out")])


# ---------------------------------------------------------------------------
# v3: --embeddings (the derived sets come from EXTRA as a whole) and new columns
# ---------------------------------------------------------------------------

E5 = ["n_label_changes", "label_changes_per_min"]


def v3_runs(tmp_path, p4_hash=None):
    up4 = p4_hash or upstream_stamp(SEL["ecapa"]["ami"], "P4")
    base_rows = [row("B3", "B3_thr0.15"), row("P1", "P1_thr0.5_upab12")]
    base = write(tmp_path / "base", results([("B3", "B3_thr0.15"), ("P1", "P1_thr0.5_upab12")]),
                 base_rows)
    sel = copy.deepcopy(SEL)
    sel["ecapa"]["ami"]["P5"] = {"tag": "P5_n7_upxx", "period": 7}
    sel["ecapa_h4"] = {"ami": {"B1": {"tag": "B1_thr0.5", "params": {"threshold": 0.5}},
                               "B3": {"tag": "B3_thr0.35", "params": {"threshold": 0.35}},
                               "B4": {"tag": "B4_other", "params": B4P}}}
    h4 = [dict(row("B3", "B3_thr0.35", der="7.0"), embedding="ecapa_h4"),
          dict(row("P1", "P1_thr0.6_upcd34", der="8.0"), embedding="ecapa_h4")]
    extra_rows = [row("B3", "B3_thr0.15", der="99"), row("P4", f"P4_thr0.5_up{up4}"),
                  row("P1", "P1_thr0.5_upab12", der="99")] + h4
    for i, r in enumerate(extra_rows):
        r.update({"n_label_changes": str(10 + i), "label_changes_per_min": "2.5"})
    res = results([("B3", "B3_thr0.15"), ("P4", f"P4_thr0.5_up{up4}")])
    res["configs"] += [{"method": r["method"], "tag": r["tag"], "embedding": "ecapa_h4"}
                       for r in h4]
    res["selection"] = sel
    res["p1_selection"] = {"ecapa": {"ami": {"tag": "P1_thr0.4_x"}},
                           "ecapa_h4": {"ami": {"tag": "P1_thr0.6_upcd34"}}}
    res["p4_selection"] = {"ecapa": {"ami": {"tag": f"P4_thr0.5_up{up4}"}}}
    path = tmp_path / "extra"
    os.makedirs(path)
    with open(path / "results.json", "w") as f:
        json.dump(res, f)
    with open(path / "per_file.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER + E5)
        w.writeheader()
        w.writerows(extra_rows)
    base_res = json.load(open(os.path.join(base, "results.json")))
    base_res["p1_selection"] = {"ecapa": {"ami": {"tag": "P1_thr0.5_upab12"}}}
    json.dump(base_res, open(os.path.join(base, "results.json"), "w"))
    return base, str(path)


def test_merge_takes_the_derived_sets_and_the_new_methods(tmp_path):
    base, extra = v3_runs(tmp_path)
    out = str(tmp_path / "out")
    merge_results.main([base, extra, "--out", out, "--methods", "P4", "P5",
                        "--embeddings", "ecapa_h4"])
    res, rows = read(out)
    got = sorted((r["embedding"], r["method"], r["der"]) for r in rows)
    assert got == [("ecapa", "B3", "10.0"), ("ecapa", "P1", "10.0"), ("ecapa", "P4", "10.0"),
                   ("ecapa_h4", "B3", "7.0"), ("ecapa_h4", "P1", "8.0")]
    # The derived set brings its selection; the hop-1 cell gets the P5 period of EXTRA,
    # and keeps the B1, B3, B4 and P1 selections of BASE.
    assert res["selection"]["ecapa_h4"]["ami"]["B1"]["tag"] == "B1_thr0.5"
    assert res["selection"]["ecapa"]["ami"]["P5"]["period"] == 7
    assert res["selection"]["ecapa"]["ami"]["B4"] == SEL["ecapa"]["ami"]["B4"]
    assert res["p1_selection"] == {"ecapa": {"ami": {"tag": "P1_thr0.5_upab12"}},
                                   "ecapa_h4": {"ami": {"tag": "P1_thr0.6_upcd34"}}}
    assert res["p4_selection"]["ecapa"]["ami"]["tag"].startswith("P4_thr0.5_up")
    assert res["merged"]["embeddings"] == ["ecapa_h4"]
    # New columns: BASE rows get the values of the same EXTRA row (B3 and P1 hop 1).
    by = {(r["embedding"], r["method"]): r for r in rows}
    assert by[("ecapa", "B3")]["n_label_changes"] == "10"
    assert by[("ecapa", "P1")]["n_label_changes"] == "12"
    assert by[("ecapa_h4", "B3")]["label_changes_per_min"] == "2.5"


def test_merge_checks_the_p4_hash_of_hop1_cells_only(tmp_path):
    base, extra = v3_runs(tmp_path, p4_hash="ffff")
    with pytest.raises(SystemExit, match="upstream hash"):
        merge_results.main([base, extra, "--out", str(tmp_path / "out"), "--methods", "P4",
                            "--embeddings", "ecapa_h4"])


def test_merge_stops_without_rows_of_a_named_embedding_set(tmp_path):
    base, extra = v3_runs(tmp_path)
    with pytest.raises(SystemExit, match="no per-file rows of the embedding sets ecapa_h8"):
        merge_results.main([base, extra, "--out", str(tmp_path / "out"), "--methods", "P4",
                            "--embeddings", "ecapa_h4", "ecapa_h8"])
