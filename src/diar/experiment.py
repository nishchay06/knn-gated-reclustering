"""The experiment: which configurations run on which files, in which order.

Protocol (paper plan, sections 3.4 and 3.5):

1. Dev sweep. Run the threshold sweeps of B1 (AHC) and B3 (naive online)
   on the dev split of each dataset. Pick the threshold with the lowest dev
   DER (collar 0.25 s). Thresholds are never tuned on test.
2. Main runs. With the dev-selected AHC threshold ``t``:
   * B1 and B3 with their selected thresholds;
   * B2 spectral: the offline form of the B4 main clusterer (Turn-to-Diarize
     refinement, auto-tune), fallback AHC threshold ``t``, with the
     dev-selected eigen-gap type of B4 (see ``diar.cluster.make_spectral_clusterer``);
   * B4 multi-stage, fallback AHC threshold ``t``;
   * P1 kNN-gated multi-stage, ``min_similarity = 1 - t`` (the AHC
     threshold is an average-linkage cosine distance, so ``1 - t`` is the
     matching mean similarity), one run per vote threshold in ``p1_taus``.
   B1, B2, B3 run on test. B4 and P1 run on a dev subset (to choose the
   P1 vote threshold, by causal DER) and on test. On test, P1 runs only
   with the dev-selected vote threshold (``Settings.p1_test_all_taus``
   = True runs every threshold, as the full run full-v1 did).
3. Scoring of every configuration with dscore: final labels, and causal
   labels for streaming methods; collar 0.25 s, plus collar 0 for AMI.

Optional methods for a second run (off by default, so the main run does
not change; see docs/framing.md, "Second run"):

* P2 (``Settings.enable_p2``): the P1 gate with the nearest-centroid update
  of B3 as the cheap path (``diar.knn_gated.CentroidGatedClusterer``).
* P3 (``Settings.enable_p3``): an ablation of P1 with a plain
  nearest-centroid similarity gate instead of the kNN vote
  (``diar.knn_gated.CentroidThresholdGatedClusterer``).

``run_extra`` runs one of them on the dev subset for every value of its
grid, selects the value with the lowest causal dev DER, and runs only that
value on test. ``Settings.extras_only`` skips the main methods in
``run_main``, so a second run on a cached run computes only P2 and P3.

Failures: a cluster job or a scoring set that fails is logged and recorded
in a ``Failures`` object, and the run continues. ``Failures.check`` at the
end of the run raises if more than ``Settings.max_failure_share`` of the jobs
failed.

Selections never fall back silently (full-v2, version 8: dscore failed on
every call, and P1, P2 and P3 silently used the first B4 configuration).

* A selection that other methods use (B1 and B3 in the dev sweep, B4 on the
  dev subset) must have a complete score for every value of its grid. If
  not, a ``SelectionError`` stops the run and names the failed jobs.
* A selection that only feeds its own test run (P1, P2, P3) with a failed
  grid value logs a WARNING and records a "select" failure; with no complete
  value, its test run does not start. ``Failures.check`` then fails the run at
  the end, after the results are written.
* P1, P2 and P3 tags carry ``up<hash>``, a hash of the dev-selected
  configurations they depend on (``upstream_stamp``). Outputs of a run with
  other upstream selections, or of a version before this rule (version 8),
  have other tags and are never reused.

``preflight`` checks dscore end to end and the embedding cache in the first
minutes of a run, before the long jobs.

v3 experiments (docs/framing.md, section 8; ``Settings.run_v3``): ``run_main``
runs ``run_v3``. The embedding sets are the hop-1 sets (resemblyzer, ecapa)
and the derived sets with a larger hop (for example ``ecapa_h4``, built by
``pipeline.derive_split``). Each derived set has its own dev sweep and
selections. New methods: P4 (the P1 gate in front of window AHC), B5 (window
AHC at every step, hop factors 4 and 8 only) and P5 (one B4 step on every
n-th embedding, n from the dev re-cluster rate of the dev-selected P1). Each
stage logs a CPU-hour estimate when it starts (``log_estimate``).
"""

import glob
import hashlib
import json
import math
import os
import shutil
import tempfile
import time
from dataclasses import asdict, dataclass, field

import numpy as np

from . import data
from .pipeline import (Failures, derived_name, emb_path, file_steps, parse_embedding, run_jobs,
                       score_job_id, split_key, sys_dir, try_score_config)
from .score import dscore_problems, read_rttm, repair_rttm, run_dscore, uem_lines_for

__all__ = ["Failures", "PreflightError", "SelectionError", "Settings", "check_derived",
           "preflight", "run_dev_sweep", "run_main", "run_v3", "score_all"]


class SelectionError(RuntimeError):
    """A dev selection that other methods depend on is not complete. The run stops."""


class PreflightError(RuntimeError):
    """A check before the long jobs failed. The message says what to do."""

DATASETS = ("voxconverse", "ami")
STREAMING_METHODS = ("B3", "B4", "P1", "P2", "P3", "P4", "B5", "P5", "P6")
SPLITS = ("dev", "test")
COLLARS = {"voxconverse": (0.25,), "ami": (0.25, 0.0)}

# Threshold grids for the dev sweep. AHC: cosine distance; naive: cosine similarity.
# Resemblyzer d-vectors are non-negative, so their similarities are high.
# The QUICK run quick-v5 selected values on the grid edge (resemblyzer AHC 0.40 on
# AMI, ecapa naive 0.15 on AMI), so these grids reach one or two steps further.
DEFAULT_SWEEPS = {
    "resemblyzer": {"ahc": [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50],
                    "naive": [0.60, 0.65, 0.70, 0.75, 0.80, 0.85]},
    "ecapa": {"ahc": [0.50, 0.60, 0.70, 0.80, 0.90],
              "naive": [0.05, 0.15, 0.25, 0.35, 0.45, 0.55]},
    # E6 (docs/framing.md, 8.6): WeSpeaker ResNet34 has no earlier run, so its grid
    # is the wider grid of the derived ECAPA sets (cosine similarities of the same kind).
    "wespeaker": {"ahc": [0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90],
                  "naive": [0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75]},
}

# Grids of the derived embedding sets (v3 experiments, docs/framing.md section 8): the
# mean of 4 or 8 embeddings is less noisy, so the similarities of one speaker are higher.
# Thus the AHC distance grid reaches lower values and the naive similarity grid higher
# values than the grid of the base set. The thresholds are selected again on dev for
# each hop factor.
DERIVED_SWEEPS = {
    "resemblyzer": {"ahc": [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50],
                    "naive": [0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]},
    "ecapa": {"ahc": [0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90],
              "naive": [0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75]},
    "wespeaker": {"ahc": [0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90],
                  "naive": [0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75]},
}

# Hop of the base embedding sets (all three models), in seconds.
BASE_HOP_S = 0.4

# P6 (docs/framing.md, 8.6): fixed timers in seconds. Not tuned.
DEFAULT_P6_TIMERS = (60, 120, 300)

# v3 experiments: hop factors of the derived embedding sets (hop 0.4 s x factor).
DEFAULT_HOP_FACTORS = (4, 8)

# P1 vote thresholds. The QUICK run quick-v5 selected 0.6, the lowest value of
# the old grid (0.6, 0.8, 0.9), in 3 of 4 tables, so the grid went down to 0.3.
# The full run full-v1 selected 0.3 (the new lowest value) for AMI with
# Resemblyzer, with a large step to 0.4 (dev causal DER 32.95 against 39.19).
# So the grid now reaches 0.0: with k = 10 the winning share is at least
# 1 / (number of labels among the neighbours), so 0.15 and 0.0 leave only the
# min_similarity test, and 0.0 is the end of the scale.
DEFAULT_P1_TAUS = (0.0, 0.15, 0.3, 0.4, 0.5, 0.6, 0.8, 0.9)

# P3 gate margins above the dev-selected B3 threshold (cosine similarity).
DEFAULT_P3_MARGINS = (0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6)

# B2: fixed row-wise threshold percentile of Wang et al. 2018 (no auto-tune),
# used only with Settings.b2_style = "icassp2018" (the full run full-v1).
B2_P_PERCENTILE = 0.95

# B4 (and the backend of P1, P2, P3). The full run full-v1 used
# {"L": 50, "U1": 100, "U2": 600} with the library deflicker. The "deflicker"
# key changes the tag, so the cache entries of full-v1 are not reused.
DEFAULT_MULTISTAGE = {"L": 50, "U1": 100, "U2": 600, "deflicker": "emitted"}


def grid_edge(value, grid):
    """'low' or 'high' if ``value`` is the smallest or largest grid value, else None.

    A value on the edge of the grid can mean that the best value is outside
    the grid. Then extend the grid and run the sweep again.
    """
    grid = sorted(float(g) for g in grid)
    if len(grid) < 2:
        return None
    if abs(float(value) - grid[0]) < 1e-9:
        return "low"
    if abs(float(value) - grid[-1]) < 1e-9:
        return "high"
    return None


