"""Collect cached scores and timings into the files in ``results/``.

Outputs:
  results.json  every scored configuration with DER, compute cost and settings
  per_file.csv  one row per (configuration, output, collar, file)
  timing.csv    CPU cost per configuration: ms per step, re-cluster fraction,
                CPU seconds per audio hour
  summary.md    short tables of the test results for the dev-selected settings
  failures.csv  one row per failed job: stage, job ID, file, error (header only if none)
"""

import csv
import json
import os
import platform
import time

import numpy as np

from . import data
from .experiment import STREAMING_METHODS, edge_warning, grid_edge
from .pipeline import causal_stability, file_steps, split_key, sys_dir

METHOD_NAMES = {
    "B1": "B1 AHC (offline)",
    "B2": "B2 spectral (offline)",
    "B3": "B3 naive online",
    "B4": "B4 multi-stage (streaming)",
    "P1": "P1 kNN-gated multi-stage (streaming)",
    "P2": "P2 kNN-gated naive online + multi-stage (streaming)",
    "P3": "P3 centroid-gated multi-stage, no kNN vote (streaming)",
    "P4": "P4 kNN-gated AHC (streaming)",
    "B5": "B5 streaming AHC, every step (streaming)",
    "P5": "P5 fixed schedule, multi-stage every n-th step (streaming)",
    "P6": "P6 fixed timer, every T seconds (streaming; one row per timer and back end)",
}

# E5 (docs/framing.md, section 8): label stability of the causal output on test.
STABILITY_FIELDS = ("n_label_changes", "label_changes_per_min", "n_spurious_changes",
                    "spurious_changes_per_min", "speech_min")


def load_stats(root, embedding, dataset, split, tag):
    d = os.path.join(sys_dir(root, embedding, dataset, split, tag), "stats")
    if not os.path.isdir(d):
        return {}
    return {f[:-5]: data.load_json(os.path.join(d, f)) for f in sorted(os.listdir(d))
            if f.endswith(".json")}


# What each DER value means. results.json, per_file.csv and summary.md use these names.
DER_KINDS = {
    "offline": "offline clustering of the whole file",
    "causal_online": "label emitted when each embedding arrived (the real streaming output)",
    "final_after_recluster": "labels at the end of the stream, after the last full re-cluster "
                             "of the whole history (not a streaming output)",
}


def der_kind(streaming, output):
    if not streaming:
        return "offline"
    return "causal_online" if output == "causal" else "final_after_recluster"


def sys_speaker_count(stats, output):
    """System speaker count of one file for this output (see score.MIN_SPEAKER_S)."""
    if output == "causal" and stats.get("n_speakers_sys_causal") is not None:
        return stats["n_speakers_sys_causal"]
    return stats.get("n_speakers_sys")


def timing_summary(stats, output="final"):
    """Aggregate per-file stats of one configuration (``output``: final or causal)."""
    if not stats:
        return {}
    vals = list(stats.values())
    steps = sum(v["n_embeddings"] for v in vals)
    cpu_ms = sum(v["cpu_ms_total"] for v in vals)
    hours = sum(v["duration_s"] for v in vals) / 3600.0
    # Speaker counts with the minimum-speech rule. Statistics from an older
    # cache (no "min_speaker_s") counted every label; they are not mixed in.
    counted = [v for v in vals if v.get("min_speaker_s") is not None]
    errors = [sys_speaker_count(v, output) - v["n_speakers_ref"] for v in counted]
    out = {
        "n_files": len(vals),
        "audio_hours": hours,
        "n_embeddings": steps,
        "cpu_s_total": cpu_ms / 1000.0,
        "cpu_s_per_audio_hour": (cpu_ms / 1000.0 / hours) if hours else None,
        "speaker_count_correct_pct": (100.0 * float(np.mean([e == 0 for e in errors]))
                                      if errors else None),
        "speaker_count_abs_error_mean": float(np.mean(np.abs(errors))) if errors else None,
        "speaker_count_error_mean": float(np.mean(errors)) if errors else None,
        "peak_rss_mb_max": max(v["peak_rss_mb"] for v in vals),
    }
    if vals[0]["streaming"]:
        out["cpu_ms_per_step_mean"] = cpu_ms / steps if steps else None
        p95 = [v["cpu_ms_step"]["p95"] for v in vals if v["cpu_ms_step"] and v["cpu_ms_step"]["n"]]
        out["cpu_ms_per_step_p95_file_mean"] = float(np.mean(p95)) if p95 else None
        rec = sum(v["n_reclusters"] for v in vals)
        out["recluster_fraction"] = rec / steps if steps else None
    return out


