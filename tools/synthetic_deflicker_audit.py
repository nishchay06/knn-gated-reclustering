"""Synthetic audit of the B4 deflicker modes (docs/framing.md, section 4.1).

Usage:

    python3 tools/synthetic_deflicker_audit.py [--workers N]

The tool prints a Markdown table: the causal and final accuracy of B4 with
each deflicker mode, the causal accuracy of P1 (vote threshold 0.3), and a
per-step oracle. It then prints the result of a harder regime (longer
streams). It needs numpy, scipy, scikit-learn and spectralcluster 0.2.24,
and runs on CPU only. The run takes about 75 CPU minutes: about 6 minutes
with 16 worker processes (the default is one worker for each CPU, at most 16).

Stream generator (``make_stream``, the same model as ``stream`` in
tests/test_b4_b2_audit.py):

* Each speaker has a random unit mean in 64 dimensions. A common direction
  (weight 0.4) is added to all means, and the means are normalised again.
  Thus the speakers are similar to each other, as with real embeddings.
* The speaker sequence is a series of turns. Each turn has a new speaker,
  chosen at random (never the speaker of the turn before). A turn is
  1 + Geometric(1/12) steps long (13 steps on average).
* Each embedding is its speaker mean plus AR(1) noise (rho 0.8, scale 1.5).
  The noise of consecutive steps is correlated, as with overlapped windows.
  Each embedding is then normalised to unit length.
* Stream i has seed i and 3 + (i mod 6) speakers. With 8 streams, the
  speaker counts are 3, 4, 5, 6, 7, 8, 3 and 4.

Methods (src/diar):

* B4: ``MultiStageStreaming`` with L=50, U1=100, U2=600 (Wang et al. 2022),
  fallback threshold 0.8 (cosine distance) and the "ratio" eigen-gap. One
  run for each deflicker mode: "library", "stable" and "emitted".
* P1: ``run_knn_gated`` on the same B4 backend, k=10, window 600, vote
  threshold 0.3, minimum similarity 0.2 (1 - fallback threshold).

Metrics, pooled over all steps of all streams:

* accuracy: the share of steps with the correct label, after one optimal
  one-to-one map (Hungarian method) between the labels and the true speakers
  of the whole stream. "Causal" uses the label that the method emitted at
  each step. "Final" uses the labels at the end of the stream.
* per-step oracle: at step t, the clusters of the B4 partition of items
  0..t get their optimal one-to-one map to the true speakers of these items.
  The step is correct if item t then has its true speaker. This is the
  causal accuracy of the best names for each step, without a constraint
  between steps. It does not depend on the deflicker mode.

The tool also checks that the final partition of B4 is the same for all
deflicker modes (the deflicker only renames the clusters).
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")    # one thread per process: the workers run in parallel

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "src"))

from diar.cluster import MultiStageStreaming  # noqa: E402
from diar.knn_gated import run_knn_gated  # noqa: E402

PAPER_BOUNDS = {"L": 50, "U1": 100, "U2": 600}
FALLBACK_THRESHOLD = 0.8
EIGENGAP = "ratio"
P1_PARAMS = {"k": 10, "window": 600, "threshold": 0.3,
             "min_similarity": round(1.0 - FALLBACK_THRESHOLD, 4)}
B4_MODES = ("library", "stable", "emitted")
HARD_MODES = ("library", "emitted")
P1_MODES = ("library", "emitted")


def make_stream(n_spk, n, seed, dim=64, common=0.4, noise=1.5, rho=0.8, mean_turn=12):
    """One synthetic stream: unit embeddings X (n, dim) and true speakers y (n,)."""
    rng = np.random.default_rng(seed)
    c = rng.normal(size=dim)
    c /= np.linalg.norm(c)
    rng.normal(size=(2, dim))     # kept: the same random sequence as tests/test_b4_b2_audit.py
    means = rng.normal(size=(n_spk, dim))
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    means = means + common * c
    means /= np.linalg.norm(means, axis=1, keepdims=True)
    y, prev = [], -1
    while len(y) < n:
        s = int(rng.integers(n_spk))
        if s != prev:
            y += [s] * int(1 + rng.geometric(1 / mean_turn))
            prev = s
    y = np.array(y[:n])
    X, e = np.zeros((n, dim)), rng.normal(size=dim)
    for t in range(n):
        e = rho * e + np.sqrt(1 - rho ** 2) * rng.normal(size=dim)
        X[t] = means[y[t]] + noise * e / np.sqrt(dim)
    return X / np.linalg.norm(X, axis=1, keepdims=True), y


def n_correct(true, pred):
    """Number of items with the correct label after one optimal one-to-one map."""
    t_ids, ti = np.unique(true, return_inverse=True)
    p_ids, pi = np.unique(pred, return_inverse=True)
    c = np.bincount(pi * len(t_ids) + ti, minlength=len(p_ids) * len(t_ids)).reshape(
        len(p_ids), len(t_ids))
    r, k = linear_sum_assignment(c, maximize=True)
    return int(c[r, k].sum())


def oracle_correct(labels, y):
    """True if the last item of ``labels`` gets its true speaker under the optimal map."""
    t_ids, ti = np.unique(y, return_inverse=True)
    p_ids, pi = np.unique(labels, return_inverse=True)
    c = np.bincount(pi * len(t_ids) + ti, minlength=len(p_ids) * len(t_ids)).reshape(
        len(p_ids), len(t_ids))
    r, k = linear_sum_assignment(c, maximize=True)
    mapped = dict(zip(r.tolist(), k.tolist()))
    return mapped.get(int(pi[-1])) == int(ti[-1])


def stream_params(i, n_steps):
    return {"n_spk": 3 + i % 6, "n": n_steps, "seed": i}


def run_b4(job):
    """One B4 run. Returns counts of correct steps and the final partition."""
    sp, mode, bounds, with_oracle = job
    X, y = make_stream(**sp)
    ms = MultiStageStreaming(**bounds, fallback_threshold=FALLBACK_THRESHOLD,
                             deflicker=mode, eigengap=EIGENGAP)
    causal = np.zeros(len(y), dtype=np.int64)
    oracle = 0
    for t, x in enumerate(X):
        labels = ms.full_step(x)
        causal[t] = labels[-1]
        if with_oracle:
            oracle += oracle_correct(labels, y[:t + 1])
    final = np.asarray(ms.labels(), dtype=np.int64)
    return {"n": len(y), "causal": n_correct(y, causal), "final": n_correct(y, final),
            "oracle": oracle if with_oracle else None, "final_labels": final}


def run_p1(job):
    sp, mode, bounds = job
    X, y = make_stream(**sp)
    r = run_knn_gated(X, **P1_PARAMS, backend="multistage", **bounds,
                      fallback_threshold=FALLBACK_THRESHOLD, deflicker=mode,
                      eigengap=EIGENGAP)
    return {"n": len(y), "causal": n_correct(y, r.causal), "final": n_correct(y, r.final),
            "reclusters": int(r.n_reclusters)}


def _same_partition(a, b):
    pairs = set(zip(a.tolist(), b.tolist()))
    return len(pairs) == len(set(a.tolist())) == len(set(b.tolist()))


def _pct(results, key):
    return 100.0 * sum(r[key] for r in results) / sum(r["n"] for r in results)


def main(n_streams=8, n_steps=1500, hard_steps=3000, bounds=None, workers=None):
    """Run the audit. Returns (result dict, Markdown text)."""
    bounds = dict(bounds or PAPER_BOUNDS)
    b4_jobs = [(stream_params(i, n_steps), m, bounds, m == "emitted")
               for i in range(n_streams) for m in B4_MODES]
    hard_jobs = [(stream_params(i, hard_steps), m, bounds, m == "emitted")
                 for i in range(n_streams) for m in HARD_MODES] if hard_steps else []
    p1_jobs = [(stream_params(i, n_steps), m, bounds) for i in range(n_streams)
               for m in P1_MODES]
    workers = workers or min(os.cpu_count() or 1, 16)
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            hard_f = [ex.submit(run_b4, j) for j in hard_jobs]   # longest jobs first
            b4_f = [ex.submit(run_b4, j) for j in b4_jobs]
            p1_f = [ex.submit(run_p1, j) for j in p1_jobs]
            b4 = [f.result() for f in b4_f]
            hard = [f.result() for f in hard_f]
            p1 = [f.result() for f in p1_f]
    else:
        b4 = [run_b4(j) for j in b4_jobs]
        hard = [run_b4(j) for j in hard_jobs]
        p1 = [run_p1(j) for j in p1_jobs]

    def by_mode(results, jobs, mode):
        return [r for r, j in zip(results, jobs) if j[1] == mode]

    res = {"n_streams": n_streams, "n_steps": n_steps, "hard_steps": hard_steps,
           "speakers": [stream_params(i, n_steps)["n_spk"] for i in range(n_streams)],
           "b4": {}, "p1": {}, "hard": {}}
    for m in B4_MODES:
        rs = by_mode(b4, b4_jobs, m)
        res["b4"][m] = {"causal": _pct(rs, "causal"), "final": _pct(rs, "final")}
    res["b4"]["oracle"] = _pct(by_mode(b4, b4_jobs, "emitted"), "oracle")
    for m in P1_MODES:
        rs = by_mode(p1, p1_jobs, m)
        res["p1"][m] = {"causal": _pct(rs, "causal"), "final": _pct(rs, "final"),
                        "recluster_pct": 100.0 * sum(r["reclusters"] for r in rs) /
                        sum(r["n"] for r in rs)}
    for m in HARD_MODES:
        rs = by_mode(hard, hard_jobs, m)
        if rs:
            res["hard"][m] = {"causal": _pct(rs, "causal"), "final": _pct(rs, "final")}
    if hard:
        res["hard"]["oracle"] = _pct(by_mode(hard, hard_jobs, "emitted"), "oracle")
    # The deflicker only renames clusters: the final partitions must agree.
    finals = {}
    for r, j in zip(b4, b4_jobs):
        finals.setdefault(j[0]["seed"], []).append(r["final_labels"])
    res["same_final_partition"] = all(_same_partition(f[0], g) for f in finals.values()
                                      for g in f[1:])
    return res, markdown(res)


def markdown(res):
    b4, p1 = res["b4"], res["p1"]
    spk = res["speakers"]
    lines = [
        f"Synthetic streams: {res['n_streams']} streams of {res['n_steps']:,} steps, "
        f"{min(spk)} to {max(spk)} speakers (tools/synthetic_deflicker_audit.py).", "",
        f"| Deflicker | B4 causal | B4 final | P1 causal (thr {P1_PARAMS['threshold']:g}) |",
        "|---|---:|---:|---:|",
        f"| library (full-v1) | {b4['library']['causal']:.1f}% | {b4['library']['final']:.1f}% "
        f"| {p1['library']['causal']:.1f}% |",
        f"| previous step, new labels only (\"stable\") | {b4['stable']['causal']:.1f}% | "
        f"{b4['stable']['final']:.1f}% | - |",
        f"| emitted labels (\"emitted\", full-v2) | {b4['emitted']['causal']:.1f}% | "
        f"{b4['emitted']['final']:.1f}% | {p1['emitted']['causal']:.1f}% |",
        f"| per-step oracle | {b4['oracle']:.1f}% | - | - |", ""]
    h = res["hard"]
    if h:
        lines += [f"Harder regime ({res['hard_steps']:,} steps, the same streams otherwise): "
                  f"B4 causal {h['library']['causal']:.1f}% (library), "
                  f"{h['emitted']['causal']:.1f}% (emitted), {h['oracle']:.1f}% (per-step "
                  f"oracle); B4 final {h['emitted']['final']:.1f}%.", ""]
    lines += [f"P1 re-cluster rate: {p1['library']['recluster_pct']:.1f}% (library), "
              f"{p1['emitted']['recluster_pct']:.1f}% (emitted). Same final B4 partition "
              f"for every deflicker mode: {'yes' if res['same_final_partition'] else 'no'}."]
    return "\n".join(lines)


def cli(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--streams", type=int, default=8)
    ap.add_argument("--steps", type=int, default=1500)
    ap.add_argument("--hard-steps", type=int, default=3000)
    ap.add_argument("--workers", type=int, default=None,
                    help="worker processes (default: the number of CPUs, at most 16)")
    a = ap.parse_args(argv)
    _, text = main(a.streams, a.steps, a.hard_steps, workers=a.workers)
    print(text)


if __name__ == "__main__":
    cli()