def edge_warning(what, value, grid):
    """A warning text if ``value`` is on the edge of ``grid``, else None."""
    edge = grid_edge(value, grid)
    if edge is None:
        return None
    word = "lowest" if edge == "low" else "highest"
    return (f"WARNING {what}: the selected value {value:g} is the {word} grid value "
            f"(grid {', '.join(f'{g:g}' for g in sorted(grid))}). The best value can be "
            f"outside the grid: extend the grid {'down' if edge == 'low' else 'up'}.")


@dataclass
class Settings:
    root: str                     # cache root (quick and full runs use different roots)
    refs_root: str                # unpacked reference repositories
    dscore_dir: str
    embeddings: tuple = ("resemblyzer", "ecapa")
    datasets: tuple = DATASETS
    max_seconds: float = None     # QUICK: use only the first part of each file
    stream_dev_files: dict = field(default_factory=lambda: {"voxconverse": 40, "ami": 6})
    n_workers: int = 4
    deadline: float = None        # time.time() value; no new jobs after it
    sweeps: dict = field(default_factory=lambda: DEFAULT_SWEEPS)
    p1_taus: tuple = DEFAULT_P1_TAUS
    p1_k: int = 10
    p1_window: int = 600
    p1_max_skip: int = None
    multistage: dict = field(default_factory=lambda: dict(DEFAULT_MULTISTAGE))
    # B2 spectral style (diar.cluster.run_spectral): "turntodiarize" (default) or
    # "icassp2018" (the full run full-v1; it gives about one speaker per file).
    b2_style: str = "turntodiarize"
    # Eigen-gap types of the B4 main clusterer (diar.cluster.make_spectral_clusterer).
    # B4 runs each on the dev subset; the one with the lowest causal DER is used for
    # B4 and P1 on test, for the backend of P1, P2 and P3, and for B2.
    b4_eigengaps: tuple = ("ratio", "ndiff")
    # False: P1 runs on test only with the vote threshold that the dev subset
    # selected (as P2 and P3). True: every vote threshold on test (full-v1).
    p1_test_all_taus: bool = False
    # RTTM writer: merge turns of one speaker when the gap between them is at
    # most this many seconds. 0.0 merges only turns that touch or overlap, so
    # DER does not change. The value is not part of the cache key: use a new
    # cache root if you change it.
    rttm_merge_gap: float = 0.0
    # The run fails at the end (Failures.check) if more than this share of
    # the cluster jobs and scoring sets failed.
    max_failure_share: float = 0.05
    # Optional P2 and P3 (see the module docstring). Off in the main run.
    enable_p2: bool = False
    enable_p3: bool = False
    extras_only: bool = False      # run_main runs only the enabled P2/P3
    p2_taus: tuple = None          # P2 vote thresholds; None: the same grid as P1
    # P3 gate: minimum similarity to the nearest centroid = the dev-selected
    # B3 threshold + margin (below the B3 threshold B3 opens a new speaker).
    p3_margins: tuple = DEFAULT_P3_MARGINS
    # Extra margins below the B3 threshold (negative values), for a P3 selection on the
    # low edge of its grid (framing 8.8). Empty by default, so earlier grids do not change.
    p3_low_margins: tuple = ()
    # v3 experiments (docs/framing.md, section 8). run_main then runs run_v3: for the
    # hop-1 sets (resemblyzer, ecapa) only P4 and P5; for the derived sets (for
    # example ecapa_h4) B1, B3, B4, P1, P3, P4, P5 and, for b5_hop_factors, B5.
    run_v3: bool = False
    p4_history: int = 600          # AHC window of P4 and B5 (the P1 memory W and U2)
    b5_hop_factors: tuple = (4, 8)  # B5 at hop factor 1 needs about 13 CPU hours
    # Hop-1 sets that get the full flow of the derived sets in run_v3 (E6: wespeaker).
    # The other hop-1 sets get only P4 and P5 (their other results come from full-v2).
    v3_full_sets: tuple = ()
    # P6 (docs/framing.md, 8.6): one full step every T seconds, for both back ends,
    # on test for every embedding set. Off by default (the S2 run has no P6).
    enable_p6: bool = False
    p6_timers: tuple = DEFAULT_P6_TIMERS

    def to_dict(self):
        return asdict(self)


TAG_KEYS = {"threshold": "thr", "fallback_threshold": "fb", "p_percentile": "p",
            "min_similarity": "sim", "max_skip": "R", "window": "W", "k": "k", "L": "L",
            "U1": "U1", "U2": "U2", "centroid_threshold": "c", "deflicker": "df",
            "style": "", "eigengap": "eg",
            # v3 (P4, B5, P5). New keys come before "upstream", so that a tag ends with
            # its "_up<hash>". The older tags do not have these keys, so they do not change.
            "ahc_threshold": "ahc", "history": "H", "period": "n", "timer_s": "T",
            "upstream": "up"}
EXTRA_METHODS = ("P2", "P3")


def make_tag(method_id, params):
    """Short directory name for one configuration, for example 'B1_thr0.25'."""
    parts = [method_id]
    for key in sorted(params, key=lambda k: list(TAG_KEYS).index(k) if k in TAG_KEYS else 99):
        if key == "backend":
            continue
        value = params[key]
        if isinstance(value, float):
            value = f"{value:g}"
        parts.append(f"{TAG_KEYS.get(key, key)}{value}")
    return "_".join(parts)


# The dev selections that the configurations of each gated method depend on: B1 (AHC
# threshold: fallback and min_similarity), B3 (centroid threshold of P2, gate grid of
# P3) and B4 (the backend).
# P4 gates AHC with the B1 threshold (no B4). P5 gates B4; its period is in its own tag.
UPSTREAM = {"P1": ("B1", "B4"), "P2": ("B1", "B3", "B4"), "P3": ("B1", "B3", "B4"),
            "P4": ("B1",), "P5": ("B1", "B4"),
            # P6 has both back ends; both carry the hash of B1 and B4.
            "P6": ("B1", "B4")}


def upstream_stamp(chosen, method):
    """Short hash of the dev-selected configurations that ``method`` depends on.

    It goes into the tag of P1, P2 and P3 (key "upstream", tag "up<hash>"). So
    their cache entries belong to one upstream selection: outputs of a run that
    selected another B4 (or B1, B3), or of a version before this key (version 8
    of full-v2, where the B4 selection failed), are never reused.
    """
    missing = [m for m in UPSTREAM[method] if m not in chosen]
    if missing:
        raise SelectionError(f"{method} needs the dev selection of {', '.join(missing)}")
    parts = {m: make_tag(m, chosen[m]["params"]) for m in UPSTREAM[method]}
    return hashlib.sha1(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:8]


def hop_factor(embedding):
    """Hop factor of an embedding set: 1 for resemblyzer and ecapa, 4 for ecapa_h4."""
    return parse_embedding(embedding)[1]


def sweep_grid(s, embedding):
    """The B1 and B3 threshold grids of an embedding set.

    ``s.sweeps[embedding]`` if it exists, else (a derived set) the grid of
    ``DERIVED_SWEEPS`` for its base embedding.
    """
    if embedding in s.sweeps:
        return s.sweeps[embedding]
    base, factor = parse_embedding(embedding)
    if factor > 1 and base in DERIVED_SWEEPS:
        return DERIVED_SWEEPS[base]
    raise KeyError(f"no threshold grid for the embedding set {embedding}")


def cached_files(s, embedding, dataset, split):
    """Official IDs that have cached embeddings and a reference RTTM."""
    rttms, _ = data.reference_files(s.refs_root, dataset, split)
    return sorted(f for f in rttms if os.path.exists(emb_path(s.root, embedding, dataset, split, f)))


def stream_subset(s, dataset, files):
    """Fixed random subset of dev files for the streaming methods (seed 0)."""
    n = s.stream_dev_files.get(dataset)
    if n is None or n >= len(files):
        return list(files)
    rng = np.random.default_rng(0)
    return sorted(rng.choice(sorted(files), size=n, replace=False).tolist())


def make_jobs(s, embedding, dataset, split, configs, files):
    rttms, _ = data.reference_files(s.refs_root, dataset, split)
    for method_id, kind, params in configs:
        tag = make_tag(method_id, params)
        for f in files:
            yield {"root": s.root, "embedding": embedding, "dataset": dataset, "split": split,
                   "file_id": f, "tag": tag, "method": method_id, "kind": kind,
                   "params": params, "ref_rttm": rttms[f], "max_seconds": s.max_seconds,
                   "merge_gap": s.rttm_merge_gap}


# ---------------------------------------------------------------------------
# Phase 1: dev sweep and selection
# ---------------------------------------------------------------------------


def sweep_configs(s, embedding):
    grid = sweep_grid(s, embedding)
    return ([("B1", "ahc", {"threshold": t}) for t in grid["ahc"]] +
            [("B3", "naive", {"threshold": t}) for t in grid["naive"]])