def cpu_model():
    """Return the CPU model name of this machine, or None."""
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or None


def environment():
    env = {"python": platform.python_version(), "platform": platform.platform()}
    # CPU times are comparable only inside one CPU model (docs/framing.md, section 5).
    env["cpu_model"] = cpu_model()
    try:
        from importlib.metadata import version
        for pkg in ("numpy", "scipy", "scikit-learn", "spectralcluster", "torch", "torchaudio",
                    "speechbrain", "Resemblyzer", "librosa", "soundfile", "pyarrow",
                    "huggingface_hub"):
            try:
                env[pkg] = version(pkg)
            except Exception:
                env[pkg] = None
    except ImportError:
        pass
    try:
        import torch
        env["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except Exception:
        env["gpu"] = None
    env["cpu_count"] = os.cpu_count()
    return env


def embedding_summary(root, embeddings, datasets, splits=("dev", "test")):
    """Audio hours and GPU wall time of the embedding step."""
    out = {}
    for emb in embeddings:
        for ds in datasets:
            for split in splits:
                d = os.path.join(root, "emb", emb, split_key(ds, split))
                if not os.path.isdir(d):
                    continue
                hours, wall, n = 0.0, 0.0, 0
                for f in os.listdir(d):
                    if f.endswith(".npz") and ".tmp" not in f:
                        with np.load(os.path.join(d, f)) as z:
                            hours += float(z["duration_s"]) / 3600.0
                            wall += float(z["wall_s"])
                        n += 1
                out.setdefault(emb, {})[split_key(ds, split)] = {
                    "n_files": n, "audio_hours": hours, "wall_s": wall,
                    "real_time_factor": (wall / (hours * 3600.0)) if hours else None}
    return out


def file_stability(root, refs_root, key, file_id, max_seconds=None, cache=None):
    """E5 values of the causal test output of one file, or None (``pipeline.causal_stability``).

    ``key``: (embedding, dataset, split, tag). ``cache`` keeps the steps of
    each file, so that the reference and the embedding times load once.
    """
    emb, ds, split, tag = key
    rttm = os.path.join(sys_dir(root, emb, ds, split, tag), "causal", file_id + ".rttm")
    if refs_root is None or not os.path.exists(rttm):
        return None
    cache = cache if cache is not None else {}
    skey = (emb, ds, split, file_id)
    if skey not in cache:
        rttms, _ = data.reference_files(refs_root, ds, split)
        cache[skey] = (file_steps(root, emb, ds, split, file_id, rttms[file_id], max_seconds)
                       if file_id in rttms else None)
    if cache[skey] is None:
        return None
    return causal_stability(rttm, cache[skey])


def build_rows(scores, root, refs_root=None, max_seconds=None):
    """Rows of results.json (one per score set) and of per_file.csv (one per file).

    With ``refs_root``, the causal rows of streaming methods on test get the
    label stability of E5 (``STABILITY_FIELDS``): per file in per_file.csv,
    pooled over the files in results.json.
    """
    rows, per_file = [], []
    stats_cache, steps_cache, stability = {}, {}, {}
    for sc in scores:
        key = (sc["embedding"], sc["dataset"], sc["split"], sc["tag"])
        if key not in stats_cache:
            stats_cache[key] = load_stats(root, *key)
        stats = stats_cache[key]
        first = next(iter(stats.values()), {})
        streaming = bool(first.get("streaming"))
        row = {
            "embedding": sc["embedding"], "dataset": sc["dataset"], "split": sc["split"],
            "method": first.get("method") or sc["tag"].split("_")[0], "tag": sc["tag"],
            "kind": first.get("kind"), "params": first.get("params"),
            "output": sc["output"], "der_kind": der_kind(streaming, sc["output"]),
            "collar": sc["collar"],
            "der": sc["overall"]["DER"], "jer": sc["overall"].get("JER"),
            "n_files_scored": len(sc["files"]), "missing_files": sc["missing"],
        }
        row.update(timing_summary({f: stats[f] for f in sc["files"] if f in stats},
                                  sc["output"]))
        rows.append(row)
        with_e5 = streaming and sc["output"] == "causal" and sc["split"] == "test"
        e5_files = []
        for f, m in sc["per_file"].items():
            st = stats.get(f, {})
            step = st.get("cpu_ms_step") or {}
            e5 = {}
            if with_e5:
                if (key, f) not in stability:
                    try:
                        stability[(key, f)] = file_stability(root, refs_root, key, f,
                                                             max_seconds, steps_cache)
                    except Exception as e:  # a report must not stop for E5
                        print(f"WARNING E5 not computed for {'/'.join(key)}/{f}: "
                              f"{type(e).__name__}: {e}")
                        stability[(key, f)] = None
                e5 = stability[(key, f)] or {}
                if e5:
                    e5_files.append(e5)
            per_file.append({
                "embedding": sc["embedding"], "dataset": sc["dataset"], "split": sc["split"],
                "method": row["method"], "tag": sc["tag"], "output": sc["output"],
                "der_kind": row["der_kind"],
                "collar": sc["collar"], "file_id": f, "der": m["DER"], "jer": m.get("JER"),
                "duration_s": st.get("duration_s"), "n_embeddings": st.get("n_embeddings"),
                "cpu_ms_total": st.get("cpu_ms_total"), "cpu_ms_step_mean": step.get("mean"),
                "cpu_ms_step_p95": step.get("p95"), "n_reclusters": st.get("n_reclusters"),
                "recluster_fraction": st.get("recluster_fraction"),
                "n_speakers_sys": sys_speaker_count(st, sc["output"]),
                "n_speakers_ref": st.get("n_speakers_ref"),
                "n_speakers_sys_labels": st.get("n_speakers_sys_labels"),
                "n_speakers_ref_all": st.get("n_speakers_ref_all"),
                "min_speaker_s": st.get("min_speaker_s"),
                **{k: e5.get(k) for k in STABILITY_FIELDS},
            })
        if e5_files:
            minutes = sum(v["speech_min"] for v in e5_files)
            row["label_changes_per_min"] = (sum(v["n_label_changes"] for v in e5_files) / minutes
                                            if minutes else None)
            row["spurious_changes_per_min"] = (sum(v["n_spurious_changes"] for v in e5_files)
                                               / minutes if minutes else None)
    return rows, per_file


FAILURE_FIELDS = ("stage", "job_id", "file_id", "error")


def write_csv(path, rows, fields=None):
    if not rows and not fields:
        open(path, "w").close()
        return
    keys = list(fields or rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in keys})


