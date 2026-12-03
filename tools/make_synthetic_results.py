"""Write a synthetic results set (results.json + per_file.csv) for tools/analyze_results.py.

The files have the schema of src/diar/report.py. The DER values come from a
scenario with known effects, so the tests can check the statistics and the
verdict of the analysis tool:

  F1  P1 = B4 + 0.1 points, B4 about 6x the CPU of P1, B3 4 points worse
  F2  with ECAPA, B3 is 3 points better than P1 and B4 (Resemblyzer as F1)
  F3  F1 on VoxConverse, P1 2 points worse than B4 on AMI
  F4  P1 2 points worse than B4 everywhere, B3 worse than P1

Usage:

    python3 tools/make_synthetic_results.py F1 <out_dir> [--p2] [--p3] [--seed 0]

With --p3, P3 (the ablation without the kNN vote) is 1 point worse than P1
in every scenario, at about the same CPU cost.

With --v3, the results also have the v3 experiments (docs/framing.md,
section 8): P4 and P5 for the hop-1 sets, and the derived sets
resemblyzer_h4, resemblyzer_h8, ecapa_h4 and ecapa_h8 with B1, B3, B4, P1,
P3, P4, B5 and P5 (the files and the per-file B4 DER of each derived set are
those of its base set). The known v3 effects (on top of the scenario):

  CLAIM-C  P4 = B3 - 2 for ecapa_h4 (holds), P4 = B3 + 1 elsewhere (fails),
           plus 1 point at hop factor 1 and 0.5 points at hop factor 8
  CLAIM-D  B5 = P4 - 0.1 and 6x the CPU of P4 (holds), but B5 = P4 - 2 for
           resemblyzer_h8 (fails)
  CLAIM-E  P5 = P1 + 1 (P1 beats P5), but P5 = P1 for ecapa_h8 (ties)
  Regime   B3 = B4 - 1 at hop factor 8 (B4 does not recover), else the
           scenario (F1: B3 = B4 + 4, B4 recovers)
  Main hop P4 dev DER is lowest at hop factor 8 (3.2 s) for both embeddings
  E5       label changes per minute: B3 4, B4 6, P1 3, P3 3.5, P4 2, B5 2.5,
           P5 5; half of them are spurious

With --p6 (and --v3), every set also has P6, the fixed timers of 60, 120
and 300 s with both back ends (docs/framing.md, 8.6). The known effects
(CLAIM-F): P1 and P4 re-cluster on 25% of the steps on test.

  MS timers   60 s: re-cluster rate 30%, P1 + 1 point (eligible: P1 beats it)
              120 s: 10%, P1 + 0;  300 s: 5%, P1 + 2 (not eligible: no claim)
  AHC timers  60 s: 30%, P4 - 1 (eligible: P4 loses to it); 120 s and 300 s
              as the MS timers, with P4

No audio and no clustering: only numbers.
"""

import argparse
import csv
import json
import os

import numpy as np

N_FILES = {("voxconverse", "test"): 40, ("ami", "test"): 16,
           ("voxconverse", "dev"): 12, ("ami", "dev"): 6}
TAUS = (0.3, 0.4, 0.5, 0.6, 0.8, 0.9)
AHC_T = {"resemblyzer": 0.35, "ecapa": 0.8}
NAIVE_T = {"resemblyzer": 0.75, "ecapa": 0.25}
MS = {"L": 50, "U1": 100, "U2": 600}
CPU_MS_STEP = {"B3": 0.05, "B4": 57.0, "P1": 9.5, "P2": 9.0, "P3": 8.0, "P4": 3.0,
               "B5": 18.0, "P5": 9.0, "P6": 1.0}
DERIVED = ("resemblyzer_h4", "resemblyzer_h8", "ecapa_h4", "ecapa_h8")
STREAMING_M = ("B3", "B4", "P1", "P2", "P3", "P4", "B5", "P5", "P6")
P6_TIMERS = {60: (0.30, 1.0), 120: (0.10, 0.0), 300: (0.05, 2.0)}   # T: (rate, DER shift)
CHANGES_PER_MIN = {"P6": 5.5, "B3": 4.0, "B4": 6.0, "P1": 3.0, "P2": 3.2, "P3": 3.5, "P4": 2.0,
                   "B5": 2.5, "P5": 5.0}
P4_HOP_DEV = {1: 1.0, 4: 0.0, 8: 0.5}     # extra P4 DER by hop factor (dev and test)
P5_PERIOD_RATE = 0.25                     # P1 re-cluster rate at the best vote threshold
P3_GATES = (0.0, 0.05, 0.1, 0.15, 0.2, 0.3)   # margins above the B3 threshold

