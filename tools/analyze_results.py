"""Paper tables, paired statistics, figures and a rule-based verdict from a results set.

Usage:

    python3 tools/analyze_results.py <results_dir or results.zip> --out <dir>

The input is the ``results/`` directory of the notebook (or ``results.zip``):
``results.json`` and ``per_file.csv`` (see src/diar/report.py). The tool
needs numpy, scipy and matplotlib. It does not import ``diar``, so it also
runs on a machine without the run environment.

Outputs in ``--out``:

  tables.md, tables.tex   test tables per dataset and embedding, the paired
                          statistics and the dev threshold sweep (plain
                          LaTeX tabular with \\hline, no booktabs)
  stats.json, stats.csv   the paired per-file statistics
  verdict.md              the rule-based reading of the results (CLAIM-A,
                          CLAIM-B, framing F1 to F4 of docs/framing.md)
  fig_tradeoff.{png,pdf}        causal DER against CPU ms per step (test)
  fig_threshold_dev.{png,pdf}   P1 pooled causal DER (the selection
                                criterion) and re-cluster rate against the
                                vote threshold (dev subset)
  fig_paired_p1_b4.{png,pdf}    per-file differences P1 - B4 (test)
  fig_threshold_dev_p2/_p3, fig_paired_p1_p3   the same for the optional P2
                                and P3, if their results exist

The v3 experiments (docs/framing.md, section 8) add the methods P4 (kNN-gated
AHC), B5 (streaming AHC) and P5 (fixed schedule), and the derived embedding
sets with a larger hop (for example ``ecapa_h4``: hop 1.6 s). verdict.md then
has a v3 section with CLAIM-C, CLAIM-D, CLAIM-E, the regime rule and the
headline rule (sections 8.2, 8.3 and 8.5). tables.md adds a hop table (E2)
and a label-stability table (E5). The figures and the framing F1 to F4 use
only the hop-1 sets (resemblyzer, ecapa).

Settings come from the dev split only: B1 and B3 from ``selection`` in
results.json, the P1 vote threshold (and the P2 vote threshold or P3 gate,
if the optional second run added them) with the lowest causal DER on the dev
subset (``p1_selection``, or computed in the same way for older results).
B2 and B4 have one configuration each. Nothing is tuned on test.
"""

import argparse
import csv
import io
import json
import os
import sys
import zipfile

import numpy as np

DATASETS = ("voxconverse", "ami")
EMBEDDINGS = ("resemblyzer", "ecapa", "wespeaker")
# The framing rules F1 to F4 (section 2, fixed before WeSpeaker) and the figures use
# these two embeddings. WeSpeaker (E6, 8.6) is in the tables and the v3 sections.
FRAMING_EMBEDDINGS = ("resemblyzer", "ecapa")
DATASET_LABEL = {"voxconverse": "VoxConverse", "ami": "AMI"}
EMBEDDING_LABEL = {"resemblyzer": "Resemblyzer", "ecapa": "ECAPA", "wespeaker": "WeSpeaker"}
METHODS = ("B1", "B2", "B3", "B4", "P1", "P2", "P3", "P4", "B5", "P5")
BASE_HOP_S = 0.4                 # hop of the base embedding sets
METHOD_LABEL = {
    "B1": "B1 AHC (offline)",
    "B2": "B2 spectral (offline)",
    "B3": "B3 naive online",
    "B4": "B4 multi-stage",
    "P1": "P1 kNN-gated (ours)",
    "P2": "P2 kNN-gated B3+B4",
    "P3": "P3 centroid-gated (no vote)",
    "P4": "P4 kNN-gated AHC",
    "B5": "B5 streaming AHC",
    "P5": "P5 fixed schedule",
}
METHOD_SHORT = {"B1": "B1 AHC", "B2": "B2 spectral", "B3": "B3 online", "B4": "B4 multi-st.",
                "P1": "P1 (ours)", "P2": "P2", "P3": "P3", "P4": "P4 gated AHC",
                "B5": "B5 str. AHC", "P5": "P5 fixed"}
# Names without the B/P codes, for the paper (option --paper-names).
PAPER_LABEL = {"B1": "Offline AHC", "B2": "Offline spectral", "B3": "Online centroid",
               "B4": "Multi-stage", "P1": "kNN-gated (ours)", "P2": "kNN-gated centroid",
               "P3": "Similarity-gated", "P4": "kNN-gated AHC", "B5": "Streaming AHC",
               "P5": "Fixed schedule"}
PAPER_SHORT = {"B1": "Offline AHC", "B2": "Offline spectral", "B3": "Online centroid",
               "B4": "Multi-stage", "P1": "kNN-gated (ours)", "P2": "kNN-gated centr.",
               "P3": "Sim.-gated", "P4": "kNN-gated AHC", "B5": "Streaming AHC",
               "P5": "Fixed sched."}
DATASET_SHORT = {"voxconverse": "VoxC.", "ami": "AMI"}
EMBEDDING_SHORT = {"resemblyzer": "Res.", "ecapa": "ECAPA", "wespeaker": "WeSp."}
OFFLINE = ("B1", "B2")
STREAMING = ("B3", "B4", "P1", "P2", "P3", "P4", "B5", "P5")
# Methods to leave out of fig_tradeoff (option --fig-omit; for example P2 for the paper).
FIG_OMIT = set()
PAPER_NAMES = False
GATED = ("P1", "P2", "P3", "P4")  # methods with a dev-selected gate threshold
THRESHOLD_NAME = {"P1": "vote threshold", "P2": "vote threshold", "P3": "gate similarity",
                  "P4": "vote threshold"}
PRIMARY_COLLAR = 0.25

# Decision rules of verdict.md (see docs/framing.md).
CLAIM_A_MAX_DER_DELTA = 0.5    # upper 95% CI bound of P1 - B4, DER points
CLAIM_A_MIN_COST_RATIO = 4.0   # CPU(B4) / CPU(P1), point estimate
MIN_FILES_FOR_TESTS = 10       # fewer paired files: the verdict says "not reliable"
# v3 (docs/framing.md, section 8.2): CLAIM-D has the rule of CLAIM-A, with B5 and P4.
CLAIM_D_MAX_DER_DELTA = 0.5    # upper 95% CI bound of P4 - B5, DER points
CLAIM_D_MIN_COST_RATIO = 4.0   # CPU(B5) / CPU(P4), point estimate

# Paired comparisons (A - B, causal DER). Pairs with P2 or P3 are used only if they ran.
COMPARISONS = (("P1", "B4"), ("P1", "B3"), ("B3", "B4"), ("P2", "B4"), ("P2", "B3"),
               ("P2", "P1"), ("P1", "P3"), ("P3", "B4"),
               # v3: CLAIM-C, CLAIM-D, CLAIM-E, and P4 against P1.
               ("P4", "B3"), ("P4", "B5"), ("P1", "P5"), ("P4", "P1"))

# Okabe-Ito colours (colour-blind safe), with a different marker per method.
COLOR = {"B1": "#555555", "B2": "#CC79A7", "B3": "#E69F00", "B4": "#0072B2",
         "P1": "#D55E00", "P2": "#009E73", "P3": "#56B4E9", "P4": "#000000",
         "B5": "#F0E442", "P5": "#882255"}
MARKER = {"B3": "s", "B4": "o", "P1": "^", "P2": "D", "P3": "v", "P4": "P", "B5": "X",
          "P5": "<"}

# Optional DER components. dscore reports only DER and JER, so the current
# results do not have them; the tables show them if a later version adds them.
COMPONENT_KEYS = {"missed": ("missed_speech", "missed", "MISS", "miss"),
                  "false_alarm": ("false_alarm", "FA", "fa"),
                  "confusion": ("confusion", "speaker_error", "CONF", "conf")}

PER_FILE_NUMERIC = ("collar", "der", "jer", "duration_s", "n_embeddings", "cpu_ms_total",
                    "cpu_ms_step_mean", "cpu_ms_step_p95", "n_reclusters",
                    "recluster_fraction", "n_speakers_sys", "n_speakers_ref",
                    # E5 (v3): label stability of the causal output on test
                    "n_label_changes", "label_changes_per_min", "n_spurious_changes",
                    "spurious_changes_per_min", "speech_min")


def parse_embedding(name):
    """(base embedding, hop factor) of a set name: ecapa_h4 -> (ecapa, 4), ecapa -> (ecapa, 1).

    The same rule as diar.pipeline.parse_embedding (copied: no import of diar).
    """
    head, sep, tail = name.rpartition("_h")
    if sep and head and tail.isdigit() and int(tail) > 1:
        return head, int(tail)
    return name, 1


def register_embedding(name):
    """Labels of a derived set, for example "ECAPA, 1.6 s hop" and "ECAPA 1.6s"."""
    base, factor = parse_embedding(name)
    if factor > 1 and name not in EMBEDDING_LABEL:
        hop = f"{BASE_HOP_S * factor:g}"
        EMBEDDING_LABEL[name] = f"{EMBEDDING_LABEL.get(base, base)}, {hop} s hop"
        EMBEDDING_SHORT[name] = f"{EMBEDDING_SHORT.get(base, base)} {hop}s"


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def _to_number(v):
    if v is None or v == "" or v == "None":
        return None
    try:
        return float(v)
    except ValueError:
        return v


def load(path):
    """Return (results, per_file rows) from a results directory or results.zip."""
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            names = z.namelist()

            def member(name):
                hits = sorted(n for n in names if n == name or n.endswith("/" + name))
                if not hits:
                    raise FileNotFoundError(f"{name} not in {path}")
                return z.read(hits[0]).decode("utf-8")

            results = json.loads(member("results.json"))
            per_file_text = member("per_file.csv")
    else:
        with open(os.path.join(path, "results.json")) as f:
            results = json.load(f)
        with open(os.path.join(path, "per_file.csv")) as f:
            per_file_text = f.read()
    rows = list(csv.DictReader(io.StringIO(per_file_text)))
    for r in rows:
        for k in PER_FILE_NUMERIC:
            if k in r:
                r[k] = _to_number(r[k])
    return results, rows


class Index:
    """Lookup of the configuration rows of results.json and the per-file rows."""

    def __init__(self, results, per_file):
        self.results = results
        self.configs = results.get("configs", [])
        self.cfg = {(c["embedding"], c["dataset"], c["split"], c["tag"], c["output"],
                     float(c["collar"])): c for c in self.configs}
        self.files = {}
        for r in per_file:
            key = (r["embedding"], r["dataset"], r["split"], r["tag"], r["output"],
                   float(r["collar"]))
            self.files.setdefault(key, {})[r["file_id"]] = r

    def config(self, emb, ds, split, tag, output, collar=PRIMARY_COLLAR):
        return self.cfg.get((emb, ds, split, tag, output, float(collar)))

    def per_file(self, emb, ds, split, tag, output, collar=PRIMARY_COLLAR):
        return self.files.get((emb, ds, split, tag, output, float(collar)), {})

    def tags(self, emb, ds, split, method):
        return sorted({c["tag"] for c in self.configs if c["embedding"] == emb and
                       c["dataset"] == ds and c["split"] == split and c["method"] == method})

    def embeddings(self, hop1=False, framing=False):
        """The embedding sets: the base sets first, then the derived sets by base and hop.

        ``hop1``: only the sets with the base hop. ``framing``: only the hop-1 sets
        of ``FRAMING_EMBEDDINGS`` and other sets that are not v3 sets (the framing
        F1 to F4 and the figures).
        """
        present = {c["embedding"] for c in self.configs}
        for e in present:
            register_embedding(e)
        order = list(EMBEDDINGS)

        def key(e):
            base, factor = parse_embedding(e)
            return (order.index(base) if base in order else len(order), base, factor, e)

        out = sorted(present, key=key)
        if framing:
            return [e for e in out if parse_embedding(e)[1] == 1
                    and (e in FRAMING_EMBEDDINGS or e not in EMBEDDINGS)]
        return [e for e in out if parse_embedding(e)[1] == 1] if hop1 else out

    def datasets(self):
        present = {c["dataset"] for c in self.configs}
        return [d for d in DATASETS if d in present] + sorted(present - set(DATASETS))