def _fmt(v, digits=2):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return str(v)


def select_p1(rows, p1_taus, method="P1"):
    """The P1 vote threshold with the lowest causal dev DER (collar 0.25 s).

    Returns {embedding: {dataset: {tag, threshold, dev_causal_der, grid,
    grid_edge}}}. ``grid_edge`` is "low" or "high" if the selected value is
    on the edge of ``p1_taus`` (then extend the grid), else None.
    ``method="P2"`` or ``"P3"`` does the same for the optional P2 and P3.
    ``p1_taus=None``: the grid of each embedding and dataset is the set of
    values in its dev rows (P3: the gate grid depends on the B3 threshold).

    A tie of the DER goes to the lowest threshold, as in the run
    (``experiment.select_on_dev`` takes the first value of the ascending
    grid). The rows are in tag order, and "thr0.15" comes before "thr0_",
    so without this rule a tie between the vote thresholds 0 and 0.15 gave
    a tag that did not run on test (v3 run S2, Kaggle version 12).
    """
    best = {}

    def key(der, tau):
        return (der, float("inf") if tau is None else float(tau))

    for r in rows:
        if (r["method"] != method or r["split"] != "dev" or r["output"] != "causal"
                or r["collar"] != 0.25 or r["missing_files"]):
            continue
        cur = best.setdefault(r["embedding"], {}).get(r["dataset"])
        tau = (r.get("params") or {}).get("threshold")
        if cur is None or key(r["der"], tau) < key(cur["dev_causal_der"], cur["threshold"]):
            grid = p1_taus
            if grid is None:
                grid = sorted({(q.get("params") or {}).get("threshold") for q in rows
                               if q["method"] == method and q["split"] == "dev"
                               and q["embedding"] == r["embedding"]
                               and q["dataset"] == r["dataset"]} - {None})
            best[r["embedding"]][r["dataset"]] = {
                "tag": r["tag"], "threshold": tau, "dev_causal_der": r["der"],
                "grid": list(grid),
                "grid_edge": grid_edge(tau, grid) if tau is not None else None}
    return best