# Mean causal DER shift relative to B4 per scenario: {(embedding, dataset): {method: shift}}.
SCENARIOS = {
    "F1": lambda emb, ds: {"P1": 0.1, "B3": 4.0, "P2": 0.3},
    "F2": lambda emb, ds: ({"P1": 0.1, "B3": -3.0, "P2": -3.0} if emb == "ecapa"
                           else {"P1": 0.1, "B3": 4.0, "P2": 0.3}),
    "F3": lambda emb, ds: ({"P1": 0.1, "B3": 4.0, "P2": 0.3} if ds == "voxconverse"
                           else {"P1": 2.0, "B3": 4.0, "P2": 2.0}),
    "F4": lambda emb, ds: {"P1": 2.0, "B3": 5.0, "P2": 2.5},
}


def tag_of(method, params):
    """Same scheme as diar.experiment.make_tag (copied, so that no import is needed)."""
    keys = {"threshold": "thr", "fallback_threshold": "fb", "p_percentile": "p",
            "min_similarity": "sim", "max_skip": "R", "window": "W", "k": "k", "L": "L",
            "U1": "U1", "U2": "U2", "centroid_threshold": "c"}
    parts = [method]
    for key in sorted(params, key=lambda k: list(keys).index(k) if k in keys else 99):
        if key == "backend":
            continue
        v = params[key]
        parts.append(f"{keys.get(key, key)}{v:g}" if isinstance(v, float) else
                     f"{keys.get(key, key)}{v}")
    return "_".join(parts)


def parse(emb):
    """(base, hop factor) of a set name (see analyze_results.parse_embedding)."""
    head, sep, tail = emb.rpartition("_h")
    return (head, int(tail)) if sep and tail.isdigit() else (emb, 1)


def v3_shift(emb, ds, shift):
    """The v3 effects (see the module docstring) on top of the scenario shift."""
    base, factor = parse(emb)
    shift = dict(shift)
    if factor == 8:
        shift["B3"] = -1.0
    shift["P4"] = (shift["B3"] + (-2.0 if emb == "ecapa_h4" else 1.0)
                   + P4_HOP_DEV.get(factor, 0.0))
    shift["B5"] = shift["P4"] - (2.0 if emb == "resemblyzer_h8" else 0.1)
    shift["P5"] = shift["P1"] + (0.0 if emb == "ecapa_h8" else 1.0)
    return shift


def v3_configs(emb, period):
    """P4 (every vote threshold), B5 (derived sets only) and P5 of one embedding set."""
    base, factor = parse(emb)
    t = AHC_T[base]
    out = [("P4", "knn_gated", {"backend": "ahc", "ahc_threshold": t, "history": 600, "k": 10,
                                "threshold": tau, "min_similarity": round(1 - t, 4),
                                "window": 600, "max_skip": None}) for tau in TAUS]
    if factor > 1:
        out.append(("B5", "window_ahc", {"ahc_threshold": t, "history": 600}))
    out.append(("P5", "fixed_schedule", {"backend": "multistage", **MS, "fallback_threshold": t,
                                         "k": 10, "window": 600, "period": period}))
    return out


def p6_configs(emb):
    """P6 with both back ends and every timer of ``P6_TIMERS``."""
    base, factor = parse(emb)
    t = AHC_T[base]
    out = []
    for timer in P6_TIMERS:
        common = {"k": 10, "window": 600, "period": int(round(timer / (0.4 * factor))),
                  "timer_s": timer}
        out.append(("P6", "fixed_schedule", {"backend": "multistage", **MS,
                                             "fallback_threshold": t, **common}))
        out.append(("P6", "fixed_schedule", {"backend": "ahc", "ahc_threshold": t,
                                             "history": 600, **common}))
    return out