# ---------------------------------------------------------------------------
# Dev-selected settings (never tuned on test)
# ---------------------------------------------------------------------------


def _grid_edge(value, grid):
    grid = sorted(float(g) for g in grid or ())
    if value is None or len(grid) < 2:
        return None
    if abs(value - grid[0]) < 1e-9:
        return "low"
    if abs(value - grid[-1]) < 1e-9:
        return "high"
    return None


def select_gated(idx, method, emb, ds, grid):
    """The vote threshold with the lowest causal dev DER (collar 0.25 s), as report.select_p1.

    A tie of the DER goes to the lowest threshold, as in the run
    (``experiment.select_on_dev``). The stored selection of results.json
    wins, except when it breaks a tie the other way: the report of the S2
    run (Kaggle version 12) stored the vote threshold 0.15 where the run had
    selected 0 (same dev DER), and only 0 ran on test. Then the computed
    selection is used, with "tie_fixed" = the stored tag.
    """
    key = f"{method.lower()}_selection"
    stored = (idx.results.get(key) or {}).get(emb, {}).get(ds)
    best = None
    for tag in idx.tags(emb, ds, "dev", method):
        c = idx.config(emb, ds, "dev", tag, "causal")
        if c is None or c.get("missing_files"):
            continue
        tau = (c.get("params") or {}).get("threshold")
        rank = (c["der"], float("inf") if tau is None else float(tau))
        if best is None or rank < best["rank"]:
            best = {"tag": tag, "threshold": tau, "dev_causal_der": c["der"], "rank": rank,
                    "how": "lowest causal dev DER (computed)", "grid_edge": _grid_edge(tau, grid)}
    if best is not None:
        best.pop("rank")
    if stored:
        tie = (best is not None and best["tag"] != stored["tag"]
               and stored.get("dev_causal_der") is not None
               and best["dev_causal_der"] == stored["dev_causal_der"])
        if not tie:
            return {"tag": stored["tag"], "threshold": stored.get("threshold"),
                    "dev_causal_der": stored.get("dev_causal_der"), "how": key,
                    "grid_edge": stored.get("grid_edge",
                                            _grid_edge(stored.get("threshold"), grid))}
        best["how"] = ("lowest causal dev DER, tie to the lowest threshold as in the run "
                       f"({key} broke the tie the other way)")
        best["tie_fixed"] = stored["tag"]
    return best


def _fallback_threshold(tag_params):
    return (tag_params or {}).get("fallback_threshold")


def select_settings(idx):
    """{emb: {ds: {method: {tag, how, ...}}}} and a list of warnings."""
    sel, warnings = {}, []
    settings = idx.results.get("settings", {})
    p1_grid = settings.get("p1_taus") or ()
    p2_grid = settings.get("p2_taus") or p1_grid
    for emb in idx.embeddings():
        for ds in idx.datasets():
            out = {}
            dev_sel = (idx.results.get("selection") or {}).get(emb, {}).get(ds, {})
            for m in ("B1", "B3"):
                if m in dev_sel:
                    out[m] = {"tag": dev_sel[m]["tag"], "how": "dev sweep (selection)",
                              "threshold": dev_sel[m]["params"]["threshold"],
                              "grid_edge": dev_sel[m].get("grid_edge")}
            t = out.get("B1", {}).get("threshold")
            b4_sel = dev_sel.get("B4")    # the dev-selected eigen-gap type (full-v2 and later)
            for m in ("B2", "B4"):
                cands = []
                for tag in idx.tags(emb, ds, "test", m):
                    c = idx.config(emb, ds, "test", tag, "final")
                    if c is not None and (t is None or _fallback_threshold(c.get("params")) == t):
                        cands.append(tag)
                if b4_sel and m == "B2" and not any(
                        c["method"] == "B2" and c["embedding"] == emb for c in idx.configs):
                    continue    # no B2 for this set (the derived sets and wespeaker, 8.4)
                if b4_sel:
                    eg = (b4_sel.get("params") or {}).get("eigengap")
                    want = [x for x in cands if (m == "B4" and x == b4_sel["tag"]) or
                            (m == "B2" and eg is not None and x.endswith(f"_eg{eg}"))]
                    if not want:
                        warnings.append(f"WARNING {emb}/{ds}: no {m} test result for the "
                                        f"dev-selected B4 {b4_sel['tag']}; {m} is left out.")
                        continue
                    out[m] = {"tag": want[-1], "how": "dev-selected B4 eigen-gap (selection)"}
                    continue
                if cands:
                    # More than one: an older and a newer tag scheme in one cache. Use the
                    # newest (longest) tag, and say so.
                    cands.sort(key=lambda x: (len(x), x))
                    if len(cands) > 1:
                        warnings.append(f"{emb}/{ds}: {len(cands)} {m} configurations on test "
                                        f"({', '.join(cands)}); the table uses {cands[-1]}.")
                    out[m] = {"tag": cands[-1], "how": "fallback = dev-selected B1 threshold"}
            p3_grid = sorted({(c.get("params") or {}).get("threshold") for c in idx.configs
                              if c["embedding"] == emb and c["dataset"] == ds and
                              c["method"] == "P3" and c["split"] == "dev"} - {None})
            # v3: B5 has one configuration (the B1 threshold); P5 has the period that the
            # run fixed from the dev re-cluster rate of P1 (selection[...]["P5"]).
            b5 = [tag for tag in idx.tags(emb, ds, "test", "B5")
                  if t is None or ((idx.config(emb, ds, "test", tag, "final") or {})
                                   .get("params") or {}).get("ahc_threshold") == t]
            if b5:
                out["B5"] = {"tag": sorted(b5, key=lambda x: (len(x), x))[-1],
                             "how": "AHC threshold = dev-selected B1 threshold"}
            p5_sel = dev_sel.get("P5")
            p5_tags = idx.tags(emb, ds, "test", "P5")
            if p5_sel and p5_sel.get("tag") in p5_tags:
                out["P5"] = {"tag": p5_sel["tag"], "period": p5_sel.get("period"),
                             "dev_recluster_rate": p5_sel.get("dev_recluster_rate"),
                             "p1_tag": p5_sel.get("p1_tag"),
                             "how": "period n = round(1 / r), r: dev re-cluster rate of P1"}
            elif p5_sel:
                warnings.append(f"WARNING {emb}/{ds}: no P5 test result for {p5_sel.get('tag')}; "
                                "P5 is left out.")
            elif len(p5_tags) == 1:
                out["P5"] = {"tag": p5_tags[0], "how": "the only P5 test configuration"}
            for m, grid in (("P1", p1_grid), ("P2", p2_grid), ("P3", p3_grid), ("P4", p1_grid)):
                s = select_gated(idx, m, emb, ds, grid)
                if s:
                    out[m] = s
                    if s.get("tie_fixed"):
                        warnings.append(f"{emb}/{ds}: the stored {m} selection {s['tie_fixed']} "
                                        f"ties on dev with {s['tag']}; the run selects the lower "
                                        "threshold, so the tables use it.")
                    if s.get("grid_edge"):
                        warnings.append(f"{emb}/{ds}: the dev-selected {m} {THRESHOLD_NAME[m]} "
                                        f"{s['threshold']} is on the {s['grid_edge']} edge of "
                                        "its grid. The best value can be outside the grid.")
            for m in ("B1", "B3"):
                if out.get(m, {}).get("grid_edge"):
                    warnings.append(f"{emb}/{ds}: the dev-selected {m} threshold "
                                    f"{out[m]['threshold']} is on the {out[m]['grid_edge']} "
                                    "edge of its grid.")
            sel.setdefault(emb, {})[ds] = out
    return sel, warnings


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------


def bootstrap_indices(n, n_boot, seed):
    """Resample indices (n_boot, n). The same seed gives the same indices."""
    return np.random.default_rng(seed).integers(0, n, size=(n_boot, n))


def wilcoxon_p(d):
    """Two-sided Wilcoxon signed-rank p-value of the paired differences ``d``."""
    from scipy.stats import wilcoxon
    d = np.asarray(d, dtype=float)
    if len(d) < 2:
        return None
    if np.all(d == 0):
        return 1.0
    return float(wilcoxon(d).pvalue)


def paired_stats(a_rows, b_rows, n_boot=10000, seed=0):
    """Paired per-file comparison of A and B (two {file_id: per-file row} dicts).

    DER: mean of the per-file differences A - B with a percentile bootstrap
    95% CI (resample the files) and the Wilcoxon signed-rank p-value.
    Compute: ratio of total CPU time B / A (how many times less CPU A
    needs), with a bootstrap CI over the same resamples.
    """
    files = sorted(set(a_rows) & set(b_rows))
    out = {"n_files": len(files), "n_only_a": len(set(a_rows) - set(b_rows)),
           "n_only_b": len(set(b_rows) - set(a_rows))}
    if not files:
        return out
    da = np.array([a_rows[f]["der"] for f in files], dtype=float)
    db = np.array([b_rows[f]["der"] for f in files], dtype=float)
    d = da - db
    boot = bootstrap_indices(len(files), n_boot, seed)
    means = d[boot].mean(axis=1)
    out.update({
        "mean_a": float(da.mean()), "mean_b": float(db.mean()),
        "mean_diff": float(d.mean()), "median_diff": float(np.median(d)),
        "ci_low": float(np.percentile(means, 2.5)), "ci_high": float(np.percentile(means, 97.5)),
        "wilcoxon_p": wilcoxon_p(d),
        "n_a_better": int(np.sum(d < 0)), "n_b_better": int(np.sum(d > 0)),
        "n_equal": int(np.sum(d == 0)),
        "diffs": {f: float(x) for f, x in zip(files, d)},
    })
    ca = np.array([a_rows[f].get("cpu_ms_total") or np.nan for f in files], dtype=float)
    cb = np.array([b_rows[f].get("cpu_ms_total") or np.nan for f in files], dtype=float)
    ne = np.array([a_rows[f].get("n_embeddings") or np.nan for f in files], dtype=float)
    if np.all(np.isfinite(ca)) and np.all(np.isfinite(cb)) and ca.sum() > 0:
        ratios = cb[boot].sum(axis=1) / np.maximum(ca[boot].sum(axis=1), 1e-12)
        out.update({"cost_ratio_b_over_a": float(cb.sum() / ca.sum()),
                    "cost_ratio_ci_low": float(np.percentile(ratios, 2.5)),
                    "cost_ratio_ci_high": float(np.percentile(ratios, 97.5))})
        if np.all(np.isfinite(ne)) and ne.sum() > 0:
            out.update({"cpu_ms_step_a": float(ca.sum() / ne.sum()),
                        "cpu_ms_step_b": float(cb.sum() / ne.sum())})
    return out