def run_dev_sweep(s, log=print, failures=None):
    """Run the sweeps, score them, and return the selection (also saved as JSON).

    ``failures``: a ``Failures`` object that collects failed jobs (a new one
    if None). A configuration with a failed cluster job or a failed dscore
    call is left out of the selection; the sweep continues.
    """
    failures = failures if failures is not None else Failures()
    jobs = []
    for emb in s.embeddings:
        for ds in s.datasets:
            files = cached_files(s, emb, ds, "dev")
            jobs += list(make_jobs(s, emb, ds, "dev", sweep_configs(s, emb), files))
    log(f"dev sweep: {len(jobs)} jobs")
    log_estimate("dev sweep", jobs, s, log)
    run_jobs(jobs, s.n_workers, s.deadline, log, failures)
    selection, problems = {}, []
    for emb in s.embeddings:
        for ds in s.datasets:
            files = cached_files(s, emb, ds, "dev")
            if not files:
                problems.append(f"{emb}/{ds}_dev: no cached embeddings")
                selection.setdefault(emb, {})[ds] = {}
                continue
            best = {}
            for method_id, kind, params in sweep_configs(s, emb):
                tag = make_tag(method_id, params)
                sc = try_score_config(failures, log, s.root, s.dscore_dir, s.refs_root, emb, ds,
                                      "dev", tag, "final", 0.25, files, s.max_seconds,
                                      s.rttm_merge_gap)
                problem = incomplete(sc, failures, emb, ds, "dev", tag, "final")
                if problem:
                    problems.append(problem)  # B1 and B3 feed other methods: stop below
                    continue
                der = sc["overall"]["DER"]
                if method_id not in best or der < best[method_id]["dev_der"]:
                    best[method_id] = {"tag": tag, "kind": kind, "params": params, "dev_der": der}
            grid = sweep_grid(s, emb)
            for method_id, v in best.items():
                g = grid["ahc" if v["kind"] == "ahc" else "naive"]
                v["grid"] = list(g)
                v["grid_edge"] = grid_edge(v["params"]["threshold"], g)
            selection.setdefault(emb, {})[ds] = best
            log(f"selected on {ds} dev ({emb}): " +
                (", ".join(f"{m} {v['tag']} DER {v['dev_der']:.2f}" for m, v in best.items())
                 or "nothing (no complete configuration)"))
            for method_id, v in best.items():
                w = edge_warning(f"{method_id} threshold on {ds} dev ({emb})",
                                 v["params"]["threshold"], v["grid"])
                if w:
                    log(w)
    data.save_json(os.path.join(s.root, "selection.json"), selection)
    if problems:
        raise selection_error("B1 and B3 dev sweep", "B2, B4, P1, P2 and P3 use them",
                              problems, log)
    if failures.failed:
        log(f"dev sweep: {len(failures.failed)} failed jobs so far (see the summary at the end)")
    return selection


def incomplete(sc, failures, emb, ds, split, tag, output, collar=0.25):
    """None if the score ``sc`` covers every file, else a text that says what is wrong."""
    where = f"{emb}/{split_key(ds, split)}/{tag} ({output}, collar {collar:g})"
    if sc is None:
        row = failures.failed.get(score_job_id(emb, ds, split, tag, output, collar))
        if row:
            return f"{where}: scoring failed: {row['error']}"
        return f"{where}: no system RTTM (the cluster jobs did not run or all failed)"
    if sc["missing"]:
        return (f"{where}: {len(sc['missing'])} of {len(sc['missing']) + len(sc['files'])} "
                f"files have no system RTTM (failed cluster jobs or the time budget), "
                f"for example {sc['missing'][0]}")
    return None


def selection_error(what, why, problems, log=print):
    """Log the problems of a selection prominently and return a ``SelectionError``."""
    banner = "=" * 78
    hint = ("If the error is a dscore error (for example PermissionError), the scorer is "
            "broken: run the preflight (cell 5) and see README.md, \"dscore and the "
            "preflight\". If files have no system RTTM, see the FAILED cluster lines above, "
            "or raise TIME_BUDGET_HOURS.")
    lines = [banner, f"SELECTION FAILED: {what} is not complete ({why}), so the run stops "
             "instead of selecting from an incomplete grid.", *[f"  - {p}" for p in problems],
             hint, banner]
    for line in lines:
        log(line)
    return SelectionError(f"{what} is not complete ({len(problems)} problems; first: "
                          f"{problems[0]}). {hint}")


# ---------------------------------------------------------------------------
# Phase 2: main runs
# ---------------------------------------------------------------------------


def b2_config(s, t, eigengap="ratio"):
    """B2 with fallback threshold ``t``. The icassp2018 style keeps the full-v1 tag."""
    if s.b2_style == "icassp2018":
        return ("B2", "spectral", {"fallback_threshold": t, "p_percentile": B2_P_PERCENTILE})
    return ("B2", "spectral", {"fallback_threshold": t, "style": s.b2_style,
                               "eigengap": eigengap})


def b4_configs(s, chosen):
    """One B4 configuration for each eigen-gap type in ``s.b4_eigengaps``."""
    if "B1" not in chosen:
        return []
    t = chosen["B1"]["params"]["threshold"]
    return [("B4", "multistage", {**s.multistage, "fallback_threshold": t, "eigengap": eg})
            for eg in s.b4_eigengaps]


def backend_params(s, chosen):
    """Parameters of the B4 that P1, P2 and P3 gate (and of the B2 eigen-gap).

    The dev-selected B4 (``chosen["B4"]``, set by ``select_b4``). There is no
    fallback: without a B4 selection this raises ``SelectionError``. (Version 8
    of full-v2 fell back to the first B4 configuration when dscore failed.)
    """
    if "B4" not in chosen:
        raise SelectionError("no dev-selected B4 configuration: run select_b4 first "
                             "(P1, P2 and P3 never fall back to the first B4 configuration)")
    return dict(chosen["B4"]["params"])


def p1_configs(s, chosen):
    """P1 for every vote threshold, on the dev-selected B4 (``backend_params``)."""
    t = chosen["B1"]["params"]["threshold"]
    b4_params = backend_params(s, chosen)
    up = upstream_stamp(chosen, "P1")
    return [("P1", "knn_gated", {
        "backend": "multistage", **b4_params,
        "k": s.p1_k, "threshold": tau, "min_similarity": round(1.0 - t, 4),
        "window": s.p1_window, "max_skip": s.p1_max_skip, "upstream": up})
        for tau in s.p1_taus]


def main_configs(s, chosen, all_b4=False):
    """Configurations that depend on the dev selection for one embedding and dataset.

    Streaming: the dev-selected B4 (``backend_params``) and P1 on it. With
    ``all_b4``: every B4 configuration and B2 for each eigen-gap type, and P1
    on the dev-selected B4 if there is one (the set of all tags that the
    settings can produce, see ``expected_tags``). P1 never runs on a B4 that
    was not dev-selected.
    """
    if "B1" not in chosen or "B3" not in chosen:
        return [], []
    t = chosen["B1"]["params"]["threshold"]
    offline = [
        ("B1", "ahc", dict(chosen["B1"]["params"])),
        ("B3", "naive", dict(chosen["B3"]["params"])),
    ]
    b4s = [c[2] for c in b4_configs(s, chosen)] if all_b4 else [backend_params(s, chosen)]
    streaming = []
    for b4 in b4s:
        if b2_config(s, t, b4["eigengap"]) not in offline:
            offline.append(b2_config(s, t, b4["eigengap"]))
        streaming.append(("B4", "multistage", dict(b4)))
    if "B4" in chosen:
        streaming += p1_configs(s, chosen)
    return offline, streaming


def select_b4(s, selection, log=print, failures=None, embeddings=None):
    """Select the B4 eigen-gap type on the dev subset (lowest causal DER, collar 0.25 s).

    Writes ``selection[emb][ds]["B4"] = {tag, params, dev_causal_der}`` for
    every embedding and dataset, and saves the selection. The scores of B4
    dev runs in the cache are reused.

    B4 is the backend of P1, P2 and P3, so every eigen-gap type must have a
    complete causal score on the dev subset. If one does not (a dscore error,
    a failed cluster job, the time budget), this raises ``SelectionError`` and
    the run stops. There is no fallback to the first B4 configuration.
    """
    failures = failures if failures is not None else Failures()
    require_selection(s, selection, ("B1", "B3"))
    problems = []
    for emb in (s.embeddings if embeddings is None else embeddings):
        for ds in s.datasets:
            chosen = selection[emb][ds]
            dev_files = stream_subset(s, ds, cached_files(s, emb, ds, "dev"))
            best, cell_ok = None, True
            for method_id, _, params in b4_configs(s, chosen):
                tag = make_tag(method_id, params)
                sc = try_score_config(failures, log, s.root, s.dscore_dir, s.refs_root, emb, ds,
                                      "dev", tag, "causal", 0.25, dev_files, s.max_seconds,
                                      s.rttm_merge_gap)
                problem = incomplete(sc, failures, emb, ds, "dev", tag, "causal")
                if problem:
                    problems.append(problem)
                    cell_ok = False
                    continue
                if best is None or sc["overall"]["DER"] < best["dev_causal_der"]:
                    best = {"tag": tag, "params": dict(params),
                            "dev_causal_der": sc["overall"]["DER"],
                            "eigengap_grid": list(s.b4_eigengaps)}
            if not cell_ok or best is None:
                chosen.pop("B4", None)
                continue
            chosen["B4"] = best
            log(f"B4 selected on {ds} dev ({emb}): {best['tag']} "
                f"causal DER {best['dev_causal_der']:.2f}")
    data.save_json(os.path.join(s.root, "selection.json"), selection)
    if problems:
        raise selection_error("the B4 eigen-gap selection on the dev subset",
                              "P1, P2 and P3 use the selected B4 as their backend",
                              problems, log)
    return selection