def method_configs(emb, with_p2, with_p3=False, with_v3=False, with_p6=False):
    base, factor = parse(emb)
    if factor > 1:   # derived set: no B2, no P2
        out = [c for c in method_configs(base, False, True) if c[0] != "B2"]
        return (out + v3_configs(emb, round(1 / P5_PERIOD_RATE))
                + (p6_configs(emb) if with_p6 else []))
    t, c = AHC_T[emb], NAIVE_T[emb]
    out = [("B1", "ahc", {"threshold": t}), ("B3", "naive", {"threshold": c}),
           ("B2", "spectral", {"fallback_threshold": t, "p_percentile": 0.95}),
           ("B4", "multistage", {**MS, "fallback_threshold": t})]
    gated = [("P1", "knn_gated")] + ([("P2", "centroid_gated")] if with_p2 else [])
    for m, kind in gated:
        for tau in TAUS:
            p = {"backend": "multistage", **MS, "fallback_threshold": t, "k": 10,
                 "threshold": tau, "min_similarity": round(1 - t, 4), "window": 600,
                 "max_skip": None}
            if m == "P2":
                p["centroid_threshold"] = c
            out.append((m, kind, p))
    if with_p3:
        for g in P3_GATES:
            out.append(("P3", "centroid_threshold_gated", {
                "backend": "multistage", **MS, "fallback_threshold": t,
                "threshold": round(min(c + g, 0.99), 4), "max_skip": None}))
    if with_v3:
        out += v3_configs(emb, round(1 / P5_PERIOD_RATE))
    if with_p6:
        out += p6_configs(emb)
    return out