def outcome(st, margin=0.0):
    """'beats', 'loses' or 'ties' for A - B (lower DER is better), from the 95% CI."""
    if not st or st.get("n_files", 0) == 0:
        return None
    if st["ci_high"] < -margin:
        return "beats"
    if st["ci_low"] > margin:
        return "loses"
    return "ties"


def compute_stats(idx, sel, n_boot, seed):
    """All paired comparisons. Returns a list of dicts (one per comparison and collar)."""
    out = []
    for emb in idx.embeddings():
        for ds in idx.datasets():
            chosen = sel.get(emb, {}).get(ds, {})
            collars = sorted({k[5] for k in idx.files if k[0] == emb and k[1] == ds},
                             reverse=True)
            for a, b in COMPARISONS:
                if a not in chosen or b not in chosen:
                    continue
                for collar in collars:
                    ra = idx.per_file(emb, ds, "test", chosen[a]["tag"], "causal", collar)
                    rb = idx.per_file(emb, ds, "test", chosen[b]["tag"], "causal", collar)
                    if not ra or not rb:
                        continue
                    st = paired_stats(ra, rb, n_boot, seed)
                    ca = idx.config(emb, ds, "test", chosen[a]["tag"], "causal", collar)
                    cb = idx.config(emb, ds, "test", chosen[b]["tag"], "causal", collar)
                    st.update({"embedding": emb, "dataset": ds, "collar": collar,
                               "a": a, "b": b, "tag_a": chosen[a]["tag"],
                               "tag_b": chosen[b]["tag"],
                               "pooled_der_a": ca["der"] if ca else None,
                               "pooled_der_b": cb["der"] if cb else None,
                               "outcome": outcome(st)})
                    if ca and cb:
                        st["pooled_diff"] = ca["der"] - cb["der"]
                    out.append(st)
    return out


P6_BACKEND = {"multistage": ("P1", "MS"), "ahc": ("P4", "AHC")}


def p6_name(params):
    """The comparison name of one P6 configuration, for example "P6 60 s AHC"."""
    backend = (params or {}).get("backend", "multistage")
    return f"P6 {float((params or {}).get('timer_s', 0)):g} s {P6_BACKEND[backend][1]}"


def p6_stats(idx, sel, n_boot, seed):
    """CLAIM-F (8.6): the gated method against each fixed timer P6 of the same back end.

    P1 is compared with the multi-stage timers, P4 with the AHC timers (test,
    causal DER, collar 0.25 s). A timer is "eligible" if its test re-cluster
    rate is at least that of the gated method. Only an eligible timer can
    give a claim; for the others the DER difference and the CPU ratio are
    reported, and no claim follows.
    """
    out = []
    for emb in idx.embeddings():
        for ds in idx.datasets():
            chosen = sel.get(emb, {}).get(ds, {})
            for tag in idx.tags(emb, ds, "test", "P6"):
                c = idx.config(emb, ds, "test", tag, "causal")
                if c is None:
                    continue
                params = c.get("params") or {}
                gated = P6_BACKEND[params.get("backend", "multistage")][0]
                g = idx.config(emb, ds, "test", (chosen.get(gated) or {}).get("tag"), "causal")
                ra = idx.per_file(emb, ds, "test", (chosen.get(gated) or {}).get("tag"), "causal")
                rb = idx.per_file(emb, ds, "test", tag, "causal")
                if g is None or not ra or not rb:
                    continue
                st = paired_stats(ra, rb, n_boot, seed)
                rate_g, rate_t = g.get("recluster_fraction"), c.get("recluster_fraction")
                eligible = (rate_g is not None and rate_t is not None and rate_t >= rate_g)
                st.update({"embedding": emb, "dataset": ds, "collar": PRIMARY_COLLAR,
                           "a": gated, "b": p6_name(params), "tag_a": chosen[gated]["tag"],
                           "tag_b": tag, "pooled_der_a": g["der"], "pooled_der_b": c["der"],
                           "pooled_diff": g["der"] - c["der"], "outcome": outcome(st),
                           "timer_s": params.get("timer_s"), "period": params.get("period"),
                           "recluster_a": rate_g, "recluster_b": rate_t,
                           "eligible": eligible,
                           "claim_f": outcome(st) if eligible else None})
                out.append(st)
    embs, dss = idx.embeddings(), idx.datasets()
    out.sort(key=lambda x: (embs.index(x["embedding"]), dss.index(x["dataset"]), x["a"],
                            float(x["timer_s"] or 0)))
    return out


def claim_f_markdown(stats):
    """The CLAIM-F section of verdict.md (empty without P6 results)."""
    rows = [s for s in stats if s.get("b", "").startswith("P6 ")]
    if not rows:
        return []
    L = ["## CLAIM-F: the gate against fixed timers (docs/framing.md, 8.6)", "",
         "Rule (fixed before the results): the gate beats a timer if the 95% CI of "
         "(gated method) - P6 is below 0 for a timer whose re-cluster rate is at least that "
         "of the gated method on test. A comparison against a timer with a lower rate reports "
         "the DER difference and the CPU ratio, and no claim follows from it. P1 is compared "
         "with the multi-stage timers (MS), P4 with the AHC timers.", "",
         "| Embedding | Dataset | Gate - timer | Period (steps) | Re-cl. % gate, timer | "
         "Gate - timer [95% CI] | CPU | Result |",
         "|---|---|---|---|---|---|---|---|"]
    for s in rows:
        if s["eligible"]:
            result = {"beats": "CLAIM-F holds: the gate beats the timer",
                      "ties": "the gate ties with the timer (no claim)",
                      "loses": "the gate loses to the timer"}[s["claim_f"]]
        else:
            result = "no claim (the timer re-clusters less)"
        rate = (f"{100 * s['recluster_a']:.1f}, {100 * s['recluster_b']:.2f}"
                if s["recluster_a"] is not None and s["recluster_b"] is not None else "-")
        L.append("| " + " | ".join([
            EMBEDDING_LABEL.get(s["embedding"], s["embedding"]),
            DATASET_LABEL.get(s["dataset"], s["dataset"]), f"{s['a']} - {s['b']}",
            str(s.get("period") or "-"), rate, _ci(s) if s.get("n_files") else "-",
            cost_text(s), result]) + " |")
    holds = list(dict.fromkeys((s["embedding"], s["a"]) for s in rows if s["claim_f"] == "beats"))
    eligible = [s for s in rows if s["eligible"]]
    L += ["", "- CLAIM-F holds for: " + ("; ".join(
        f"{EMBEDDING_LABEL.get(e, e)}, {a}" for e, a in holds) or "no embedding set")
        + f" ({len(eligible)} of {len(rows)} comparisons have an eligible timer).", ""]
    return L


def find_stat(stats, emb, ds, a, b, collar=PRIMARY_COLLAR):
    for s in stats:
        if (s["embedding"], s["dataset"], s["a"], s["b"]) == (emb, ds, a, b) and \
                abs(s["collar"] - collar) < 1e-9:
            return s
    return None


# ---------------------------------------------------------------------------
# Verdict (rules of docs/framing.md)
# ---------------------------------------------------------------------------

FRAMINGS = {
    "F1": "KNN-gated re-clustering keeps the accuracy of multi-stage clustering at a "
          "fraction of its compute.",
    "F2": "With modern embeddings, cheap online clustering is competitive with multi-stage "
          "clustering for streaming diarization (P1 is one point on the trade-off curve).",
    "F3": "Mixed results: the benefit of gated re-clustering depends on the dataset or the "
          "embedding.",
    "F4": "Gating the re-cluster trades accuracy for compute: a measured trade-off curve, "
          "not a parity claim.",
}


def cell_verdict(stats, emb, ds):
    """CLAIM-A, CLAIM-B and the B3 - B4 outcome for one dataset and embedding."""
    p1_b4 = find_stat(stats, emb, ds, "P1", "B4")
    p1_b3 = find_stat(stats, emb, ds, "P1", "B3")
    b3_b4 = find_stat(stats, emb, ds, "B3", "B4")
    v = {"embedding": emb, "dataset": ds, "p1_b4": p1_b4, "p1_b3": p1_b3, "b3_b4": b3_b4}
    if p1_b4 and p1_b4.get("n_files"):
        ratio = p1_b4.get("cost_ratio_b_over_a")
        v["der_ok"] = p1_b4["ci_high"] <= CLAIM_A_MAX_DER_DELTA
        v["cost_ok"] = ratio is not None and ratio >= CLAIM_A_MIN_COST_RATIO
        v["claim_a"] = v["der_ok"] and v["cost_ok"]
    else:
        v["claim_a"] = None
    v["claim_b"] = outcome(p1_b3)
    v["b3_vs_b4"] = outcome(b3_b4)
    v["few_files"] = bool(p1_b4) and p1_b4.get("n_files", 0) < MIN_FILES_FOR_TESTS
    return v


def decide_framing(cells):
    """Map the cell verdicts to F1..F4 (see docs/framing.md). Returns (framing, reason)."""
    complete = [c for c in cells if c["claim_a"] is not None and c["claim_b"] is not None]
    if not complete:
        return None, "no dataset/embedding has the P1, B4 and B3 results needed for the rules"
    if all(c["claim_a"] for c in complete) and all(c["claim_b"] in ("beats", "ties")
                                                   for c in complete):
        return "F1", "CLAIM-A holds on every dataset and embedding, and P1 is not worse than B3"
    ecapa = [c for c in complete if c["embedding"] == "ecapa"]
    if ecapa and all(c["claim_b"] == "loses" and c["b3_vs_b4"] == "beats" for c in ecapa):
        return "F2", "with ECAPA, B3 beats both P1 and B4 on every dataset"
    if not any(c["claim_a"] for c in complete):
        return "F4", "CLAIM-A fails on every dataset and embedding, and B3 does not win with ECAPA"
    return "F3", "the rules give different outcomes for different datasets or embeddings"


VERB = {"beats": "beats", "ties": "ties with", "loses": "loses to", None: "no data vs"}


def ratio_text(v):
    """A CPU ratio with a precision that suits its size (6.7, 12.4, 1116)."""
    if v is None:
        return "-"
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}" if v >= 1 else f"{v:.3f}"