def require_selection(s, selection, methods):
    """Raise ``SelectionError`` if an (embedding, dataset) has no selection for ``methods``."""
    missing = [f"{emb}/{ds}: no {m} selection" for emb in s.embeddings for ds in s.datasets
               for m in methods if m not in selection.get(emb, {}).get(ds, {})]
    if missing:
        raise SelectionError("the dev selection is not complete (" + "; ".join(missing) +
                             "). Run run_dev_sweep first; it stops if a sweep fails.")


def run_main(s, selection, log=print, failures=None):
    """Test runs of all methods, and dev-subset runs of the streaming methods.

    Then ``run_extra`` for P2 and P3 if they are enabled. With
    ``s.extras_only``, only the enabled P2 and P3 run. Returns
    {method: selection} of the extra methods that ran.

    With ``s.run_v3``, this runs ``run_v3`` instead (the v3 experiments).
    """
    if s.run_v3:
        return run_v3(s, selection, log, failures)
    extras = [m for m, on in (("P2", s.enable_p2), ("P3", s.enable_p3)) if on]
    require_selection(s, selection, ("B1", "B3"))
    if not (extras and s.extras_only):
        _run_main_methods(s, selection, log, failures)
    elif extras:
        # The B4 dev runs come from the cache. If the cache has none (for
        # example the cache of full-v1), they run here. P2 and P3 need them.
        run_b4_dev(s, selection, log, failures)
        select_b4(s, selection, log, failures)
    return {m: run_extra(s, selection, m, log, failures) for m in extras}


def _run_main_methods(s, selection, log=print, failures=None):
    """Stages: B4 dev subset, B4 selection, P1 dev subset, P1 selection, offline test, streaming test."""
    failures = failures if failures is not None else Failures()
    cells = []
    for emb in s.embeddings:
        for ds in s.datasets:
            chosen = selection.get(emb, {}).get(ds, {})
            dev_files = stream_subset(s, ds, cached_files(s, emb, ds, "dev"))
            cells.append((emb, ds, chosen, dev_files, cached_files(s, emb, ds, "test")))
    run_b4_dev(s, selection, log, failures)
    select_b4(s, selection, log, failures)
    p1_dev = []
    for emb, ds, chosen, dev, _ in cells:
        p1_dev += list(make_jobs(s, emb, ds, "dev", p1_configs(s, chosen), dev))
    _run_stage("P1 dev subset", p1_dev, s, log, failures)
    offline_jobs, test_jobs = [], []
    for emb, ds, chosen, dev, test in cells:
        offline, streaming = main_configs(s, chosen)
        offline_jobs += list(make_jobs(s, emb, ds, "test", offline, test))
        configs = streaming
        if not s.p1_test_all_taus:
            configs = [c for c in streaming if c[0] != "P1"]
            best = select_p1_on_dev(s, emb, ds, streaming, dev, log, failures)
            if best is not None:
                configs.append(best)
        test_jobs += list(make_jobs(s, emb, ds, "test", configs, test))
    _run_stage("offline test", offline_jobs, s, log, failures)
    _run_stage("streaming test", test_jobs, s, log, failures)


def run_b4_dev(s, selection, log=print, failures=None, embeddings=None, name="B4 dev subset"):
    """Run the B4 configurations (eigen-gap types) on the dev subset of each cell.

    Cluster jobs with cached statistics do not run again. ``embeddings``:
    the embedding sets (None: all of ``s.embeddings``).
    """
    failures = failures if failures is not None else Failures()
    jobs = []
    for emb in (s.embeddings if embeddings is None else embeddings):
        for ds in s.datasets:
            chosen = selection.get(emb, {}).get(ds, {})
            dev_files = stream_subset(s, ds, cached_files(s, emb, ds, "dev"))
            jobs += list(make_jobs(s, emb, ds, "dev", b4_configs(s, chosen), dev_files))
    _run_stage(name, jobs, s, log, failures)


def _run_stage(name, jobs, s, log, failures):
    log(f"{name}: {len(jobs)} jobs")
    log_estimate(name, jobs, s, log)
    t0 = time.time()
    _, not_started = run_jobs(jobs, s.n_workers, s.deadline, log, failures)
    log(f"{name}: finished in {(time.time() - t0) / 60:.1f} min, {not_started} not started")


def select_p1_on_dev(s, emb, ds, streaming, dev_files, log=print, failures=None,
                     record_as="P1"):
    """The P1 configuration with the lowest causal DER on the dev subset (collar 0.25 s).

    The same rule as ``report.select_p1``. Returns the configuration tuple,
    or None if no P1 configuration is complete on the dev subset.
    ``record_as``: the method name of a failed selection in ``failures``
    (v3: "P5", when the P1 selection only gives the period of P5).
    """
    return select_on_dev(s, "P1", emb, ds, streaming, dev_files, log, failures,
                         "P1 vote threshold", record_as)


def select_on_dev(s, method, emb, ds, configs, dev_files, log=print, failures=None,
                  what=None, record_as=None):
    """The ``method`` configuration with the lowest causal dev-subset DER (collar 0.25 s).

    ``configs``: configuration tuples; only those of ``method`` count. The
    selection rule of P1, used for P1 and P4. A failed grid value is logged
    and recorded (``record_selection_problems``) as ``record_as`` (default
    ``method``). Returns the configuration tuple or None.
    """
    failures = failures if failures is not None else Failures()
    best, best_der, problems = None, None, []
    configs = [c for c in configs if c[0] == method]
    grid = [c[2]["threshold"] for c in configs]
    for config in configs:
        tag = make_tag(config[0], config[2])
        sc = try_score_config(failures, log, s.root, s.dscore_dir, s.refs_root, emb, ds, "dev",
                              tag, "causal", 0.25, dev_files, s.max_seconds, s.rttm_merge_gap)
        problem = incomplete(sc, failures, emb, ds, "dev", tag, "causal")
        if problem:
            problems.append(problem)
            continue
        if best is None or sc["overall"]["DER"] < best_der:
            best, best_der = config, sc["overall"]["DER"]
    record_selection_problems(failures, record_as or method, emb, ds, problems, best is None,
                              log)
    if best is None:
        return None
    log(f"{method} selected on {ds} dev ({emb}): {make_tag(best[0], best[2])} "
        f"causal DER {best_der:.2f}")
    w = edge_warning(f"{what or method + ' threshold'} on {ds} dev ({emb})",
                     best[2]["threshold"], grid)
    if w:
        log(w)
    return best


def record_selection_problems(failures, method, emb, ds, problems, nothing_selected, log=print):
    """Log a selection of P1, P2 or P3 with failed grid values, and record it in ``failures``.

    Their selection feeds only their own test run, so the run continues, but
    ``Failures.check`` fails the run at the end (stage "select").
    """
    if not problems:
        return
    what = (f"no complete value, so {method} does NOT run on test" if nothing_selected else
            f"selected from an incomplete grid ({len(problems)} values failed)")
    log("=" * 78)
    log(f"WARNING SELECTION FAILED: {method} on {ds} dev ({emb}): {what}.")
    for p in problems:
        log(f"  - {p}")
    log("=" * 78)
    failures.add("select", f"{emb}/{split_key(ds, 'dev')}/{method}-selection", None,
                 f"{what}: {problems[0]}", log=lambda *a: None)


def p2_configs(s, chosen, taus=None):
    """P2 configurations for one embedding and dataset (needs the B1 and B3 selection).

    The same parameters as P1, plus ``centroid_threshold`` = the dev-selected
    B3 threshold.
    """
    if "B1" not in chosen or "B3" not in chosen:
        return []
    t = chosen["B1"]["params"]["threshold"]
    c = chosen["B3"]["params"]["threshold"]
    taus = taus if taus is not None else (s.p2_taus or s.p1_taus)
    b4 = backend_params(s, chosen)
    up = upstream_stamp(chosen, "P2")
    return [("P2", "centroid_gated", {
        "backend": "multistage", **b4,
        "k": s.p1_k, "threshold": tau, "min_similarity": round(1.0 - t, 4),
        "window": s.p1_window, "max_skip": s.p1_max_skip, "centroid_threshold": c,
        "upstream": up})
        for tau in taus]