def make(scenario, out, with_p2=False, seed=0, with_p3=False, with_v3=False, with_p6=False):
    """Write results.json and per_file.csv of ``scenario`` into ``out``."""
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)
    configs, per_file = [], []
    selection = {}
    cells = {}                       # (base, dataset, split) -> (B4 DER, embeddings) per file
    sets = ("resemblyzer", "ecapa") + (DERIVED if with_v3 else ())
    for emb in sets:
        model, factor = parse(emb)
        for ds in ("voxconverse", "ami"):
            shift = SCENARIOS[scenario](model, ds)
            shift["P3"] = shift["P1"] + 1.0
            if with_v3:
                shift = v3_shift(emb, ds, shift)
            collars = (0.25, 0.0) if ds == "ami" else (0.25,)
            for split in ("dev", "test"):
                n = N_FILES[(ds, split)]
                files = [f"{ds[:3]}{split}{i:03d}" for i in range(n)]
                if factor == 1:
                    base = rng.uniform(8, 25, size=n)          # B4 causal DER per file
                    n_emb = rng.integers(300, 3000, size=n)
                    cells[(model, ds, split)] = (base, n_emb)
                else:
                    base, n_emb = cells[(model, ds, split)]
                    n_emb = np.ceil(n_emb / factor).astype(int)
                for m, kind, params in method_configs(emb, with_p2, with_p3, with_v3, with_p6):
                    if split == "dev" and m in ("B2", "B5", "P5", "P6"):
                        continue
                    tag = tag_of(m, params)
                    streaming = m in STREAMING_M
                    tau = params.get("threshold") if m in ("P1", "P2", "P3", "P4") else None
                    # P1/P2/P4: the vote threshold 0.6 is best on dev; others cost a bit of DER.
                    # P3: the gate B3 threshold + 0.1 is best.
                    best = NAIVE_T[model] + 0.1 if m == "P3" else 0.6
                    tau_cost = 0.0 if tau is None else 4.0 * abs(tau - best)
                    m_shift = shift.get(m, 0.0)
                    if m == "P6":
                        gate = "P4" if params["backend"] == "ahc" else "P1"
                        p6_shift = P6_TIMERS[params["timer_s"]][1]
                        if gate == "P4" and params["timer_s"] == 60:
                            p6_shift = -1.0
                        m_shift = shift.get(gate, 0.0) + p6_shift
                    causal = base + m_shift + tau_cost + rng.normal(0, 0.15, n)
                    if m in ("B1", "B2"):
                        causal = base - 3.0 + rng.normal(0, 0.5, n)
                    final = causal if m in ("B1", "B2", "B3") else base - 6.0 + rng.normal(0, 0.1, n)
                    step = CPU_MS_STEP.get(m, 0.0)
                    if tau is not None and m != "P3":
                        step *= 0.6 + tau / 2
                    cpu = (step * n_emb * rng.uniform(0.9, 1.1, n) if streaming
                           else 0.3 * n_emb)
                    rec = (n_emb if m in ("B4", "B5") else np.zeros(n, int) if m == "B3"
                           else (n_emb * (0.1 + tau / 4)).astype(int) if tau is not None
                           else n_emb // params["period"] if m == "P5"
                           else (n_emb * P6_TIMERS[params["timer_s"]][0]).astype(int)
                           if m == "P6"
                           else np.ones(n, int))
                    outputs = [("final", final)] + ([("causal", causal)] if streaming else [])
                    for output, der in outputs:
                        for collar in collars:
                            d = der + (5.0 if collar == 0.0 else 0.0)
                            for f, v, ne, cp, r in zip(files, d, n_emb, cpu, rec):
                                e5 = {}
                                if (with_v3 and streaming and output == "causal"
                                        and split == "test"):
                                    minutes = float(ne) * 0.4 * factor / 60
                                    ch = int(round(CHANGES_PER_MIN[m] * minutes))
                                    e5 = {"n_label_changes": ch, "n_spurious_changes": ch // 2,
                                          "speech_min": minutes,
                                          "label_changes_per_min": ch / minutes,
                                          "spurious_changes_per_min": (ch // 2) / minutes}
                                elif with_v3:
                                    e5 = dict.fromkeys(("n_label_changes", "n_spurious_changes",
                                                        "speech_min", "label_changes_per_min",
                                                        "spurious_changes_per_min"))
                                per_file.append({**e5,
                                    "embedding": emb, "dataset": ds, "split": split, "method": m,
                                    "tag": tag, "output": output,
                                    "der_kind": ("offline" if not streaming else "causal_online"
                                                 if output == "causal" else "final_after_recluster"),
                                    "collar": collar, "file_id": f, "der": round(float(v), 2),
                                    "jer": None, "duration_s": float(ne) * 0.45,
                                    "n_embeddings": int(ne), "cpu_ms_total": float(cp),
                                    "cpu_ms_step_mean": float(cp / ne) if streaming else None,
                                    "cpu_ms_step_p95": None, "n_reclusters": int(r),
                                    "recluster_fraction": float(r / ne) if streaming else None,
                                    "n_speakers_sys": 3, "n_speakers_ref": 3})
                            configs.append({
                                "embedding": emb, "dataset": ds, "split": split, "method": m,
                                "tag": tag, "kind": kind, "params": params, "output": output,
                                "der_kind": per_file[-1]["der_kind"], "collar": collar,
                                # Pooled DER: weighted by the number of embeddings.
                                "der": round(float(np.average(d, weights=n_emb)), 2),
                                "jer": None, "n_files_scored": n, "missing_files": [],
                                "n_files": n, "audio_hours": float(n_emb.sum()) * 0.45 / 3600,
                                "n_embeddings": int(n_emb.sum()),
                                "cpu_s_total": float(cpu.sum()) / 1000,
                                "cpu_s_per_audio_hour": float(cpu.sum()) / 1000 /
                                (float(n_emb.sum()) * 0.45 / 3600),
                                "speaker_count_correct_pct": 50.0,
                                "cpu_ms_per_step_mean": float(cpu.sum() / n_emb.sum())
                                if streaming else None,
                                "recluster_fraction": float(rec.sum() / n_emb.sum())
                                if streaming else None})
            selection.setdefault(emb, {})[ds] = {
                "B1": {"tag": tag_of("B1", {"threshold": AHC_T[model]}), "kind": "ahc",
                       "params": {"threshold": AHC_T[model]}, "dev_der": 10.0},
                "B3": {"tag": tag_of("B3", {"threshold": NAIVE_T[model]}), "kind": "naive",
                       "params": {"threshold": NAIVE_T[model]}, "dev_der": 12.0}}
            if with_v3:
                p5 = [c for c in method_configs(emb, with_p2, with_p3, True) if c[0] == "P5"][0]
                p1 = [c for c in method_configs(emb, with_p2, with_p3, True)
                      if c[0] == "P1" and c[2]["threshold"] == 0.6][0]
                selection[emb][ds]["P5"] = {"tag": tag_of("P5", p5[2]),
                                            "period": p5[2]["period"],
                                            "p1_tag": tag_of("P1", p1[2]),
                                            "dev_recluster_rate": P5_PERIOD_RATE}
    results = {"created_utc": "synthetic", "quick": False, "synthetic_scenario": scenario,
               "settings": {"embeddings": list(sets),
                            "datasets": ["voxconverse", "ami"], "p1_taus": list(TAUS)},
               "selection": selection, "configs": configs, "failed": []}
    with open(os.path.join(out, "results.json"), "w") as f:
        json.dump(results, f, indent=1)
    with open(os.path.join(out, "per_file.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(per_file[0]))
        w.writeheader()
        w.writerows(per_file)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("scenario", choices=sorted(SCENARIOS))
    ap.add_argument("out")
    ap.add_argument("--p2", action="store_true", help="also write P2 configurations")
    ap.add_argument("--p3", action="store_true", help="also write P3 configurations")
    ap.add_argument("--v3", action="store_true",
                    help="also write the v3 methods (P4, B5, P5) and the derived sets")
    ap.add_argument("--p6", action="store_true", help="also write P6 (the fixed timers)")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    print("wrote", make(args.scenario, args.out, args.p2, args.seed, args.p3, args.v3,
                        args.p6))


if __name__ == "__main__":
    main()