def cost_text(st):
    """CPU ratio of a comparison A - B, written as 'B/A = r [lo, hi]' or 'A/B = ...' (r >= 1)."""
    r = st.get("cost_ratio_b_over_a") if st else None
    if r is None:
        return "-"
    lo, hi = st["cost_ratio_ci_low"], st["cost_ratio_ci_high"]
    if r >= 1:
        return f"{st['b']}/{st['a']} = {ratio_text(r)} [{ratio_text(lo)}, {ratio_text(hi)}]"
    return (f"{st['a']}/{st['b']} = {ratio_text(1 / r)} [{ratio_text(1 / hi)}, "
            f"{ratio_text(1 / lo)}]")


def _ci(st, digits=2):
    return (f"{st['mean_diff']:+.{digits}f} [{st['ci_low']:+.{digits}f}, "
            f"{st['ci_high']:+.{digits}f}]")


def _p(p):
    if p is None:
        return "-"
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def verdict_markdown(idx, sel, stats, warnings, source):
    embs, dss = idx.embeddings(framing=True), idx.datasets()
    cells = [cell_verdict(stats, e, d) for e in embs for d in dss]
    framing, reason = decide_framing(cells)
    L = ["# Verdict (rule-based)", "", f"Source: `{source}`", ""]
    if idx.results.get("quick"):
        L += ["**QUICK run.** These are pipeline-check numbers on a few short files, not "
              "results. Do not use this verdict for the paper.", ""]
    L += ["Rules (fixed before the full results; see docs/framing.md):", "",
          f"- **CLAIM-A** (per dataset and embedding): the paired per-file causal DER difference "
          f"P1 - B4 on test has an upper 95% bootstrap CI bound <= +{CLAIM_A_MAX_DER_DELTA} "
          f"points, AND B4 needs >= {CLAIM_A_MIN_COST_RATIO:g}x the CPU time of P1 (point "
          "estimate of the ratio of total CPU time). CLAIM-A holds for an embedding if it holds "
          "on BOTH datasets.",
          "- **CLAIM-B** (P1 vs B3, causal DER): P1 *beats* B3 if the 95% CI of P1 - B3 is "
          "below 0, *loses* if it is above 0, else *ties*.",
          "- Framing: F1 if CLAIM-A holds everywhere and P1 beats or ties B3 everywhere; F2 if, "
          "with ECAPA, B3 beats P1 and B4 on both datasets; F4 if CLAIM-A fails everywhere "
          "(and not F2); F3 otherwise.",
          "- DER differences are means of per-file differences (each file has the same "
          "weight). The pooled (dscore) DER of each method is in tables.md.", ""]
    L += ["## Per dataset and embedding", "",
          "| Embedding | Dataset | Files | P1 - B4 [95% CI] | p | CPU B4/P1 [95% CI] | "
          "CLAIM-A | P1 - B3 [95% CI] | p | CLAIM-B | B3 - B4 [95% CI] |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in cells:
        a, b, b3 = c["p1_b4"], c["p1_b3"], c["b3_b4"]
        ratio = ("-" if not a or a.get("cost_ratio_b_over_a") is None else
                 f"{ratio_text(a['cost_ratio_b_over_a'])}x [{ratio_text(a['cost_ratio_ci_low'])}, "
                 f"{ratio_text(a['cost_ratio_ci_high'])}]")
        if c["claim_a"] is None:
            ca = "no data"
        else:
            ca = "holds" if c["claim_a"] else "fails (" + ", ".join(
                x for x, ok in (("DER", c["der_ok"]), ("compute", c["cost_ok"])) if not ok) + ")"
        L.append("| " + " | ".join([
            EMBEDDING_LABEL.get(c["embedding"], c["embedding"]),
            DATASET_LABEL.get(c["dataset"], c["dataset"]),
            str(a["n_files"]) if a else "-",
            _ci(a) if a and a.get("n_files") else "-", _p(a.get("wilcoxon_p")) if a else "-",
            ratio, ca,
            _ci(b) if b and b.get("n_files") else "-", _p(b.get("wilcoxon_p")) if b else "-",
            c["claim_b"] or "no data",
            _ci(b3) if b3 and b3.get("n_files") else "-"]) + " |")
    L.append("")
    L += ["## Claims", ""]
    for e in embs:
        ec = [c for c in cells if c["embedding"] == e]
        if any(c["claim_a"] is None for c in ec):
            state = "not decidable (results missing)"
        else:
            state = "HOLDS" if all(c["claim_a"] for c in ec) else "DOES NOT HOLD"
        per_ds = ", ".join(
            f"{DATASET_LABEL.get(c['dataset'], c['dataset'])}: "
            + ("no data" if c["claim_a"] is None else "holds" if c["claim_a"] else "fails")
            for c in ec)
        L.append(f"- CLAIM-A, {EMBEDDING_LABEL.get(e, e)}: **{state}** ({per_ds}).")
        L.append(f"- CLAIM-B, {EMBEDDING_LABEL.get(e, e)}: " + ", ".join(
            f"{DATASET_LABEL.get(c['dataset'], c['dataset'])}: P1 {VERB[c['claim_b']]} B3"
            for c in ec) + ".")
    L.append("")
    L += ["## Framing", ""]
    if framing is None:
        L += [f"No framing: {reason}.", ""]
    else:
        L += [f"**{framing}**: {reason}.", "", f"Contribution sentence: \"{FRAMINGS[framing]}\"",
              "", "See docs/framing.md for the main table, the main figure and the venue of "
              f"{framing}.", ""]
    if framing in ("F2", "F3") or any(c["claim_b"] == "loses" for c in cells):
        L += ["B3 beats P1 in at least one cell. Consider the contingency method P2 (docs/"
              "framing.md, \"Second run: P2 and P3\").", ""]
    p3 = [s for s in stats if (s["a"], s["b"]) in (("P1", "P3"), ("P3", "B4"))
          and abs(s["collar"] - PRIMARY_COLLAR) < 1e-9 and s["embedding"] in embs]
    if p3:
        L += ["## P3 (ablation: does the kNN vote matter?)", "",
              "P3 has the structure of P1 (cheap step or B4 re-cluster) with a plain "
              "nearest-centroid similarity gate instead of the kNN vote. P1 beats P3: the vote "
              "matters. P1 ties with P3: no evidence that the vote matters (say so in the "
              "paper). P1 loses to P3: the simpler gate is better.", ""]
        L += [f"- {EMBEDDING_LABEL.get(s['embedding'], s['embedding'])}, "
              f"{DATASET_LABEL.get(s['dataset'], s['dataset'])}: {s['a']} - {s['b']} = {_ci(s)} "
              f"(p {_p(s['wilcoxon_p'])}, n {s['n_files']}): {s['a']} {VERB[s['outcome']]} "
              f"{s['b']}; CPU {cost_text(s)}" for s in p3]
        L.append("")
    p2 = [s for s in stats if s["a"] == "P2" and abs(s["collar"] - PRIMARY_COLLAR) < 1e-9
          and s["embedding"] in embs]
    if p2:
        L += ["## P2 (contingency method)", ""]
        L += [f"- {EMBEDDING_LABEL.get(s['embedding'], s['embedding'])}, "
              f"{DATASET_LABEL.get(s['dataset'], s['dataset'])}: P2 - {s['b']} = {_ci(s)} "
              f"(p {_p(s['wilcoxon_p'])}, n {s['n_files']}): P2 {VERB[s['outcome']]} "
              f"{s['b']}; CPU {cost_text(s)}" for s in p2]
        L.append("")
    v3_text, v3 = v3_markdown(idx, sel, stats)
    L += v3_text
    L += claim_f_markdown(stats)
    caveats = list(warnings)
    if any(c["few_files"] for c in cells):
        caveats.append(f"Fewer than {MIN_FILES_FOR_TESTS} paired files in some cells: the CIs "
                       "and p-values there are not reliable.")
    for s in stats:
        if s.get("n_only_a") or s.get("n_only_b"):
            caveats.append(f"{s['embedding']}/{s['dataset']} {s['a']} vs {s['b']} "
                           f"(collar {s['collar']:g}): {s['n_only_a']} files only in {s['a']}, "
                           f"{s['n_only_b']} only in {s['b']}; the test uses the "
                           f"{s['n_files']} common files.")
    failed = idx.results.get("failed") or []
    if failed:
        caveats.append(f"{len(failed)} failed jobs in the run (failures.csv).")
    if caveats:
        L += ["## Caveats", ""] + [f"- {c}" for c in caveats] + [""]
    return "\n".join(L), framing, cells


# ---------------------------------------------------------------------------
# v3 verdict (docs/framing.md, sections 8.2, 8.3 and 8.5)
# ---------------------------------------------------------------------------


def negate(st):
    """The statistic of B - A from that of A - B (the percentile CI is symmetric)."""
    if not st or not st.get("n_files"):
        return st
    out = dict(st, a=st["b"], b=st["a"], mean_diff=-st["mean_diff"], ci_low=-st["ci_high"],
               ci_high=-st["ci_low"])
    out["outcome"] = outcome(out)
    return out


def v3_cells(idx, sel, stats):
    """One dict per (embedding set, dataset) with the v3 claims, or [] without v3 results."""
    out = []
    for emb in idx.embeddings():
        base, factor = parse_embedding(emb)
        for ds in idx.datasets():
            chosen = sel.get(emb, {}).get(ds, {})
            if not any(m in chosen for m in ("P4", "B5", "P5")):
                continue
            c = {"embedding": emb, "base": base, "hop_factor": factor, "dataset": ds,
                 "p4_b3": find_stat(stats, emb, ds, "P4", "B3"),
                 "p4_b5": find_stat(stats, emb, ds, "P4", "B5"),
                 "p1_p5": find_stat(stats, emb, ds, "P1", "P5"),
                 "b4_b3": negate(find_stat(stats, emb, ds, "B3", "B4")),
                 "p4_dev_der": (chosen.get("P4") or {}).get("dev_causal_der"),
                 "p5": chosen.get("P5")}
            c["claim_c"] = outcome(c["p4_b3"])
            d = c["p4_b5"]
            if d and d.get("n_files"):
                ratio = d.get("cost_ratio_b_over_a")
                c["d_der_ok"] = d["ci_high"] <= CLAIM_D_MAX_DER_DELTA
                c["d_cost_ok"] = ratio is not None and ratio >= CLAIM_D_MIN_COST_RATIO
                c["claim_d"] = c["d_der_ok"] and c["d_cost_ok"]
            else:
                c["claim_d"] = None
            c["claim_e"] = outcome(c["p1_p5"])
            c["regime"] = outcome(c["b4_b3"])
            p5 = idx.config(emb, ds, "test", (chosen.get("P5") or {}).get("tag"), "causal")
            c["p5_test_recluster"] = (p5 or {}).get("recluster_fraction")
            out.append(c)
    return out


def _both(cells, key, good):
    """True if ``key`` is ``good`` on every dataset, None if a dataset has no value."""
    vals = [c[key] for c in cells]
    if not vals or any(v is None for v in vals):
        return None
    return all(v == good for v in vals)


def v3_groups(cells, datasets):
    """{(base, hop factor): summary over the datasets} of the v3 cells."""
    groups = {}
    for c in cells:
        groups.setdefault((c["base"], c["hop_factor"]), []).append(c)
    out = {}
    for key, cs in groups.items():
        complete = len({c["dataset"] for c in cs}) == len(datasets)
        out[key] = {"cells": cs, "embedding": cs[0]["embedding"],
                    "claim_c": _both(cs, "claim_c", "beats") if complete else None,
                    "claim_d": _both(cs, "claim_d", True) if complete else None,
                    "regime": _both(cs, "regime", "beats") if complete else None,
                    "p4_dev_der": (float(np.mean([c["p4_dev_der"] for c in cs]))
                                   if complete and all(c["p4_dev_der"] is not None for c in cs)
                                   else None)}
    return out


def _yes(v, yes="holds", no="fails"):
    return "no data" if v is None else yes if v else no


def v3_markdown(idx, sel, stats):
    """The v3 section of verdict.md: (lines, dict with the cells, groups and headline)."""
    cells = v3_cells(idx, sel, stats)
    if not cells:
        return [], {"cells": [], "groups": {}, "headline": None}
    groups = v3_groups(cells, idx.datasets())
    L = ["## v3: gated AHC, embedding rate, fixed schedule (docs/framing.md, section 8)", "",
         "Rules (fixed before the v3 results):", "",
         "- **CLAIM-C**: P4 beats B3 at a hop if the 95% CI of P4 - B3 is below 0 on both "
         "datasets for one embedding.",
         f"- **CLAIM-D**: P4 matches B5 if the upper CI bound of P4 - B5 is at most "
         f"+{CLAIM_D_MAX_DER_DELTA} points and B5 needs at least {CLAIM_D_MIN_COST_RATIO:g} "
         "times the CPU time of P4 (the rule of CLAIM-A). It holds for an embedding and a hop "
         "if it holds on both datasets. B5 runs at hop factors 4 and 8 only (8.4).",
         "- **CLAIM-E**: P1 beats the fixed schedule P5 if the CI of P1 - P5 is below 0.",
         "- **Regime**: multi-stage clustering recovers at a hop if the CI of B4 - B3 is "
         "below 0 on both datasets for one embedding.",
         "- **Headline (8.3 with 8.5)**: the headline candidate is CLAIM-D. If CLAIM-D holds "
         "at some hop for some embedding, the paper leads with gated AHC, and the main setting "
         "is the hop with the lowest dev DER of P4 (mean of the dev-selected P4 over the "
         "datasets); the other hops are the regime analysis. CLAIM-C is a reported result "
         "with a citation of Zhang et al. 2022 (checkpoint AHC). If CLAIM-D fails everywhere, "
         "the paper keeps the present framing (F3), adds E2, E3 and E5 as robustness results, "
         "and states the regime results as they are. Nothing is selected on test.", "",
         "| Embedding | Dataset | P4 - B3 [95% CI] | C | P4 - B5 [95% CI] | CPU B5/P4 | D | "
         "P1 - P5 [95% CI] | P5 n | P5 re-cl. % (dev, test) | E | B4 - B3 [95% CI] | Regime |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in cells:
        d = c["p4_b5"]
        ratio = ("-" if not d or d.get("cost_ratio_b_over_a") is None else
                 f"{ratio_text(d['cost_ratio_b_over_a'])}x")
        if c["claim_d"] is None:
            cd = "no data"
        else:
            cd = "holds" if c["claim_d"] else "fails (" + ", ".join(
                x for x, ok in (("DER", c["d_der_ok"]), ("compute", c["d_cost_ok"])) if not ok) + ")"
        p5 = c["p5"] or {}
        rate = p5.get("dev_recluster_rate")
        rec = (f"{100 * rate:.1f}" if rate is not None else "-") + ", " + (
            f"{100 * c['p5_test_recluster']:.1f}" if c["p5_test_recluster"] is not None else "-")

        def ci(st):
            return _ci(st) if st and st.get("n_files") else "-"

        L.append("| " + " | ".join([
            EMBEDDING_LABEL.get(c["embedding"], c["embedding"]),
            DATASET_LABEL.get(c["dataset"], c["dataset"]),
            ci(c["p4_b3"]), VERB[c["claim_c"]] if c["claim_c"] else "no data",
            ci(c["p4_b5"]), ratio, cd,
            ci(c["p1_p5"]), str(p5.get("period", "-")), rec,
            VERB[c["claim_e"]] if c["claim_e"] else "no data",
            ci(c["b4_b3"]), {"beats": "recovers", "ties": "ties", "loses": "B3 better",
                             None: "no data"}[c["regime"]]]) + " |")
    L += ["", "C, E: the outcome of P4 against B3 and of P1 against P5 (beats, ties with, loses "
          "to). P5 n: the period of P5 = round(1 / r), r = the dev re-cluster rate of the "
          "dev-selected P1 of the same cell. P5 re-cl.: r on the dev subset and the re-cluster "
          "rate of P5 on test.", ""]
    L += ["### Claims for each embedding and hop", ""]
    for (base, factor), g in sorted(groups.items(), key=lambda kv: (
            EMBEDDINGS.index(kv[0][0]) if kv[0][0] in EMBEDDINGS else 99, kv[0][1])):
        name = f"{EMBEDDING_LABEL.get(base, base)}, {BASE_HOP_S * factor:g} s hop"
        e_out = ", ".join(f"{DATASET_LABEL.get(c['dataset'], c['dataset'])}: P1 "
                          f"{VERB[c['claim_e']]} P5" for c in g["cells"])
        L.append(f"- {name}: CLAIM-C **{_yes(g['claim_c'])}**; CLAIM-D "
                 f"**{_yes(g['claim_d']) if factor > 1 else 'not tested (no B5 at this hop)'}**; "
                 f"CLAIM-E: {e_out}; regime: multi-stage clustering "
                 f"**{_yes(g['regime'], 'recovers', 'does not recover')}**.")
    L.append("")
    d_hold = [k for k, g in groups.items() if g["claim_d"]]
    c_hold = [k for k, g in groups.items() if g["claim_c"]]
    main = {}
    for base in sorted({k[0] for k in groups}):
        hops = {k[1]: g["p4_dev_der"] for k, g in groups.items()
                if k[0] == base and g["p4_dev_der"] is not None}
        if hops:
            main[base] = min(hops, key=lambda f: (hops[f], f))
    L += ["### Headline (8.3 with 8.5)", ""]

    def hop_text(k):
        return f"{EMBEDDING_LABEL.get(k[0], k[0])}, {BASE_HOP_S * k[1]:g} s hop"

    if d_hold:
        headline = "gated AHC"
        L.append("**Lead with gated AHC (CLAIM-D).** CLAIM-D holds for: "
                 + "; ".join(hop_text(k) for k in sorted(d_hold)) + ". The gate keeps the "
                 "accuracy of AHC at every step (B5) with a fraction of its compute. Present "
                 "the gate as complementary to checkpoint AHC (Zhang et al. 2022): the gate "
                 "reduces the number of AHC steps, checkpoint AHC the cost of each step.")
    else:
        headline = "present framing (F3)"
        L.append("**CLAIM-D fails everywhere.** Keep the present framing (F3). Add E2 (hop), "
                 "E3 (fixed schedule) and E5 (label stability) as robustness results, and "
                 "state the regime results as they are.")
    L.append("")
    for base, f in sorted(main.items()):
        per = ", ".join(f"{BASE_HOP_S * k[1]:g} s: {g['p4_dev_der']:.2f}"
                        for k, g in sorted(groups.items()) if k[0] == base
                        and g["p4_dev_der"] is not None)
        L.append(f"- Main setting for {EMBEDDING_LABEL.get(base, base)}: hop "
                 f"{BASE_HOP_S * f:g} s (lowest mean dev DER of the dev-selected P4: {per}).")
    L.append("- CLAIM-C (a reported result; cite Zhang et al. 2022): "
             + ("holds for " + "; ".join(hop_text(k) for k in sorted(c_hold)) if c_hold
                else "holds nowhere") + ".")
    L.append("")
    return L, {"cells": cells, "groups": groups, "headline": headline, "main_hop": main,
               "claim_d": sorted(d_hold), "claim_c": sorted(c_hold)}


# ---------------------------------------------------------------------------
# Tables (Markdown and plain LaTeX)
# ---------------------------------------------------------------------------

TEX_ESCAPE = {"_": r"\_", "%": r"\%", "&": r"\&", "#": r"\#", "$": r"\$", "{": r"\{",
              "}": r"\}", "~": r"\textasciitilde{}", "^": r"\^{}", "<": r"$<$", ">": r"$>$",
              "\\": r"\textbackslash{}"}
# Markup tokens in cell text, replaced per output format.
TOKENS = {"{dag}": ("\u2020", r"$^\dagger$"), "{times}": ("\u00d7", r"$\times$"),
          "{pm}": ("\u00b1", r"$\pm$"), "{le}": ("\u2264", r"$\leq$"),
          "{star}": ("*", r"$^{*}$")}


def tex_escape(text):
    text = str(text)
    marks = {}
    for i, tok in enumerate(TOKENS):
        marks[tok] = f"\x00{i}\x00"
        text = text.replace(tok, marks[tok])
    text = "".join(TEX_ESCAPE.get(ch, ch) for ch in text)
    for tok, mark in marks.items():
        text = text.replace(mark, TOKENS[tok][1])
    return text.replace("\u2212", "-")


def md_text(text):
    text = str(text)
    for tok, (md, _) in TOKENS.items():
        text = text.replace(tok, md)
    return text


class Table:
    def __init__(self, title, label, header, rows, notes=(), align=None, wide=True):
        self.title, self.label, self.header, self.rows = title, label, header, rows
        self.wide = wide   # LaTeX: table* (both columns of a 2-column paper) or table
        self.notes = list(notes)
        self.align = align or ("l" + "r" * (len(header) - 1))

    def markdown(self):
        L = [f"### {md_text(self.title)}", "",
             "| " + " | ".join(md_text(h) for h in self.header) + " |",
             "|" + "|".join("---" if a == "l" else "---:" for a in self.align) + "|"]
        L += ["| " + " | ".join(md_text(c) for c in r) + " |" for r in self.rows]
        if self.notes:
            L += [""] + [md_text(n) for n in self.notes]
        return "\n".join(L) + "\n"

    def latex(self):
        cols = "|".join(self.align)
        env = "table*" if self.wide else "table"
        caption = self.title.split(": ", 1)[1] if self.title.startswith("Table ") else self.title
        L = [r"\begin{" + env + "}[t]", r"\centering", r"\caption{" + tex_escape(caption) + "}",
             r"\label{" + self.label + "}", r"\footnotesize",
             r"\setlength{\tabcolsep}{" + ("3pt" if self.wide else "2pt") + "}",
             r"\begin{tabular}{" + cols + "}", r"\hline",
             " & ".join(tex_escape(h) for h in self.header) + r" \\", r"\hline"]
        for r in self.rows:
            if r and r[0].startswith("--"):          # group separator
                L.append(r"\hline")
                continue
            L.append(" & ".join(tex_escape(c) for c in r) + r" \\")
        L += [r"\hline", r"\end{tabular}"]
        if self.notes:
            L += [r"\par\smallskip", r"\parbox{\linewidth}{\scriptsize " +
                  r" \\ ".join(tex_escape(n) for n in self.notes) + "}"]
        L += [r"\end{" + env + "}", ""]
        return "\n".join(L)


def fmt(v, digits=2):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "-"
    return f"{v:.{digits}f}"


def fmt_ms(v):
    if v is None:
        return "-"
    return f"{v:.3f}" if v < 1 else f"{v:.2f}" if v < 10 else f"{v:.1f}"


def components(row):
    """(missed, false alarm, confusion) of a config row, or None if the results lack them."""
    if not row:
        return None
    vals = []
    for keys in COMPONENT_KEYS.values():
        v = next((row[k] for k in keys if row.get(k) is not None), None)
        vals.append(v)
    return vals if any(v is not None for v in vals) else None


def method_rows(idx, sel, emb, ds):
    """One dict per dev-selected method on test: the numbers of the main table."""
    out = []
    chosen = sel.get(emb, {}).get(ds, {})
    for m in METHODS:
        if m not in chosen:
            continue
        tag = chosen[m]["tag"]
        fin = idx.config(emb, ds, "test", tag, "final")
        cau = idx.config(emb, ds, "test", tag, "causal") if m in STREAMING else None
        if fin is None and cau is None:
            continue
        main = cau or fin
        rf = main.get("recluster_fraction")
        out.append({
            "method": m, "tag": tag,
            "causal_der": cau["der"] if cau else None,
            "causal_der_c0": (idx.config(emb, ds, "test", tag, "causal", 0.0) or {}).get("der")
            if m in STREAMING else None,
            "final_der": fin["der"] if fin else None,
            "final_der_c0": (idx.config(emb, ds, "test", tag, "final", 0.0) or {}).get("der"),
            "final_kind": ("offline" if m in OFFLINE else "causal" if m == "B3"
                           else "end of stream"),
            "components": components(main),
            "recluster_pct": 100 * rf if rf is not None else None,
            "cpu_ms_step": main.get("cpu_ms_per_step_mean"),
            "cpu_s_audio_h": main.get("cpu_s_per_audio_hour"),
            "spk_ok_pct": main.get("speaker_count_correct_pct"),
            "n_files": main.get("n_files_scored"),
            "missing": len(main.get("missing_files") or []),
            "dev_selected": chosen[m],
        })
    return out


def main_table(idx, sel, emb, ds, n_table):
    rows_data = method_rows(idx, sel, emb, ds)
    ami = ds == "ami"
    has_comp = any(r["components"] for r in rows_data)
    header = ["Method", "Causal DER"]
    if ami:
        header += ["Causal c=0"]
    header += ["Final DER"]
    if has_comp:
        header += ["Miss", "FA", "Conf."]
    header += ["Re-cl. %", "ms/step", "CPU s/h", "Spk. acc. %", "Files"]
    rows = []
    for r in rows_data:
        name = METHOD_SHORT[r["method"]] + ("{star}" if r["method"] in GATED else "")
        fin = fmt(r["final_der"])
        if r["final_kind"] == "end of stream" and r["final_der"] is not None:
            fin += "{dag}"
        cells = [name, fmt(r["causal_der"]) if r["causal_der"] is not None else "n/a"]
        if ami:
            cells += [fmt(r["causal_der_c0"]) if r["causal_der_c0"] is not None else "n/a"]
        cells += [fin]
        if has_comp:
            cells += [fmt(v) for v in (r["components"] or (None, None, None))]
        cells += [fmt(r["recluster_pct"], 1) if r["method"] in STREAMING else "n/a",
                  fmt_ms(r["cpu_ms_step"]) if r["method"] in STREAMING else "n/a",
                  fmt(r["cpu_s_audio_h"], 1), fmt(r["spk_ok_pct"], 0),
                  str(int(r["n_files"])) + (f" ({r['missing']} missing)" if r["missing"] else "")
                  if r["n_files"] is not None else "-"]
        rows.append(cells)
    taus = ", ".join(f"{m} {THRESHOLD_NAME[m]} {r['dev_selected'].get('threshold')}"
                     for r in rows_data for m in [r["method"]] if m in GATED)
    notes = [
        "DER in %, collar 0.25 s" + (" (Causal c=0: causal DER with collar 0)" if ami else "")
        + ", overlapped speech scored, oracle VAD. Causal DER: the label emitted when each "
        "embedding arrived (the streaming output). n/a: offline method. B1, B2: offline; B3: "
        "naive online; B4: multi-stage; P1: kNN-gated multi-stage"
        + ("; P2: kNN-gated B3 + B4" if any(r["method"] == "P2" for r in rows_data) else "")
        + ("; P3: P1 with a nearest-centroid gate instead of the kNN vote"
           if any(r["method"] == "P3" for r in rows_data) else "")
        + ("; P4: the P1 gate in front of AHC on the last 600 embeddings"
           if any(r["method"] == "P4" for r in rows_data) else "")
        + ("; B5: that AHC at every step" if any(r["method"] == "B5" for r in rows_data) else "")
        + ("; P5: one B4 step on every n-th embedding, the kNN vote label in between"
           if any(r["method"] == "P5" for r in rows_data) else "") + ".",
        "Final DER: offline result for B1 and B2; equal to the causal DER for B3 (no "
        "re-cluster); {dag} labels at the end of the stream (no extra re-cluster; not "
        "a streaming output) for B4 and the gated methods.",
        "Settings selected on the dev split only. {star} gate threshold with the lowest causal "
        "DER on the dev subset" + (f" ({taus})." if taus else "."),
        "Re-cl.: share of steps with a full re-cluster. ms/step: CPU ms per embedding "
        "(streaming only). CPU s/h: CPU seconds per audio hour. Spk. acc.: share of files with "
        "the correct number of speakers (>= 2 s of speech), causal output for streaming "
        "methods. CPU: one core, time.process_time.",
    ]
    if not has_comp:
        notes.append("Missed speech, false alarm and confusion are not in the results "
                     "(dscore reports DER and JER only). With oracle VAD, missed speech and "
                     "false alarm are nearly the same for every method, so the DER "
                     "differences are mostly speaker confusion.")
    title = (f"Table {n_table}: {DATASET_LABEL.get(ds, ds)} test, "
             f"{EMBEDDING_LABEL.get(emb, emb)} embeddings")
    return Table(title, f"tab:{ds}-{emb}", header, rows, notes,
                 align="l" + "r" * (len(header) - 1))


def summary_table(idx, sel, stats, n_table):
    """Compact streaming table for the paper: all datasets and the hop-1 embeddings.

    The derived sets of v3 (larger hop) are in the hop table (``hop_table``).
    """
    header = ["Set", "Emb.", "Method", "DER", "ms/step", "Saving", "Re-cl. %"]
    rows = []
    first = True
    for ds in idx.datasets():
        for emb in idx.embeddings(hop1=True):
            data = {r["method"]: r for r in method_rows(idx, sel, emb, ds)}
            if not any(m in data for m in STREAMING):
                continue
            if not first:
                rows.append(["--"])
            first = False
            b4 = data.get("B4", {}).get("cpu_ms_step")
            for m in STREAMING:
                if m not in data:
                    continue
                r = data[m]
                ratio = "-"
                if b4 and r["cpu_ms_step"]:
                    ratio = f"{ratio_text(b4 / r['cpu_ms_step'])}{{times}}"
                rows.append([DATASET_SHORT.get(ds, ds), EMBEDDING_SHORT.get(emb, emb),
                             METHOD_SHORT[m] + ("{star}" if m in GATED else ""),
                             fmt(r["causal_der"]), fmt_ms(r["cpu_ms_step"]), ratio,
                             fmt(r["recluster_pct"], 1)])
    notes = ["Test sets. DER: causal (online) DER in %, collar 0.25 s. ms/step: CPU ms per "
             "embedding. Saving: CPU time of B4 divided by that of the method. Re-cl.: share of "
             "steps with a full re-cluster. {star} dev-selected vote threshold. VoxC.: "
             "VoxConverse; Res.: Resemblyzer."]
    return Table(f"Table {n_table}: Streaming methods, causal DER and compute", "tab:streaming",
                 header, rows, notes, align="lllrrrr", wide=False)


def stats_table(stats, n_table):
    header = ["Set", "Emb.", "c", "A - B", "Files", "Mean diff. [95% CI]", "p",
              "Pooled", "CPU ratio [95% CI]"]
    rows = []
    for s in stats:
        ratio = cost_text(s)
        rows.append([DATASET_SHORT.get(s["dataset"], s["dataset"]),
                     EMBEDDING_SHORT.get(s["embedding"], s["embedding"]), f"{s['collar']:g}",
                     f"{s['a']} - {s['b']}", str(s["n_files"]),
                     _ci(s) if s.get("n_files") else "-", _p(s.get("wilcoxon_p")),
                     f"{s['pooled_diff']:+.2f}" if s.get("pooled_diff") is not None else "-",
                     ratio])
    notes = ["Paired per-file comparison on test, causal DER (points). Mean diff.: mean of the "
             "per-file differences A - B (negative: A is better), percentile bootstrap 95% CI "
             "over files (fixed seed). p: two-sided Wilcoxon signed-rank test. Pooled: "
             "difference A - B of the dscore DERs. CPU ratio: "
             "total CPU time of the costlier method divided by that of the cheaper one, "
             "bootstrap 95% CI. c: collar in s."]
    return Table(f"Table {n_table}: Paired statistics", "tab:stats", header, rows, notes,
                 align="lllllrrrr")


def dev_sweep(idx, sel, emb, ds, method="P1"):
    """Dev-subset points of the vote threshold sweep: one dict per threshold."""
    pts = []
    for tag in idx.tags(emb, ds, "dev", method):
        c = idx.config(emb, ds, "dev", tag, "causal")
        if c is None:
            continue
        pf = idx.per_file(emb, ds, "dev", tag, "causal")
        pts.append({"tag": tag, "threshold": (c.get("params") or {}).get("threshold"),
                    "pooled_der": c["der"], "files": pf,
                    "mean_file_der": float(np.mean([r["der"] for r in pf.values()])) if pf else None,
                    "recluster_pct": 100 * c["recluster_fraction"]
                    if c.get("recluster_fraction") is not None else None,
                    "cpu_ms_step": c.get("cpu_ms_per_step_mean"),
                    "selected": sel.get(emb, {}).get(ds, {}).get(method, {}).get("tag") == tag})
    pts = [p for p in pts if p["threshold"] is not None]
    return sorted(pts, key=lambda p: p["threshold"])


def dev_reference(idx, sel, emb, ds, method, files):
    """Mean per-file causal dev DER of a reference method on ``files``.

    Returns (mean, number of files found, config row). The B4 config row is
    on the same dev subset as P1; the B3 row is on the whole dev split.
    """
    tag = sel.get(emb, {}).get(ds, {}).get(method, {}).get("tag")
    if tag is None and method == "B4":
        tags = idx.tags(emb, ds, "dev", "B4")
        tag = tags[-1] if tags else None
    if tag is None:
        return None, 0, None
    pf = idx.per_file(emb, ds, "dev", tag, "causal")
    vals = [pf[f]["der"] for f in files if f in pf]
    return (float(np.mean(vals)) if vals else None), len(vals), idx.config(
        emb, ds, "dev", tag, "causal")


def dev_sweep_figure_data(idx, sel, emb, ds, method="P1"):
    """The data of one dev-sweep figure panel, or None if there is no sweep.

    The curve is the pooled causal DER, because the selection uses the pooled
    causal DER. Thus the star is at the minimum of the curve. The B4 reference
    is pooled if its dev run covers the same files. Otherwise, and always for
    B3, the reference is the mean of the per-file DERs on the same files. The
    B3 dev run covers the whole dev split, so B3 has no pooled value on the
    subset. "kind" of each reference tells which value it is.
    """
    pts = dev_sweep(idx, sel, emb, ds, method)
    if not pts:
        return None
    files = sorted(pts[0]["files"])
    sel_pts = [p for p in pts if p["selected"]]
    refs = {}
    for ref in ("B4", "B3"):
        v, n, c = dev_reference(idx, sel, emb, ds, ref, files)
        if ref == "B4" and c and c.get("n_files_scored") == len(files):
            refs[ref] = {"der": c["der"], "kind": "pooled", "n_files": len(files)}
        elif v is not None:
            refs[ref] = {"der": v, "kind": "file mean", "n_files": n}
    return {"threshold": [p["threshold"] for p in pts],
            "der": [p["pooled_der"] for p in pts],
            "recluster_pct": [p["recluster_pct"] for p in pts],
            "selected": ({"threshold": sel_pts[0]["threshold"], "der": sel_pts[0]["pooled_der"],
                          "recluster_pct": sel_pts[0]["recluster_pct"]} if sel_pts else None),
            "references": refs, "n_files": len(files)}


def hop_table(idx, sel, n_table):
    """E2: causal DER (final DER for B1) of each method at each hop, on test.

    None if the results have no derived set.
    """
    groups = {}
    for emb in idx.embeddings():
        base, factor = parse_embedding(emb)
        groups.setdefault(base, {})[factor] = emb
    factors = sorted({f for g in groups.values() for f in g})
    if factors == [1] or not factors:
        return None
    header = ["Set", "Emb.", "Method"] + [f"{BASE_HOP_S * f:g} s" for f in factors] + \
             [f"ms/step {BASE_HOP_S * f:g} s" for f in factors]
    rows, first = [], True
    for ds in idx.datasets():
        for base, by_f in groups.items():
            data = {f: {r["method"]: r for r in method_rows(idx, sel, e, ds)}
                    for f, e in by_f.items()}
            methods = [m for m in METHODS if m != "B2" and any(m in d for d in data.values())]
            if not methods:
                continue
            if not first:
                rows.append(["--"])
            first = False
            for m in methods:
                ders, ms = [], []
                for f in factors:
                    r = data.get(f, {}).get(m)
                    v = None if r is None else r["final_der"] if m in OFFLINE else r["causal_der"]
                    ders.append(fmt(v))
                    ms.append(fmt_ms(r["cpu_ms_step"]) if r and m in STREAMING else "-")
                rows.append([DATASET_SHORT.get(ds, ds), EMBEDDING_SHORT.get(base, base),
                             METHOD_SHORT[m] + ("{star}" if m in GATED else "")] + ders + ms)
    notes = ["Test sets. E2 (docs/framing.md, section 8): the embedding hop is 0.4 s x the hop "
             "factor (the mean of 1, 4 or 8 consecutive embeddings). DER: causal (online) DER "
             "in %, collar 0.25 s (B1: offline). All settings are selected on dev for each hop. "
             "{star} dev-selected vote threshold. -: the method did not run at this hop (B5 runs "
             "at the larger hops only; B2 and P2 run at hop 0.4 s only)."]
    return Table(f"Table {n_table}: Causal DER and CPU against the embedding hop (E2)",
                 "tab:hop", header, rows, notes, align="lll" + "r" * (2 * len(factors)))


def stability_table(idx, sel, n_table):
    """E5: label changes and spurious label changes per minute of speech (causal, test).

    One block per dataset and embedding set. None if the results have no E5 columns.
    """
    header = ["Set", "Emb.", "Method", "Changes/min", "Spurious/min", "Spurious %", "Files"]
    rows, first = [], True
    for ds in idx.datasets():
        for emb in idx.embeddings():
            chosen = sel.get(emb, {}).get(ds, {})
            block = []
            for m in STREAMING:
                if m not in chosen:
                    continue
                pf = idx.per_file(emb, ds, "test", chosen[m]["tag"], "causal")
                vals = [r for r in pf.values() if r.get("label_changes_per_min") is not None]
                if not vals:
                    continue
                n_ch = sum(r.get("n_label_changes") or 0 for r in vals)
                n_sp = sum(r.get("n_spurious_changes") or 0 for r in vals)
                block.append([DATASET_SHORT.get(ds, ds), EMBEDDING_SHORT.get(emb, emb),
                              METHOD_SHORT[m] + ("{star}" if m in GATED else ""),
                              fmt(float(np.mean([r["label_changes_per_min"] for r in vals]))),
                              fmt(float(np.mean([r["spurious_changes_per_min"] for r in vals]))),
                              fmt(100.0 * n_sp / n_ch, 1) if n_ch else "-", str(len(vals))])
            if not block:
                continue
            if not first:
                rows.append(["--"])
            first = False
            rows += block
    if not rows:
        return None
    notes = ["Test sets, causal output. E5 (docs/framing.md, section 8): Changes/min: the "
             "number of label changes between consecutive embeddings per minute of oracle "
             "speech (mean over files). Spurious/min: changes where the dominant reference "
             "speaker of the two embeddings is the same (the speaker with the most reference "
             "speech in the span of each embedding). Spurious %: share of the changes that are "
             "spurious (all files together). {star} dev-selected vote threshold."]
    return Table(f"Table {n_table}: Label stability (E5)", "tab:stability", header, rows,
                 notes, align="lllrrrr")


def sweep_table(idx, sel, n_table, method="P1"):
    header = ["Set", "Emb.", "Vote thr." if method != "P3" else "Gate sim.", "DER pooled",
              "DER file mean", "Re-cl. %", "ms/step"]
    rows, first = [], True
    for ds in idx.datasets():
        for emb in idx.embeddings():
            pts = dev_sweep(idx, sel, emb, ds, method)
            if not pts:
                continue
            if not first:
                rows.append(["--"])
            first = False
            files = sorted(pts[0]["files"])
            for p in pts:
                rows.append([DATASET_SHORT.get(ds, ds), EMBEDDING_SHORT.get(emb, emb),
                             f"{p['threshold']:g}" + ("{star}" if p["selected"] else ""),
                             fmt(p["pooled_der"]), fmt(p["mean_file_der"]),
                             fmt(p["recluster_pct"], 1), fmt_ms(p["cpu_ms_step"])])
            for ref in ("B4", "B3"):
                v, n, c = dev_reference(idx, sel, emb, ds, ref, files)
                if v is None:
                    continue
                same = ref == "B4" and c and c.get("n_files_scored") == len(files)
                rf = (c or {}).get("recluster_fraction")
                rows.append([DATASET_SHORT.get(ds, ds), EMBEDDING_SHORT.get(emb, emb), ref,
                             fmt(c["der"]) if same else "-",
                             fmt(v) + ("" if n == len(files) else f" ({n} files)"),
                             fmt(100 * rf, 1) if rf is not None else "-",
                             fmt_ms((c or {}).get("cpu_ms_per_step_mean"))])
    notes = [f"Dev subset. {method} causal DER (%) as the {THRESHOLD_NAME[method]} varies; {{star}} the "
             "dev-selected threshold (lowest pooled causal DER). File mean: mean of the per-file "
             "DERs on the same files, also for the B4 and B3 reference rows. B3 has no pooled "
             "value here: its dev run covers the whole dev split, not only the subset."]
    if not rows:
        return None
    return Table(f"Table {n_table}: {method} {THRESHOLD_NAME[method]} on the dev subset",
                 f"tab:{method.lower()}-dev", header, rows, notes, align="llrrrrr")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------


def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 7, "axes.titlesize": 7, "axes.labelsize": 7, "legend.fontsize": 6.5,
        "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "axes.linewidth": 0.6,
        "lines.linewidth": 1.0, "lines.markersize": 4, "pdf.fonttype": 42, "ps.fonttype": 42,
        "savefig.dpi": 300, "axes.grid": True, "grid.linewidth": 0.3, "grid.alpha": 0.5,
        "font.family": "DejaVu Sans"})
    return plt