def extra_grid(rows, settings, method):
    """The grid of P2 or P4 (from the settings) or P3 (None: from its dev rows)."""
    if method == "P2":
        return settings.get("p2_taus") or settings.get("p1_taus", ())
    if method == "P4":
        return settings.get("p1_taus", ())
    return None


def grid_warnings(selection, p1_selection):
    """Warnings for dev-selected values on the edge of their grid."""
    out = []
    for emb, by_ds in selection.items():
        for ds, by_m in by_ds.items():
            for m, v in sorted(by_m.items()):
                if "grid" in v:
                    w = edge_warning(f"{m} threshold on {ds} dev ({emb})",
                                     v["params"]["threshold"], v["grid"])
                    if w:
                        out.append(w)
    for emb, by_ds in p1_selection.items():
        for ds, v in sorted(by_ds.items()):
            if v["threshold"] is not None:
                w = edge_warning(f"P1 vote threshold on {ds} dev ({emb})", v["threshold"],
                                 v["grid"])
                if w:
                    out.append(w)
    return out


def streaming_comparison(rows, p1_selection):
    """The primary comparison of the streaming methods on test.

    One entry per streaming configuration: causal (online) DER, CPU ms per
    step and re-cluster fraction first; the final DER after re-cluster is
    the last field. The final labels of P1 come from full re-clusters of the
    whole history, the same as B4, so do not use them to compare P1 with B4.
    """
    index = {(r["embedding"], r["dataset"], r["split"], r["tag"], r["output"], r["collar"]): r
             for r in rows}
    out = []
    for r in rows:
        if (r["split"] != "test" or r["method"] not in STREAMING_METHODS
                or r["output"] != "causal" or r["collar"] != 0.25):
            continue
        key = (r["embedding"], r["dataset"], "test", r["tag"])
        fin = index.get(key + ("final", 0.25))
        c0 = index.get(key + ("causal", 0.0))
        f0 = index.get(key + ("final", 0.0))
        sel = p1_selection.get(r["embedding"], {}).get(r["dataset"], {})
        out.append({
            "embedding": r["embedding"], "dataset": r["dataset"], "method": r["method"],
            "tag": r["tag"], "p1_dev_selected": r["method"] == "P1" and sel.get("tag") == r["tag"],
            "causal_der": r["der"],
            "causal_der_collar0": c0["der"] if c0 else None,
            "cpu_ms_per_step_mean": r.get("cpu_ms_per_step_mean"),
            "cpu_ms_per_step_p95_file_mean": r.get("cpu_ms_per_step_p95_file_mean"),
            "recluster_fraction": r.get("recluster_fraction"),
            "speaker_count_correct_pct_causal": r.get("speaker_count_correct_pct"),
            "n_files": r["n_files_scored"],
            "final_der_after_recluster": fin["der"] if fin else None,
            "final_der_after_recluster_collar0": f0["der"] if f0 else None,
        })
    out.sort(key=lambda e: (e["embedding"], e["dataset"], e["method"], e["tag"]))
    return out