def p3_grid(s, chosen):
    """P3 gate values: the dev-selected B3 threshold plus each margin (in -0.99 to 0.99)."""
    c = chosen["B3"]["params"]["threshold"]
    margins = tuple(s.p3_margins) + tuple(s.p3_low_margins)
    return sorted({round(max(min(c + m, 0.99), -0.99), 4) for m in margins})


def p3_configs(s, chosen, gates=None):
    """P3 configurations for one embedding and dataset (needs the B1 and B3 selection).

    The backend is the B4 of the main run. ``threshold`` is the minimum
    similarity to the nearest centroid for a cheap step.
    """
    if "B1" not in chosen or "B3" not in chosen:
        return []
    gates = gates if gates is not None else p3_grid(s, chosen)
    b4 = backend_params(s, chosen)
    up = upstream_stamp(chosen, "P3")
    return [("P3", "centroid_threshold_gated", {
        "backend": "multistage", **b4,
        "threshold": g, "max_skip": s.p1_max_skip, "upstream": up}) for g in gates]


def extra_configs(s, method, chosen):
    """(configurations, grid) of P2 or P3 for one embedding and dataset."""
    if method == "P2":
        taus = tuple(s.p2_taus or s.p1_taus)
        return p2_configs(s, chosen, taus), list(taus)
    if method == "P3":
        if "B3" not in chosen:
            return [], []
        return p3_configs(s, chosen), p3_grid(s, chosen)
    raise ValueError(f"unknown extra method: {method}")


def run_extra(s, selection, method, log=print, failures=None, embeddings=None):
    """P2 or P3: dev subset for every grid value, then test for the dev-selected one.

    The selection uses the causal DER on the dev subset (collar 0.25 s), as
    for P1. Returns {embedding: {dataset: {tag, threshold, dev_causal_der,
    grid, grid_edge}}}, also saved as ``<method>_selection.json`` in the cache.
    """
    failures = failures if failures is not None else Failures()
    embs = s.embeddings if embeddings is None else embeddings
    name = {"P2": "P2 vote threshold", "P3": "P3 gate similarity"}[method]
    dev_jobs = []
    for emb in embs:
        for ds in s.datasets:
            configs, _ = extra_configs(s, method, selection.get(emb, {}).get(ds, {}))
            dev_files = stream_subset(s, ds, cached_files(s, emb, ds, "dev"))
            dev_jobs += list(make_jobs(s, emb, ds, "dev", configs, dev_files))
    log(f"{method} dev subset: {len(dev_jobs)} jobs")
    log_estimate(f"{method} dev subset", dev_jobs, s, log)
    run_jobs(dev_jobs, s.n_workers, s.deadline, log, failures)
    chosen_all, test_jobs = {}, []
    for emb in embs:
        for ds in s.datasets:
            configs, grid = extra_configs(s, method, selection.get(emb, {}).get(ds, {}))
            dev_files = stream_subset(s, ds, cached_files(s, emb, ds, "dev"))
            best, problems = None, []
            for method_id, kind, params in configs:
                tag = make_tag(method_id, params)
                sc = try_score_config(failures, log, s.root, s.dscore_dir, s.refs_root, emb, ds,
                                      "dev", tag, "causal", 0.25, dev_files, s.max_seconds,
                                      s.rttm_merge_gap)
                problem = incomplete(sc, failures, emb, ds, "dev", tag, "causal")
                if problem:
                    problems.append(problem)
                    continue
                if best is None or sc["overall"]["DER"] < best["dev_causal_der"]:
                    best = {"tag": tag, "threshold": params["threshold"],
                            "dev_causal_der": sc["overall"]["DER"], "grid": list(grid),
                            "grid_edge": grid_edge(params["threshold"], grid),
                            "config": (method_id, kind, params)}
            record_selection_problems(failures, method, emb, ds, problems, best is None, log)
            if best is None:
                continue
            log(f"{method} selected on {ds} dev ({emb}): {best['tag']} "
                f"causal DER {best['dev_causal_der']:.2f}")
            w = edge_warning(f"{name} on {ds} dev ({emb})", best["threshold"], grid)
            if w:
                log(w)
            test_jobs += list(make_jobs(s, emb, ds, "test", [best.pop("config")],
                                        cached_files(s, emb, ds, "test")))
            chosen_all.setdefault(emb, {})[ds] = best
    data.save_json(os.path.join(s.root, f"{method.lower()}_selection.json"), chosen_all)
    log(f"{method} test: {len(test_jobs)} jobs")
    log_estimate(f"{method} test", test_jobs, s, log)
    t0 = time.time()
    _, not_started = run_jobs(test_jobs, s.n_workers, s.deadline, log, failures)
    log(f"{method} test: finished in {(time.time() - t0) / 60:.1f} min, {not_started} not started")
    return chosen_all


def run_p2(s, selection, log=print, failures=None):
    """``run_extra`` for P2."""
    return run_extra(s, selection, "P2", log, failures)


# ---------------------------------------------------------------------------
# v3 experiments (docs/framing.md, section 8): P4, B5, P5 and the derived sets
# ---------------------------------------------------------------------------


def p4_configs(s, chosen, taus=None):
    """P4: the P1 gate (same k, W, vote grid and min_similarity rule) in front of window AHC.

    The back end (``WindowBackend``) runs average-linkage AHC with the
    dev-selected B1 threshold on the most recent ``s.p4_history`` embeddings
    and matches the labels to the emitted labels. Needs the B1 selection.
    """
    if "B1" not in chosen:
        return []
    t = chosen["B1"]["params"]["threshold"]
    up = upstream_stamp(chosen, "P4")
    taus = s.p1_taus if taus is None else taus
    return [("P4", "knn_gated", {
        "backend": "ahc", "ahc_threshold": t, "history": s.p4_history,
        "k": s.p1_k, "threshold": tau, "min_similarity": round(1.0 - t, 4),
        "window": s.p1_window, "max_skip": s.p1_max_skip, "upstream": up})
        for tau in taus]


def b5_config(s, chosen):
    """B5: the back end of P4 at every step (no gate). Needs the B1 selection."""
    t = chosen["B1"]["params"]["threshold"]
    return ("B5", "window_ahc", {"ahc_threshold": t, "history": s.p4_history})


def p5_period(rate):
    """n = round(1 / r) (half up, at least 1) for the dev re-cluster rate r of P1."""
    if rate is None or not rate > 0:
        return None
    return max(1, int(math.floor(1.0 / rate + 0.5)))


def p5_config(s, chosen, period):
    """P5: one full B4 step on every ``period``-th embedding, the kNN vote label in between."""
    b4 = backend_params(s, chosen)
    up = upstream_stamp(chosen, "P5")
    return ("P5", "fixed_schedule", {"backend": "multistage", **b4, "k": s.p1_k,
                                     "window": s.p1_window, "period": int(period),
                                     "upstream": up})


def p6_period(timer_s, hop_s):
    """Steps of one timer period: round(T / hop) (half up, at least 1).

    The steps of a stream are the embeddings in speech (oracle VAD), so the
    timer counts seconds of speech: T = 60 s is 150 steps at the hop 0.4 s,
    38 steps at 1.6 s and 19 steps at 3.2 s.
    """
    return max(1, int(math.floor(float(timer_s) / float(hop_s) + 0.5)))


def p6_configs(s, emb, chosen):
    """P6: a fixed timer of T seconds for each T in ``s.p6_timers`` and each back end.

    The multi-stage back end is the dev-selected B4 (as P1 and P5); the AHC
    back end is that of P4 (B1 threshold, window ``s.p4_history``). The kNN
    vote label fills the steps in between. Not tuned: every timer runs on
    test.
    """
    if "B1" not in chosen or "B4" not in chosen:
        return []
    t = chosen["B1"]["params"]["threshold"]
    hop = BASE_HOP_S * hop_factor(emb)
    up = upstream_stamp(chosen, "P6")
    b4 = backend_params(s, chosen)
    out = []
    for timer in s.p6_timers:
        n = p6_period(timer, hop)
        common = {"k": s.p1_k, "window": s.p1_window, "period": n, "timer_s": int(timer),
                  "upstream": up}
        out.append(("P6", "fixed_schedule", {"backend": "multistage", **b4, **common}))
        out.append(("P6", "fixed_schedule", {"backend": "ahc", "ahc_threshold": t,
                                             "history": s.p4_history, **common}))
    return out


def dev_recluster_rate(s, emb, ds, tag, files):
    """Pooled re-cluster rate of one configuration on ``files``: sum of re-clusters / steps."""
    n_rec, n_steps = 0, 0
    for f in files:
        st = data.load_json(os.path.join(sys_dir(s.root, emb, ds, "dev", tag), "stats",
                                         f + ".json"))
        if st is None:
            return None
        n_rec += st["n_reclusters"]
        n_steps += st["n_embeddings"]
    return n_rec / n_steps if n_steps else None