def _save(fig, out, name):
    paths = []
    for ext in ("png", "pdf"):
        p = os.path.join(out, f"{name}.{ext}")
        fig.savefig(p, bbox_inches="tight")
        paths.append(p)
    return paths


def _panels(plt, idx, width, height):
    dss, embs = idx.datasets(), idx.embeddings(framing=True)
    fig, axes = plt.subplots(len(dss), len(embs), figsize=(width, height), squeeze=False)
    return fig, axes, dss, embs


def fig_tradeoff(plt, idx, sel, out):
    """(a) Test causal DER against CPU ms per step, one point per method."""
    fig, axes, dss, embs = _panels(plt, idx, 3.5, 3.3)
    handles = {}
    for i, ds in enumerate(dss):
        for j, emb in enumerate(embs):
            ax = axes[i][j]
            data = {r["method"]: r for r in method_rows(idx, sel, emb, ds)}
            for m in GATED:   # the other thresholds of P1/P2/P3 on test: the trade-off curve
                if m in FIG_OMIT:
                    continue
                tags = idx.tags(emb, ds, "test", m)
                pts = []
                for tag in tags:
                    c = idx.config(emb, ds, "test", tag, "causal")
                    if c and c.get("cpu_ms_per_step_mean"):
                        pts.append(((c.get("params") or {}).get("threshold", 0),
                                    c["cpu_ms_per_step_mean"], c["der"]))
                if len(pts) > 1:
                    pts.sort()
                    h, = ax.plot([p[1] for p in pts], [p[2] for p in pts], ls="-", lw=0.6,
                                 color=COLOR[m], alpha=0.5, marker=MARKER[m], mfc="none",
                                 ms=3, zorder=2)
                    handles[f"{m}, other thresholds"] = h
            for m in STREAMING:
                r = data.get(m) if m not in FIG_OMIT else None
                if r and r["cpu_ms_step"] and r["causal_der"] is not None:
                    h = ax.scatter(r["cpu_ms_step"], r["causal_der"], color=COLOR[m],
                                   marker=MARKER[m], s=22, zorder=3, edgecolor="black",
                                   linewidth=0.4)
                    handles[METHOD_LABEL[m] if m not in GATED
                            else f"{METHOD_LABEL[m] if PAPER_NAMES else m}, dev-selected threshold"] = h
            if "B1" in data and data["B1"]["final_der"] is not None:
                h = ax.axhline(data["B1"]["final_der"], color=COLOR["B1"], ls=":", lw=0.8)
                handles[METHOD_LABEL["B1"] if PAPER_NAMES else "B1 AHC (offline)"] = h
            ax.set_xscale("log")
            ax.set_title(f"{DATASET_LABEL.get(ds, ds)}, {EMBEDDING_LABEL.get(emb, emb)}")
            if i == len(dss) - 1:
                ax.set_xlabel("CPU ms per step (log)")
            if j == 0:
                ax.set_ylabel("Causal DER (%)")
    order = sorted(handles, key=lambda k: (k[:2] not in METHODS, k))
    rows = (len(order) + 1) // 2
    fig.tight_layout(rect=(0, 0.035 + 0.04 * rows, 1, 1))
    fig.legend([handles[k] for k in order], order, loc="lower center", ncol=2,
               frameon=False, handlelength=1.5, columnspacing=1.0)
    paths = _save(fig, out, "fig_tradeoff")
    plt.close(fig)
    return paths