SUMMARY_NOTES = [
    "Causal DER (online) is the label that a method emitted when each embedding arrived. "
    "It is the streaming result. Compare B3, B4 and P1 on causal DER and CPU ms/step.",
    "Final DER is the offline result for B1 and B2. For B4, P1, P2 and P3 it uses the labels "
    "at the end of the stream, so it is not a streaming output. There is no extra re-cluster "
    "at the end. B4 re-clusters at every step, so its end labels come from a full re-cluster "
    "of the whole history. The end labels of P1 come from its last full B4 step, plus the "
    "cheap labels after that step. They are close to those of B4 but not the same. Do not "
    "present the final DER of P1 as \"P1 matches B4\". B3 never re-clusters, so its final "
    "DER equals its causal DER.",
    "Spk count OK %: share of files where the number of speakers with at least 2 s of speech "
    "is the same in the system output and in the reference (causal output for streaming "
    "methods, final output for offline methods).",
    "CPU time: `time.process_time`, one thread per worker. CPU ms/step is for streaming "
    "methods only. Offline methods report CPU seconds per audio hour.",
]


def summary_markdown(rows, selection, settings, quick, failed=(), p1_selection=None,
                     warnings=(), shard_failures=()):
    """Test DER of the dev-selected configurations, with compute cost.

    Streaming methods: the causal (online) DER comes first, with CPU ms per
    step and the re-cluster rate. The final DER (after re-cluster) has its
    own column, after them.
    """
    if p1_selection is None:
        p1_selection = select_p1(rows, settings.get("p1_taus", ()))
    extra_best = {m: select_p1(rows, extra_grid(rows, settings, m), m)
                  for m in ("P2", "P3", "P4")}
    lines = ["# Results summary", ""]
    if quick:
        lines += ["**QUICK run** (a few files, first part of each file only). "
                  "Use these numbers only to check that the pipeline works.", ""]
    if failed:
        lines += [f"**{len(failed)} failed jobs.** These configurations are not in the "
                  "tables. See `failures.csv`.", ""]
        lines += [f"- `{r['job_id']}` ({r['stage']}, file {r['file_id'] or '?'}): {r['error']}"
                  for r in failed[:20]]
        if len(failed) > 20:
            lines.append(f"- and {len(failed) - 20} more")
        lines.append("")
    if shard_failures:
        lines += [f"**{len(shard_failures)} audio shards could not be downloaded.** Their "
                  "files are not in the tables. Continue the run (README.md, \"Full run\").", ""]
        lines += [f"- `{x}`" for x in shard_failures] + [""]
    if warnings:
        lines += ["**Grid warnings.** A dev-selected value is on the edge of its grid:", ""]
        lines += [f"- {w}" for w in warnings] + [""]
    lines += ["Oracle VAD. DER in percent, overlapped speech scored. "
              "Thresholds were selected on the dev split. The P1 row marked * has the vote "
              "threshold with the lowest causal DER on the dev subset.", ""]
    index = {}
    for r in rows:
        index[(r["embedding"], r["dataset"], r["split"], r["tag"], r["output"], r["collar"])] = r
    for emb in settings["embeddings"]:
        for ds in settings["datasets"]:
            sel = selection.get(emb, {}).get(ds, {})
            tags = sorted({r["tag"] for r in rows if r["embedding"] == emb and r["dataset"] == ds
                           and r["split"] == "test"})
            if not tags:
                continue
            p1_best = p1_selection.get(emb, {}).get(ds, {}).get("tag")
            extra_tags = {v.get(emb, {}).get(ds, {}).get("tag") for v in extra_best.values()}
            extra_collar = ds == "ami"
            header = ["Method", "Tag", "Causal DER (online)"]
            if extra_collar:
                header += ["Causal DER (collar 0)"]
            header += ["CPU ms/step", "Re-cluster %",
                       "Final DER (offline, or after re-cluster)"]
            if extra_collar:
                header += ["Final DER (collar 0)"]
            header += ["CPU s / audio h", "Spk count OK %", "Files"]
            lines += [f"## {ds} test, {emb} embeddings", "",
                      "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
            for tag in tags:
                fin = index.get((emb, ds, "test", tag, "final", 0.25))
                if fin is None:
                    continue
                cau = index.get((emb, ds, "test", tag, "causal", 0.25))
                m = fin["method"]
                if m in ("B1", "B3") and sel.get(m, {}).get("tag") != tag:
                    continue
                selected = tag == p1_best or tag in extra_tags
                name = METHOD_NAMES.get(m, m) + (" *" if selected else "")
                main = cau or fin
                cells = [name, f"`{tag}`", _fmt(cau["der"]) if cau else "-"]
                if extra_collar:
                    c0 = index.get((emb, ds, "test", tag, "causal", 0.0))
                    cells += [_fmt(c0["der"]) if c0 else "-"]
                rf = main.get("recluster_fraction")
                cells += [_fmt(main.get("cpu_ms_per_step_mean"), 3),
                          _fmt(100 * rf, 1) if rf is not None else "-",
                          _fmt(fin["der"])]
                if extra_collar:
                    f0 = index.get((emb, ds, "test", tag, "final", 0.0))
                    cells += [_fmt(f0["der"]) if f0 else "-"]
                cells += [_fmt(fin.get("cpu_s_per_audio_hour"), 1),
                          _fmt(main.get("speaker_count_correct_pct"), 0),
                          f"{fin['n_files_scored']}" + (f" ({len(fin['missing_files'])} missing)"
                                                        if fin["missing_files"] else "")]
                lines.append("| " + " | ".join(cells) + " |")
            lines.append("")
    lines += [f"- {n}" for n in SUMMARY_NOTES] + [""]
    return "\n".join(lines)


def write_results(results_dir, scores, settings, selection, root, quick, extra=None,
                  failures=None):
    """Write the files in ``results_dir``. ``failures``: a ``pipeline.Failures`` or None.

    results.json has a "failed" list (empty if nothing failed) and
    "n_jobs_attempted"; failures.csv has the same rows.
    """
    os.makedirs(results_dir, exist_ok=True)
    failed = failures.rows if failures is not None else []
    rows, per_file = build_rows(scores, root, settings.get("refs_root"),
                                settings.get("max_seconds"))
    p1_selection = select_p1(rows, settings.get("p1_taus", ()))
    warnings = grid_warnings(selection, p1_selection)
    shard_failures = sorted({f"{k}: {x}" for k, v in ((extra or {}).get("file_mapping") or {}).items()
                             for x in (v.get("shards_failed") or [])})
    rows.sort(key=lambda r: (r["embedding"], r["dataset"], r["split"], r["tag"],
                             r["output"], -r["collar"]))
    timing_rows = [{k: r.get(k) for k in (
        "embedding", "dataset", "split", "method", "tag", "n_files", "audio_hours",
        "n_embeddings", "cpu_s_total", "cpu_s_per_audio_hour", "cpu_ms_per_step_mean",
        "cpu_ms_per_step_p95_file_mean", "recluster_fraction", "peak_rss_mb_max")}
        for r in rows if r["output"] == "final" and r["collar"] == 0.25]
    results = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "quick": quick,
        "settings": settings,
        "environment": environment(),
        "selection": selection,
        "p1_selection": p1_selection,
        "p2_selection": select_p1(rows, extra_grid(rows, settings, "P2"), "P2"),
        "p3_selection": select_p1(rows, extra_grid(rows, settings, "P3"), "P3"),
        "p4_selection": select_p1(rows, extra_grid(rows, settings, "P4"), "P4"),
        "grid_warnings": warnings,
        "der_kinds": DER_KINDS,
        "streaming_comparison": streaming_comparison(rows, p1_selection),
        "notes": SUMMARY_NOTES,
        "embedding_extraction": embedding_summary(root, settings["embeddings"],
                                                  settings["datasets"]),
        "configs": rows,
        "failed": failed,
        "n_jobs_attempted": len(failures.attempted) if failures is not None else None,
    }
    if extra:
        results.update(extra)
    with open(os.path.join(results_dir, "results.json"), "w") as f:
        json.dump(results, f, indent=1, default=str)
    write_csv(os.path.join(results_dir, "per_file.csv"), per_file)
    write_csv(os.path.join(results_dir, "timing.csv"), timing_rows)
    write_csv(os.path.join(results_dir, "failures.csv"), failed, FAILURE_FIELDS)
    with open(os.path.join(results_dir, "summary.md"), "w") as f:
        f.write(summary_markdown(rows, selection, settings, quick, failed, p1_selection,
                                 warnings, shard_failures))
    for w in warnings:
        print(w)
    return results