def v3_sets(s):
    """(hop-1 sets with P4 and P5 only, sets with the full flow) of ``s.embeddings``.

    The full flow: the derived sets and the hop-1 sets in ``s.v3_full_sets``.
    """
    full = [e for e in s.embeddings if hop_factor(e) > 1 or e in s.v3_full_sets]
    return [e for e in s.embeddings if e not in full], full


def _cell_files(s, emb, ds):
    return (stream_subset(s, ds, cached_files(s, emb, ds, "dev")),
            cached_files(s, emb, ds, "test"))


def _select_p5(s, selection, emb, ds, dev_files, log, failures, record_as):
    """Select P1 on the dev subset, then fix the P5 period from its re-cluster rate.

    Writes ``selection[emb][ds]["P5"]`` = {tag, period, p1_tag, p1_dev_causal_der,
    dev_recluster_rate} and returns the P5 configuration, or None.
    """
    chosen = selection[emb][ds]
    best = select_p1_on_dev(s, emb, ds, p1_configs(s, chosen), dev_files, log, failures,
                            record_as=record_as)
    if best is None:
        chosen.pop("P5", None)
        return None
    p1_tag = make_tag(best[0], best[2])
    rate = dev_recluster_rate(s, emb, ds, p1_tag, dev_files)
    period = p5_period(rate)
    if period is None:
        record_selection_problems(failures, "P5", emb, ds,
                                  [f"{emb}/{ds}: no re-cluster rate for {p1_tag}"], True, log)
        chosen.pop("P5", None)
        return None
    config = p5_config(s, chosen, period)
    chosen["P5"] = {"tag": make_tag(config[0], config[2]), "period": period, "p1_tag": p1_tag,
                    "dev_recluster_rate": rate}
    log(f"P5 period on {ds} dev ({emb}): n = round(1 / {rate:.4f}) = {period} "
        f"(dev-selected {p1_tag})")
    return config


def run_v3(s, selection, log=print, failures=None):
    """The v3 experiments (docs/framing.md, section 8), the most important jobs first.

    Stages (a time-budget stop cuts the last ones):

    1. Derived sets: B4 on the dev subset (eigen-gap types) and its selection.
    2. Derived sets: P1 and P4 on the dev subset (every vote threshold) and
       their selections (lowest causal dev DER).
    3. Derived sets, test: B1 and B3, then B4, P1, P4 and (hop factors in
       ``s.b5_hop_factors``) B5.
    4. Derived sets, test: P5 with n = round(1 / r), r = the dev re-cluster
       rate of the dev-selected P1 of the same cell.
    5. With ``s.enable_p6``: P6 (every timer, both back ends) on test for
       every set. The hop-1 sets first get their B4 selection (from the cache).
    6. Derived sets: P3 on the dev subset, its selection, and test.
    7. Hop-1 sets: B4 dev selection (from the cache), P4 and P1 on the dev
       subset (P1 only gives the P5 period), their selections, then P4 and
       P5 on test.

    The hop-1 sets in ``s.v3_full_sets`` (E6: wespeaker) get the stages of
    the derived sets (without B5, which runs only at ``s.b5_hop_factors``).

    B2 and P2 do not run. The B1 and B3 selections come from
    ``run_dev_sweep``. A failed selection of B4 or of the P1 of a derived
    set stops or fails the run (as in ``run_main``). A failed selection of
    P3, P4 or P5 gives a WARNING and an "EXTRAS INCOMPLETE" block at the
    end (``Failures.check``), so that a later version can continue.
    Returns {"P3": ..., "P4": ..., "P5": ...} (the selections).
    """
    failures = failures if failures is not None else Failures()
    require_selection(s, selection, ("B1", "B3"))
    base, derived = v3_sets(s)
    grp = "derived" if all(hop_factor(e) > 1 for e in derived) else "full-flow"
    log(f"v3: hop-1 sets {', '.join(base) or 'none'} (P4, P5); {grp} sets "
        f"{', '.join(derived) or 'none'} (B1, B3, B4, P1, P3, P4, P5"
        f"{', B5' if any(hop_factor(e) in s.b5_hop_factors for e in derived) else ''})"
        + (f"; P6 timers {', '.join(f'{t:g} s' for t in s.p6_timers)} for every set"
           if s.enable_p6 else ""))
    out = {"P4": {}, "P5": {}}

    def save():
        data.save_json(os.path.join(s.root, "selection.json"), selection)

    def select_p4(emb, ds, dev_files):
        best = select_on_dev(s, "P4", emb, ds, p4_configs(s, selection[emb][ds]), dev_files,
                             log, failures, "P4 vote threshold")
        if best is not None:
            out["P4"].setdefault(emb, {})[ds] = make_tag(best[0], best[2])
        return best

    if derived:
        # 1. B4 dev subset and selection.
        run_b4_dev(s, selection, log, failures, embeddings=derived,
                   name=f"v3 {grp}: B4 dev subset")
        select_b4(s, selection, log, failures, embeddings=derived)
        # 2. P1 and P4 dev subset, selections.
        jobs = []
        for emb in derived:
            for ds in s.datasets:
                chosen = selection[emb][ds]
                dev, _ = _cell_files(s, emb, ds)
                jobs += list(make_jobs(s, emb, ds, "dev",
                                       p1_configs(s, chosen) + p4_configs(s, chosen), dev))
        _run_stage(f"v3 {grp}: P1 and P4 dev subset", jobs, s, log, failures)
        offline_jobs, test_jobs, p1_best = [], [], {}
        for emb in derived:
            for ds in s.datasets:
                chosen = selection[emb][ds]
                dev, test = _cell_files(s, emb, ds)
                offline = [("B1", "ahc", dict(chosen["B1"]["params"])),
                           ("B3", "naive", dict(chosen["B3"]["params"]))]
                offline_jobs += list(make_jobs(s, emb, ds, "test", offline, test))
                configs = [("B4", "multistage", backend_params(s, chosen))]
                best = select_p1_on_dev(s, emb, ds, p1_configs(s, chosen), dev, log, failures)
                if best is not None:
                    configs.append(best)
                    p1_best[(emb, ds)] = best
                best = select_p4(emb, ds, dev)
                if best is not None:
                    configs.append(best)
                if hop_factor(emb) in s.b5_hop_factors:
                    configs.append(b5_config(s, chosen))
                test_jobs += list(make_jobs(s, emb, ds, "test", configs, test))
        # 3. Test: B1, B3, then B4, P1, P4, B5.
        _run_stage(f"v3 {grp}: offline test (B1, B3)", offline_jobs, s, log, failures)
        _run_stage(f"v3 {grp}: streaming test (B4, P1, P4, B5)", test_jobs, s, log, failures)
        # 4. P5 test.
        jobs = []
        for emb in derived:
            for ds in s.datasets:
                if (emb, ds) not in p1_best:
                    continue
                dev, test = _cell_files(s, emb, ds)
                config = _select_p5(s, selection, emb, ds, dev, lambda *a: None, failures, "P1")
                if config is None:
                    continue
                v = selection[emb][ds]["P5"]
                log(f"P5 period on {ds} dev ({emb}): n = round(1 / "
                    f"{v['dev_recluster_rate']:.4f}) = {v['period']} (dev-selected {v['p1_tag']})")
                out["P5"].setdefault(emb, {})[ds] = v
                jobs += list(make_jobs(s, emb, ds, "test", [config], test))
        save()
        _run_stage(f"v3 {grp}: P5 test", jobs, s, log, failures)
    if s.enable_p6:
        # 5. P6 timers on test, every set and both back ends.
        if base:
            run_b4_dev(s, selection, log, failures, embeddings=base,
                       name="v3 hop 1: B4 dev subset")
            select_b4(s, selection, log, failures, embeddings=base)
        jobs = []
        for emb in base + derived:
            for ds in s.datasets:
                configs = p6_configs(s, emb, selection[emb][ds])
                if configs:
                    log(f"P6 periods on {ds} ({emb}): " + ", ".join(
                        f"{t:g} s = {p6_period(t, BASE_HOP_S * hop_factor(emb))} steps"
                        for t in s.p6_timers))
                jobs += list(make_jobs(s, emb, ds, "test", configs, _cell_files(s, emb, ds)[1]))
        _run_stage("v3 P6 timers test (all sets)", jobs, s, log, failures)
    if derived:
        # 6. P3.
        out["P3"] = run_extra(s, selection, "P3", log, failures, embeddings=derived)
    if base:
        # 7. Hop-1 sets: P4, and P1 for the period of P5.
        run_b4_dev(s, selection, log, failures, embeddings=base,
                   name="v3 hop 1: B4 dev subset")
        select_b4(s, selection, log, failures, embeddings=base)
        jobs = []
        for emb in base:
            for ds in s.datasets:
                chosen = selection[emb][ds]
                dev, _ = _cell_files(s, emb, ds)
                jobs += list(make_jobs(s, emb, ds, "dev",
                                       p4_configs(s, chosen) + p1_configs(s, chosen), dev))
        _run_stage("v3 hop 1: P4 and P1 dev subset", jobs, s, log, failures)
        jobs = []
        for emb in base:
            for ds in s.datasets:
                dev, test = _cell_files(s, emb, ds)
                configs = []
                best = select_p4(emb, ds, dev)
                if best is not None:
                    configs.append(best)
                config = _select_p5(s, selection, emb, ds, dev, log, failures, "P5")
                if config is not None:
                    configs.append(config)
                    out["P5"].setdefault(emb, {})[ds] = selection[emb][ds]["P5"]
                jobs += list(make_jobs(s, emb, ds, "test", configs, test))
        save()
        _run_stage("v3 hop 1: P4 and P5 test", jobs, s, log, failures)
    save()
    return out