def fig_threshold_dev(plt, idx, sel, out, method="P1"):
    """(b) Causal DER and re-cluster rate of a gated method against its threshold (dev subset).

    The top row shows the pooled causal DER, the selection criterion (see
    dev_sweep_figure_data). The data of each panel comes from that function.
    """
    cells = [(ds, emb, d) for ds in idx.datasets() for emb in idx.embeddings(framing=True)
             for d in [dev_sweep_figure_data(idx, sel, emb, ds, method)] if d]
    if not cells:
        return []
    fig, axes = plt.subplots(2, len(cells), figsize=(7.0, 2.9), squeeze=False, sharex=True)
    handles = {}
    for j, (ds, emb, d) in enumerate(cells):
        x = d["threshold"]
        top, bot = axes[0][j], axes[1][j]
        h, = top.plot(x, d["der"], color=COLOR[method], marker=MARKER[method], ms=3.5)
        handles[f"{method} ({THRESHOLD_NAME[method]}), pooled"] = h
        s = d["selected"]
        if s:
            h = top.scatter([s["threshold"]], [s["der"]], marker="*", s=70,
                            color=COLOR[method], edgecolor="black", linewidth=0.4, zorder=4)
            handles["dev-selected (lowest pooled DER)"] = h
            bot.scatter([s["threshold"]], [s["recluster_pct"]], marker="*", s=70,
                        color=COLOR[method], edgecolor="black", linewidth=0.4, zorder=4)
        bot.plot(x, d["recluster_pct"], color=COLOR[method], marker=MARKER[method], ms=3.5)
        for ref, ls in (("B4", "--"), ("B3", "-.")):
            r = d["references"].get(ref)
            if r is not None:
                h = top.axhline(r["der"], color=COLOR[ref], ls=ls, lw=0.9)
                kind = "pooled" if r["kind"] == "pooled" else "file mean, same files"
                handles[f"{METHOD_LABEL[ref]} ({kind})"] = h
        bot.axhline(100.0, color=COLOR["B4"], ls="--", lw=0.9)
        bot.axhline(0.0, color=COLOR["B3"], ls="-.", lw=0.9)
        bot.set_ylim(-5, 105)
        top.margins(y=0.12)
        top.set_title(f"{DATASET_LABEL.get(ds, ds)}, {EMBEDDING_LABEL.get(emb, emb)}\n"
                      f"{d['n_files']} dev files")
        bot.set_xlabel(THRESHOLD_NAME[method].capitalize())
        if j == 0:
            top.set_ylabel("Causal DER\npooled (%)")
            bot.set_ylabel("Re-cluster rate (%)")
    fig.align_ylabels(axes[:, 0])
    ncol = min(len(handles), 3)
    fig.tight_layout(rect=(0, 0.05 + 0.04 * ((len(handles) + ncol - 1) // ncol), 1, 1))
    fig.legend(list(handles.values()), list(handles.keys()), loc="lower center",
               ncol=ncol, frameon=False)
    paths = _save(fig, out, "fig_threshold_dev" if method == "P1" else
                  f"fig_threshold_dev_{method.lower()}")
    plt.close(fig)
    return paths


def fig_paired(plt, idx, stats, out, a="P1", b="B4"):
    """(c) Per-file paired differences A - B of the causal DER (test), sorted."""
    fig, axes, dss, embs = _panels(plt, idx, 3.5, 3.1)
    any_data = False
    for i, ds in enumerate(dss):
        for j, emb in enumerate(embs):
            ax = axes[i][j]
            s = find_stat(stats, emb, ds, a, b)
            ax.set_title(f"{DATASET_LABEL.get(ds, ds)}, {EMBEDDING_LABEL.get(emb, emb)}")
            if not s or not s.get("n_files"):
                ax.text(0.5, 0.5, "no data", transform=ax.transAxes, ha="center")
                continue
            any_data = True
            d = np.sort(np.array(list(s["diffs"].values())))
            colors = [COLOR["P1"] if v > 0 else COLOR["B4"] for v in d]
            ax.axhspan(s["ci_low"], s["ci_high"], color="0.75", alpha=0.6, lw=0, zorder=0)
            ax.bar(np.arange(len(d)), d, width=0.85, color=colors, linewidth=0, zorder=2)
            ax.axhline(0, color="black", lw=0.5, zorder=3)
            ax.axhline(s["mean_diff"], color="black", ls="--", lw=0.7, zorder=3)
            ax.text(0.03, 0.95, f"n={s['n_files']}, mean {s['mean_diff']:+.2f}\n"
                    f"95% CI [{s['ci_low']:+.2f}, {s['ci_high']:+.2f}]",
                    transform=ax.transAxes, va="top", fontsize=6, zorder=4,
                    bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8, "pad": 1})
            ax.set_xticks([])
            if i == len(dss) - 1:
                ax.set_xlabel("Files (sorted)")
            if j == 0:
                ax.set_ylabel(f"{a} - {b} causal DER (pts)")
    if not any_data:
        plt.close(fig)
        return []
    fig.tight_layout()
    paths = _save(fig, out, f"fig_paired_{a.lower()}_{b.lower()}")
    plt.close(fig)
    return paths


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

STATS_FIELDS = ("embedding", "dataset", "collar", "a", "b", "tag_a", "tag_b", "n_files",
                "n_only_a", "n_only_b", "mean_a", "mean_b", "mean_diff", "median_diff",
                "ci_low", "ci_high", "wilcoxon_p", "outcome", "n_a_better", "n_b_better",
                "n_equal", "pooled_der_a", "pooled_der_b", "pooled_diff",
                "cost_ratio_b_over_a", "cost_ratio_ci_low", "cost_ratio_ci_high",
                "cpu_ms_step_a", "cpu_ms_step_b")
# Columns of the CLAIM-F rows (only when the results have P6).
P6_FIELDS = ("timer_s", "period", "recluster_a", "recluster_b", "eligible", "claim_f")


def analyze(source, out, n_boot=10000, seed=0, figures=True):
    """Write every output file. Returns a dict with the framing and the paths."""
    os.makedirs(out, exist_ok=True)
    results, per_file = load(source)
    idx = Index(results, per_file)
    sel, warnings = select_settings(idx)
    stats = compute_stats(idx, sel, n_boot, seed)
    stats += p6_stats(idx, sel, n_boot, seed)

    tables = [summary_table(idx, sel, stats, 1)]
    n = 2
    for ds in idx.datasets():
        for emb in idx.embeddings():
            if method_rows(idx, sel, emb, ds):
                tables.append(main_table(idx, sel, emb, ds, n))
                n += 1
    tables.append(stats_table(stats, n))
    n += 1
    for m in GATED:
        t = sweep_table(idx, sel, n, m)
        if t:
            tables.append(t)
            n += 1
    for fn in (hop_table, stability_table):
        t = fn(idx, sel, n)
        if t:
            tables.append(t)
            n += 1

    head = ["# Paper tables", "", f"Source: `{source}`. Bootstrap: {n_boot} resamples, seed "
            f"{seed}.", ""]
    if results.get("quick"):
        head += ["**QUICK run**: pipeline-check numbers, not results.", ""]
    if warnings:
        head += ["Warnings:", ""] + [f"- {w}" for w in warnings] + [""]
    with open(os.path.join(out, "tables.md"), "w") as f:
        f.write("\n".join(head) + "\n" + "\n".join(t.markdown() for t in tables))
    with open(os.path.join(out, "tables.tex"), "w") as f:
        f.write("% Generated by tools/analyze_results.py from " + tex_escape(source) + "\n")
        f.write("% Plain LaTeX tabular (no booktabs). Use \\input{tables.tex}.\n\n")
        f.write("\n".join(t.latex() for t in tables))

    with open(os.path.join(out, "stats.json"), "w") as f:
        json.dump({"source": source, "n_boot": n_boot, "seed": seed, "selection": sel,
                   "warnings": warnings, "comparisons": stats}, f, indent=1, default=str)
    with open(os.path.join(out, "stats.csv"), "w", newline="") as f:
        fields = STATS_FIELDS + (P6_FIELDS if any("claim_f" in x for x in stats) else ())
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for s in stats:
            w.writerow({k: s.get(k) for k in fields})

    text, framing, cells = verdict_markdown(idx, sel, stats, warnings, source)
    with open(os.path.join(out, "verdict.md"), "w") as f:
        f.write(text)

    figs = []
    if figures:
        plt = _mpl()
        figs += fig_tradeoff(plt, idx, sel, out)
        figs += fig_threshold_dev(plt, idx, sel, out, "P1")
        figs += fig_paired(plt, idx, stats, out, "P1", "B4")
        for m in ("P2", "P3"):
            if any(m in (s["a"], s["b"]) for s in stats):
                figs += fig_threshold_dev(plt, idx, sel, out, m)
        if any((s["a"], s["b"]) == ("P1", "P3") for s in stats):
            figs += fig_paired(plt, idx, stats, out, "P1", "P3")
    return {"framing": framing, "cells": cells, "stats": stats, "selection": sel,
            "warnings": warnings, "figures": figs, "out": out,
            "v3": v3_markdown(idx, sel, stats)[1],
            "claim_f": [s for s in stats if s.get("b", "").startswith("P6 ")]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("results", help="results/ directory or results.zip of the notebook")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--n-boot", type=int, default=10000, help="bootstrap resamples (10000)")
    ap.add_argument("--seed", type=int, default=0, help="bootstrap seed (0)")
    ap.add_argument("--no-figures", action="store_true", help="skip the figures")
    ap.add_argument("--paper-names", action="store_true",
                    help="use method names without the B/P codes in tables and figures")
    ap.add_argument("--fig-omit", nargs="*", default=[],
                    help="methods to leave out of fig_tradeoff (for example P2)")
    args = ap.parse_args(argv)
    FIG_OMIT.update(args.fig_omit)
    if args.paper_names:
        global PAPER_NAMES
        PAPER_NAMES = True
        METHOD_LABEL.update(PAPER_LABEL)
        METHOD_SHORT.update(PAPER_SHORT)
    res = analyze(args.results, args.out, args.n_boot, args.seed, not args.no_figures)
    print(f"wrote {args.out}: tables.md, tables.tex, stats.json, stats.csv, verdict.md"
          + (f", {len(res['figures'])} figure files" if res["figures"] else ""))
    print(f"framing: {res['framing'] or 'none (results missing)'}")
    for w in res["warnings"]:
        print("warning:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