def v3_configs(s, emb, chosen):
    """Every configuration that ``run_v3`` can produce for one cell (for ``expected_tags``)."""
    if hop_factor(emb) == 1 and emb not in s.v3_full_sets:
        configs = p4_configs(s, chosen)
    else:
        configs = list(sweep_configs(s, emb))
        if "B1" in chosen and "B3" in chosen:
            configs += [("B1", "ahc", dict(chosen["B1"]["params"])),
                        ("B3", "naive", dict(chosen["B3"]["params"]))]
            configs += b4_configs(s, chosen) + p4_configs(s, chosen)
            if hop_factor(emb) in s.b5_hop_factors:
                configs.append(b5_config(s, chosen))
            if "B4" in chosen:
                configs += p1_configs(s, chosen) + p3_configs(s, chosen)
    if "P5" in chosen and "B4" in chosen:
        configs.append(p5_config(s, chosen, chosen["P5"]["period"]))
    if s.enable_p6:
        configs += p6_configs(s, emb, chosen)
    return configs


def check_derived(s, log=print):
    """Each derived set must have one file for each file of its base set (no silent gap).

    Raises ``PreflightError`` if a derived file is missing. Returns
    {set: number of files}.
    """
    out, problems = {}, []
    for emb in s.embeddings:
        base, factor = parse_embedding(emb)
        if factor == 1:
            continue
        n = 0
        for ds in s.datasets:
            for split in SPLITS:
                rttms, _ = data.reference_files(s.refs_root, ds, split)
                for f in rttms:
                    if not os.path.exists(emb_path(s.root, base, ds, split, f)):
                        continue
                    if os.path.exists(emb_path(s.root, emb, ds, split, f)):
                        n += 1
                    else:
                        problems.append(f"{emb}/{split_key(ds, split)}/{f}")
        out[emb] = n
    if problems:
        raise PreflightError(f"{len(problems)} derived embedding files are missing (first: "
                             f"{problems[0]}). Run pipeline.derive_split for every set (cell 6b).")
    log("derived sets: " + ", ".join(f"{k} {v} files" for k, v in out.items()) + ": OK")
    return out


# CPU ms per step on the Kaggle CPU of full-v2 (Intel Xeon 2.20 GHz), only for the
# estimate that each stage prints. B4: measured 70 ms (hop 1); smaller caches at larger
# hops cost less. Window AHC: 55 ms at 600 rows, less while the window fills.
EST_B4_MS = {1: 70.0, 4: 59.0, 8: 47.0}
EST_AHC_MS = {1: 44.0, 4: 23.0, 8: 9.0}
EST_RECLUSTER = 0.2        # re-cluster rate of the gated methods (full-v2: 0.04 to 0.31)
_STEPS_CACHE = {}


def _by_hop(table, factor):
    keys = sorted(table)
    return table[min(keys, key=lambda k: (abs(k - factor), k))]


def est_ms_per_step(kind, params, factor):
    """Estimated CPU ms per step of one configuration (see ``EST_B4_MS``)."""
    b4, ahc = _by_hop(EST_B4_MS, factor), _by_hop(EST_AHC_MS, factor)
    if kind == "multistage":
        return b4
    if kind == "window_ahc":
        return ahc
    if kind == "fixed_schedule":
        full = ahc if params.get("backend") == "ahc" else b4
        return full / max(1, int(params.get("period", 1))) + 0.3
    if kind == "knn_gated" and params.get("backend") == "ahc":
        return EST_RECLUSTER * ahc + 0.4
    if kind in ("knn_gated", "centroid_gated", "centroid_threshold_gated"):
        return EST_RECLUSTER * b4 + 0.3
    if kind == "naive":
        return 0.05
    return 0.5   # offline B1 and B2, per embedding


def estimate_jobs(jobs):
    """(number of jobs without cached statistics, their steps, estimated CPU hours)."""
    n, steps, ms = 0, 0, 0.0
    for job in jobs:
        stats = os.path.join(sys_dir(job["root"], job["embedding"], job["dataset"],
                                     job["split"], job["tag"]), "stats", job["file_id"] + ".json")
        if os.path.exists(stats):
            continue
        key = (job["root"], job["embedding"], job["dataset"], job["split"], job["file_id"])
        if key not in _STEPS_CACHE:
            _STEPS_CACHE[key] = file_steps(*key[:5], job["ref_rttm"],
                                           job.get("max_seconds"))["n_steps"]
        n += 1
        steps += _STEPS_CACHE[key]
        ms += _STEPS_CACHE[key] * est_ms_per_step(job["kind"], job["params"],
                                                  hop_factor(job["embedding"]))
    return n, steps, ms / 3.6e6


def log_estimate(name, jobs, s, log=print):
    """Log the CPU-hour estimate of a stage (jobs with cached statistics cost nothing)."""
    try:
        n, steps, cpu_h = estimate_jobs(jobs)
    except Exception as e:  # the estimate must never stop a run
        log(f"{name}: no estimate ({type(e).__name__}: {e})")
        return None
    workers = max(1, s.n_workers)
    log(f"{name}: estimate {cpu_h:.2f} CPU h for {n} jobs without cached statistics "
        f"({steps} steps), about {cpu_h / workers:.2f} h on {workers} workers")
    return cpu_h


# ---------------------------------------------------------------------------
# Phase 3: scoring
# ---------------------------------------------------------------------------


def expected_tags(s, selection):
    """{(embedding, dataset): set of tags} that the current settings can produce.

    A cache that continues an earlier run can hold the directories of old
    configurations (for example B4 and P1 of full-v1 with the library
    deflicker). They must not reach the tables or the P1 selection, so
    ``score_all`` scores only these tags when it gets a selection.
    """
    out = {}
    for emb in s.embeddings:
        for ds in s.datasets:
            chosen = selection.get(emb, {}).get(ds, {})
            if s.run_v3 and (hop_factor(emb) > 1 or emb in s.v3_full_sets):
                configs = v3_configs(s, emb, chosen)
            else:
                configs = list(sweep_configs(s, emb))
                offline, streaming = main_configs(s, chosen, all_b4=True)
                configs += offline + streaming
                for method, on in (("P2", s.enable_p2), ("P3", s.enable_p3)):
                    if on and "B4" in chosen:
                        configs += extra_configs(s, method, chosen)[0]
                if s.run_v3:
                    configs += v3_configs(s, emb, chosen)
            out[(emb, ds)] = {make_tag(m, p) for m, _, p in configs}
    return out


def score_all(s, log=print, failures=None, selection=None):
    """Score the configuration directories in the cache.

    With ``selection`` (the dev selection of ``run_dev_sweep``), only the
    tags of ``expected_tags`` are scored; old tags in the cache are skipped
    and listed in the log. Without it, every directory is scored.
    dscore runs in subprocesses, ``s.n_workers`` at a time. A set that
    fails is recorded in ``failures`` and left out of the scores.
    """
    failures = failures if failures is not None else Failures()
    allowed = expected_tags(s, selection) if selection is not None else None
    skipped = set()
    from concurrent.futures import ThreadPoolExecutor

    tasks = []
    for emb in s.embeddings:
        for ds in s.datasets:
            for split in SPLITS:
                base = os.path.join(s.root, "sys", emb, split_key(ds, split))
                if not os.path.isdir(base):
                    continue
                for tag in sorted(os.listdir(base)):
                    if allowed is not None and tag not in allowed.get((emb, ds), set()):
                        skipped.add(f"{emb}/{split_key(ds, split)}/{tag}")
                        continue
                    stats_dir = os.path.join(sys_dir(s.root, emb, ds, split, tag), "stats")
                    if not os.path.isdir(stats_dir):
                        continue
                    files = sorted(f[:-5] for f in os.listdir(stats_dir) if f.endswith(".json"))
                    outputs = ["final"]
                    if os.path.isdir(os.path.join(sys_dir(s.root, emb, ds, split, tag), "causal")):
                        outputs.append("causal")
                    for output in outputs:
                        for collar in COLLARS[ds]:
                            tasks.append((s.root, s.dscore_dir, s.refs_root, emb, ds, split,
                                          tag, output, collar, files, s.max_seconds,
                                          s.rttm_merge_gap))
    if skipped:
        log(f"not scored: {len(skipped)} configurations of other settings in the cache "
            f"(for example {sorted(skipped)[0]})")
    log(f"scoring {len(tasks)} (configuration, output, collar) sets")
    with ThreadPoolExecutor(max_workers=max(1, s.n_workers)) as pool:
        scores = [sc for sc in pool.map(lambda a: try_score_config(failures, log, *a), tasks)
                  if sc is not None]
    log(f"scored {len(scores)} sets" + (f", {len(failures.failed)} failed jobs in total"
                                        if failures.failed else ""))
    return scores


# ---------------------------------------------------------------------------
# Preflight: checks of a few seconds before the long jobs
# ---------------------------------------------------------------------------


def expected_embedding_count(refs_root, embeddings, datasets, max_files=None):
    """Number of embedding files of a complete cache: one per reference file and model.

    ``max_files``: the QUICK limit per split (None: all files). Full run:
    482 reference files x 2 models = 964 (the output of version 6, full-v1).
    """
    n = 0
    for ds in datasets:
        for split in SPLITS:
            rttms, _ = data.reference_files(refs_root, ds, split)
            n += len(rttms) if max_files is None else min(max_files, len(rttms))
    return n * len(embeddings)


def count_embeddings(root, embeddings=None):
    """Number of cached embedding files (``root/emb/<model>/<dataset>_<split>/*.npz``).

    ``embeddings``: count only these sets (None: all). The preflight counts
    only the base embeddings, so the derived sets of a v3 run (for example
    ``ecapa_h4``) do not change the count.
    """
    names = ["*"] if embeddings is None else list(embeddings)
    return sum(len(glob.glob(os.path.join(root, "emb", n, "*", "*.npz"))) for n in names)


def _smallest(paths):
    return min(paths, key=lambda p: (os.path.getsize(p), p))


def _one_speaker_copy(ref_path, out_path):
    """The reference turns with one speaker label: DER > 0 if the file has 2+ speakers."""
    turns = read_rttm(ref_path)
    with open(out_path, "w") as f:
        for fid, start, dur, _ in turns:
            f.write(f"SPEAKER {fid} 1 {start:.3f} {dur:.3f} <NA> <NA> spk0 <NA> <NA>\n")
    return len({spk for *_, spk in turns})


def _cached_b1_dev_rttm(root, embeddings, datasets):
    """(embedding, dataset, tag, file_id, rttm path) of a cached B1 dev RTTM, or None."""
    for emb in embeddings:
        for ds in datasets:
            base = os.path.join(root, "sys", emb, split_key(ds, "dev"))
            for tag in sorted(glob.glob(os.path.join(base, "B1_*"))):
                rttms = glob.glob(os.path.join(tag, "final", "*.rttm"))
                if rttms:
                    path = _smallest(rttms)
                    return emb, ds, os.path.basename(tag), os.path.basename(path)[:-5], path
    return None


def preflight(dscore_dir, refs_root, root, embeddings, datasets, expected_embeddings=None,
              max_seconds=None, log=print):
    """Check the scorer and the cache in the first minutes, before the long jobs.

    1. dscore: the files exist, ``perl`` is there, every program has the
       executable bit (``score.dscore_problems``).
    2. dscore end to end, on the smallest dev reference of each dataset: the
       reference against itself must give DER 0, and the reference with one
       speaker label must give a DER above 0.
    3. If the cache has a B1 dev RTTM (a continued run), dscore scores that
       one file, and the DER must equal the per-file DER in the cached score
       (within 0.05). The cached score files are not used or changed.
    4. With ``expected_embeddings`` (set it when an earlier cache is
       attached): the cache must have exactly that many embedding files.

    Raises ``PreflightError`` with the cause and what to do. Returns a dict
    with the measured values.
    """
    fix = ("Do not start the long run. Check cell 5: it must download dscore or restore it "
           "with mode 0o755 (data.fetch_dscore), and perl must be installed. README.md, "
           "\"dscore and the preflight\", has the details.")
    out = {}
    problems = dscore_problems(dscore_dir)
    if problems:
        raise PreflightError("dscore is not usable: " + "; ".join(problems) + ". " + fix)
    log(f"preflight: dscore files, perl and executable bits OK ({dscore_dir})")
    tmp = tempfile.mkdtemp(prefix="diar-preflight-")
    try:
        for ds in datasets:
            rttms, uems = data.reference_files(refs_root, ds, "dev")
            if not rttms:
                raise PreflightError(f"no {ds} dev reference RTTMs under {refs_root}. " + fix)
            ref = _smallest(list(rttms.values()))
            fid = os.path.basename(ref)[:-5]
            uem = uem_lines_for(fid, uems.get(fid), max_seconds)
            one = os.path.join(tmp, f"{ds}-one-speaker", fid + ".rttm")
            os.makedirs(os.path.dirname(one))
            n_spk = _one_speaker_copy(ref, one)
            try:
                _, same = run_dscore(dscore_dir, [ref], [ref], collar=0.25, uem_lines=uem)
                _, wrong = run_dscore(dscore_dir, [ref], [one], collar=0.25, uem_lines=uem)
            except Exception as e:
                raise PreflightError(f"dscore failed on the {ds} dev reference {fid}: "
                                     f"{type(e).__name__}: {str(e)[-1500:]}. " + fix) from e
            der_same, der_wrong = same.get("DER"), wrong.get("DER")
            ok = (_finite(der_same) and abs(der_same) < 0.01 and _finite(der_wrong) and
                  (der_wrong > 0.0 or n_spk < 2))
            if not ok:
                raise PreflightError(
                    f"dscore gave a wrong DER on the {ds} dev reference {fid}: reference "
                    f"against itself {der_same} (must be 0), one speaker label {der_wrong} "
                    f"(must be > 0, the file has {n_spk} speakers). " + fix)
            out[f"{ds}_reference_check"] = {"file": fid, "der_self": der_same,
                                            "der_one_speaker": der_wrong}
            log(f"preflight: dscore on {ds} dev {fid}: DER {der_same:.2f} against itself, "
                f"{der_wrong:.2f} with one speaker label: OK")
        cached = _cached_b1_dev_rttm(root, embeddings, datasets)
        if cached is not None:
            emb, ds, tag, fid, path = cached
            rttms, uems = data.reference_files(refs_root, ds, "dev")
            local = os.path.join(tmp, "b1", fid + ".rttm")
            os.makedirs(os.path.dirname(local))
            shutil.copy(path, local)
            repair_rttm(local)   # as score_config does; the cache file does not change
            try:
                per_file, overall = run_dscore(dscore_dir, [rttms[fid]], [local], collar=0.25,
                                               uem_lines=uem_lines_for(fid, uems.get(fid),
                                                                       max_seconds))
            except Exception as e:
                raise PreflightError(f"dscore failed on the cached {emb}/{ds}_dev/{tag}/{fid}: "
                                     f"{type(e).__name__}: {str(e)[-1500:]}. " + fix) from e
            der = per_file.get(fid, overall).get("DER")
            if not _finite(der):
                raise PreflightError(f"dscore gave no DER for the cached {tag}/{fid}: {der}. "
                                     + fix)
            score = data.load_json(os.path.join(root, "scores", emb, split_key(ds, "dev"), tag,
                                                "final_collar0.25.json"))
            old = ((score or {}).get("per_file") or {}).get(fid, {}).get("DER")
            if old is not None and abs(der - old) > 0.05:
                raise PreflightError(
                    f"dscore gives DER {der:.2f} for the cached {emb}/{ds}_dev/{tag}/{fid}, but "
                    f"the cached score has {old:.2f}. The scorer or the reference files are not "
                    "the ones of the earlier run. Attach only the output that README.md names.")
            out["cached_b1_check"] = {"embedding": emb, "dataset": ds, "tag": tag, "file": fid,
                                      "der": der, "cached_der": old}
            log(f"preflight: dscore on the cached {emb}/{ds}_dev/{tag}/{fid}: DER {der:.2f}"
                + (f" (cached score {old:.2f}): OK" if old is not None else ": OK"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n_emb = count_embeddings(root, embeddings)
    out["n_embeddings"] = n_emb
    if expected_embeddings is not None:
        if n_emb != expected_embeddings:
            raise PreflightError(
                f"the cache {root} has {n_emb} embedding files, expected {expected_embeddings} "
                "(one per reference file and model). The attached input is not the complete "
                "earlier output. Attach only the output that README.md names (for full-v2: "
                "version 6, the full-v1 output, 964 files), or remove the input and run with a "
                "GPU to compute the embeddings.")
        log(f"preflight: {n_emb} cached embedding files, as expected: OK")
    else:
        log(f"preflight: {n_emb} cached embedding files (no earlier cache attached: no check)")
    return out


def _finite(x):
    return isinstance(x, (int, float)) and math.isfinite(x)
