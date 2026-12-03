"""Pipeline steps: embed a split, cluster one file, score one configuration.

Every step writes its output to the cache directory and skips work whose
output already exists, so a stopped run can continue where it stopped.

Cache layout (``root`` is for example /kaggle/working/diar-cache/full):

  root/mapping/<dataset>_<split>.json            mirror row -> official ID
  root/emb/<embedding>/<dataset>_<split>/<id>.npz   (also the derived sets, for
                                                   example ecapa_h4, see derive_split)
  root/sys/<embedding>/<dataset>_<split>/<tag>/{final,causal}/<id>.rttm
  root/sys/<embedding>/<dataset>_<split>/<tag>/stats/<id>.json
  root/scores/<embedding>/<dataset>_<split>/<tag>/<output>_collar<c>.json
"""

import os
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing import get_context

import numpy as np

from . import data
from .cluster import run_method
from .embed import load_embeddings, save_embeddings
from .score import (MIN_SPEAKER_S, DscoreError, count_speakers, dominant_speakers,
                    label_stability, labels_at_times, labels_to_segments, read_rttm,
                    reference_stats, repair_rttm, run_dscore, select_in_regions, speech_regions,
                    uem_lines_for, write_rttm)
from .timing import peak_rss_mb, summarize_ms

STREAMING_KINDS = ("naive", "multistage", "knn_gated", "centroid_gated",
                   "centroid_threshold_gated", "window_ahc", "fixed_schedule")


def split_key(dataset, split):
    return f"{dataset}_{split}"


def emb_path(root, embedding, dataset, split, file_id):
    return os.path.join(root, "emb", embedding, split_key(dataset, split), file_id + ".npz")


def sys_dir(root, embedding, dataset, split, tag):
    return os.path.join(root, "sys", embedding, split_key(dataset, split), tag)


def cluster_job_id(job):
    """Readable ID of one cluster job, for logs and failures.csv."""
    return "/".join([job["embedding"], split_key(job["dataset"], job["split"]), job["tag"],
                     job["file_id"]])


def score_job_id(embedding, dataset, split, tag, output, collar):
    """Readable ID of one scoring set (configuration, output, collar)."""
    return "/".join([embedding, split_key(dataset, split), tag, output, f"collar{collar}"])


class Failures:
    """Jobs that failed. The run logs each failure and continues.

    A job is one cluster job (one file, one configuration) or one scoring
    set (one configuration, output and collar). ``rows`` has one dict per
    failed job: stage, job_id, file_id, error. If a later attempt of the
    same job succeeds, its failure is removed.
    """

    def __init__(self):
        self.attempted = {}   # job_id -> stage
        self.failed = {}      # job_id -> row

    def ok(self, stage, job_id):
        self.attempted[job_id] = stage
        self.failed.pop(job_id, None)

    def add(self, stage, job_id, file_id, error, log=print):
        self.attempted[job_id] = stage
        self.failed[job_id] = {"stage": stage, "job_id": job_id, "file_id": file_id or "",
                               "error": str(error)}
        log(f"FAILED {stage} job {job_id} (file {file_id or '?'}): {error}")

    @property
    def rows(self):
        return [self.failed[k] for k in sorted(self.failed)]

    def share(self):
        return len(self.failed) / len(self.attempted) if self.attempted else 0.0

    def summary(self):
        n, total = len(self.failed), len(self.attempted)
        if not n:
            return f"failures: none ({total} jobs)"
        lines = [f"failures: {n} of {total} jobs ({100 * self.share():.1f}%)"]
        lines += [f"  {r['stage']:8s} {r['job_id']}  file {r['file_id'] or '?'}: {r['error']}"
                  for r in self.rows]
        return "\n".join(lines)

    def check(self, max_share, log=print, soft_methods=("P2", "P3", "P4", "P5", "P6")):
        """Print the summary. Raise if more than ``max_share`` of the jobs failed.

        Also raise if a dev selection failed (stage "select", see
        ``experiment.record_selection_problems``), whatever the share. A failed
        selection of a method in ``soft_methods`` (the optional P2 and P3) does
        not raise. It gives an "EXTRAS INCOMPLETE" block in the log, and it
        stays in failures.csv. The v3 methods P4 and P5 are soft for the same
        reason: a time-budget stop cuts them last, and the next version continues. Kaggle attaches only the last version without
        an error as an input, so a version must not fail for the extras only.
        """
        log(self.summary())
        selects = [r for r in self.rows if r["stage"] == "select"]
        soft = [r for r in selects
                if any(r["job_id"].endswith(f"/{m}-selection") for m in soft_methods)]
        if soft:
            log("=" * 78)
            log(f"EXTRAS INCOMPLETE: {len(soft)} dev selections of "
                f"{'/'.join(soft_methods)} failed or used an incomplete grid. The version "
                "does not fail for this. Continue the extras in a new version "
                "(EXTRAS_ONLY = True). See failures.csv.")
            for r in soft:
                log(f"  - {r['job_id']}: {r['error']}")
            log("=" * 78)
        selects = [r for r in selects if r not in soft]
        if selects:
            raise RuntimeError(f"{len(selects)} dev selections failed or used an incomplete "
                               f"grid (first: {selects[0]['job_id']}: {selects[0]['error']}); "
                               "see failures.csv")
        if self.share() > max_share:
            raise RuntimeError(f"{len(self.failed)} of {len(self.attempted)} jobs failed "
                               f"({100 * self.share():.1f}% > {100 * max_share:.1f}%); "
                               "see failures.csv")


def cut_regions(regions, max_seconds):
    """Keep only the part of the regions before ``max_seconds`` (None = all)."""
    if max_seconds is None:
        return regions
    return [(a, min(b, max_seconds)) for a, b in regions if a < max_seconds]


# ---------------------------------------------------------------------------
# Step 1: audio -> embeddings
# ---------------------------------------------------------------------------


def embed_split(dataset, split, embedders, root, refs_root, data_root,
                max_files=None, max_seconds=None, keep_parquet=False, deadline=None,
                log=print):
    """Download the mirror shards of one split and cache embeddings for every file.

    ``embedders``: {name: embedder with .embed(wav) -> (emb, centers)}.
    ``max_files`` / ``max_seconds``: QUICK mode limits (None = no limit).
    ``deadline``: a ``time.time()`` value; stop before the next file after it.
    Returns the mapping {file_id: info}.

    When a run continues from an earlier cache, this function returns
    without a download if all embeddings are cached: in QUICK mode when
    ``max_files`` files are complete, and in a full run when every shard is
    complete. The shard list of the pinned revision is kept in the mapping
    file, so this check needs no Hugging Face request. Pass embedders that
    load their model on first use (``embed.LazyEmbedder``), and no model
    loads either.
    """
    rttms, _ = data.reference_files(refs_root, dataset, split)
    map_path = os.path.join(root, "mapping", split_key(dataset, split) + ".json")
    state = data.load_json(map_path, {"files": {}, "shards_done": []})
    signatures = None

    def all_cached(fid):
        return all(os.path.exists(emb_path(root, n, dataset, split, fid)) for n in embedders)

    def enough():
        if deadline is not None and time.time() >= deadline:
            return True
        return max_files is not None and sum(all_cached(f) for f in state["files"]) >= max_files

    def shard_complete(shard):
        return shard in state["shards_done"] and all(
            all_cached(f) for f in state["files"] if state["files"][f]["shard"] == shard)

    if deadline is not None and time.time() >= deadline:
        log(f"[{dataset}/{split}] time budget for embeddings reached")
        return state["files"]
    if enough() or (state.get("shards") and all(shard_complete(x) for x in state["shards"])):
        n_cached = sum(all_cached(f) for f in state["files"])
        log(f"[{dataset}/{split}] {n_cached} files cached; no download needed")
        return state["files"]
    import torch

    if not state.get("shards"):
        state["shards"] = data.hf_shards(dataset, split)
        data.save_json(map_path, state)
    for shard in state["shards"]:
        if enough():
            break
        if shard_complete(shard):
            continue
        log(f"[{dataset}/{split}] downloading {shard}")
        try:
            local = data.download_shard(dataset, shard, data_root)
        except Exception as e:
            # All attempts failed (for example a rate limit that lasts longer
            # than the retries). Do not stop the run: the other shards and the
            # clustering continue, and a later version downloads this shard.
            log(f"WARNING [{dataset}/{split}] could not download {shard} "
                f"({type(e).__name__}: {e}). Its files are left out of this run. "
                "Continue the run in a new version to download it (README.md).")
            state["shards_failed"] = sorted(set(state.get("shards_failed", [])) | {shard})
            data.save_json(map_path, state)
            continue
        if shard in state.get("shards_failed", []):
            state["shards_failed"] = [x for x in state["shards_failed"] if x != shard]
        for row in data.iter_rows(local):
            if enough():
                break
            try:
                fid, how = data.map_row(row, rttms, signatures or {})
            except ValueError:
                signatures = signatures or data.reference_signatures(rttms)
                fid, how = data.map_row(row, rttms, signatures)
            if fid in state["files"] and state["files"][fid]["shard"] != shard:
                raise RuntimeError(f"{fid} appears in two mirror rows; stop (plan 3.1)")
            if all_cached(fid) and fid in state["files"]:
                continue
            wav = data.decode_audio(row["bytes"])
            duration = len(wav) / data.SAMPLE_RATE
            ref = reference_stats(read_rttm(rttms[fid]))
            info = {"shard": shard, "row": row["row"], "how": how, "duration_s": duration,
                    "ref_last_end_s": ref["last_end_s"], "ref_speech_s": ref["speech_s"],
                    "ref_n_speakers": ref["n_speakers"],
                    "duration_ok": bool(ref["last_end_s"] <= duration + 1.0)}
            if not info["duration_ok"]:
                log(f"WARNING {fid}: reference ends at {ref['last_end_s']:.1f}s, "
                    f"audio is {duration:.1f}s")
            if max_seconds is not None:
                wav = wav[:int(max_seconds * data.SAMPLE_RATE)]
            for name, embedder in embedders.items():
                path = emb_path(root, name, dataset, split, fid)
                if os.path.exists(path):
                    continue
                t0 = time.perf_counter()
                emb, centers = embedder.embed(wav)
                if torch.cuda.is_available():
                    torch.cuda.synchronize()
                wall = time.perf_counter() - t0
                save_embeddings(path, emb, centers, duration_s=len(wav) / data.SAMPLE_RATE,
                                wall_s=wall, window_s=embedder.window_s, hop_s=embedder.hop_s)
                info[f"embed_wall_s_{name}"] = wall
            state["files"][fid] = info
            data.save_json(map_path, state)
            log(f"[{dataset}/{split}] {fid} ({how}) {duration / 60:.1f} min embedded")
        else:
            state["shards_done"] = sorted(set(state["shards_done"]) | {shard})
            data.save_json(map_path, state)
        if not keep_parquet and os.path.exists(local):
            os.remove(local)
    return state["files"]


# ---------------------------------------------------------------------------
# Step 1b: derived embedding sets (larger hop) from the cached base embeddings
# ---------------------------------------------------------------------------


def derived_name(base, factor):
    """Name of the derived set of ``base`` with hop factor ``factor``, for example ecapa_h4."""
    return f"{base}_h{int(factor)}"


def parse_embedding(name):
    """(base embedding, hop factor) of an embedding set name: ecapa -> (ecapa, 1)."""
    head, sep, tail = name.rpartition("_h")
    if sep and head and tail.isdigit() and int(tail) > 1:
        return head, int(tail)
    return name, 1


def derive_file(base_path, out_path, ref_rttm, factor, max_seconds=None):
    """Write the derived embeddings of one file (hop factor ``factor``).

    The base embeddings have a hop of 0.4 s on a fixed time grid. The base
    embeddings with index f*j, ..., f*j + f - 1 form group j (a grid with
    the hop 0.4 s x f). Only the base embeddings that the oracle VAD keeps
    are members (window centre in reference speech, the same rule as
    ``vad_select``). A group with no member has no derived embedding.

    * Embedding: the mean of the L2-normalized members, L2-normalized.
    * Time (``centers``): the centre of the group, the midpoint between the
      first and the last member centre.
    * ``member_centers`` and ``member_group``: the members and their group,
      so that each derived embedding labels the span of its group
      (``vad_select``).

    A group covers at most f consecutive base hops. It can contain a short
    pause between two speech regions, the same as a base window: a window
    of 1.5 s or 1.6 s whose centre is in speech also covers the audio
    around it. A group never mixes speech that is more than f hops apart.
    """
    d = load_embeddings(base_path)
    regions = cut_regions(speech_regions(read_rttm(ref_rttm)), max_seconds)
    keep = np.flatnonzero(select_in_regions(d["centers"], regions))
    emb = np.asarray(d["emb"], dtype=np.float64)[keep]
    emb = emb / np.maximum(np.linalg.norm(emb, axis=1, keepdims=True), 1e-10)
    members = np.asarray(d["centers"], dtype=np.float64)[keep]
    cells, group = np.unique(keep // int(factor), return_inverse=True)
    sums = np.zeros((len(cells), d["emb"].shape[1]))
    np.add.at(sums, group, emb)
    means = sums / np.maximum(np.linalg.norm(sums, axis=1, keepdims=True), 1e-10)
    first = np.full(len(cells), np.inf)
    last = np.full(len(cells), -np.inf)
    np.minimum.at(first, group, members)
    np.maximum.at(last, group, members)
    centers = (first + last) / 2.0 if len(cells) else np.zeros(0)
    base_hop = float(d["hop_s"]) if "hop_s" in d else 0.4
    meta = {"duration_s": float(d["duration_s"]), "wall_s": 0.0,
            "hop_s": base_hop * int(factor), "base_hop_s": base_hop,
            "hop_factor": int(factor), "member_centers": members,
            "member_group": group.astype(np.int64),
            "max_seconds": -1.0 if max_seconds is None else float(max_seconds)}
    if "window_s" in d:
        meta["window_s"] = float(d["window_s"]) + (int(factor) - 1) * base_hop
    save_embeddings(out_path, means, centers, **meta)
    return len(cells)


def derive_split(root, refs_root, base, factor, dataset, split, max_seconds=None, log=print):
    """Write the derived set ``<base>_h<factor>`` of one split from the cached base embeddings.

    Needs no audio and no GPU. Files that exist are skipped. Returns
    (number of base files, number of derived files written now).
    """
    rttms, _ = data.reference_files(refs_root, dataset, split)
    name = derived_name(base, factor)
    n_base, n_new = 0, 0
    for f in sorted(rttms):
        src = emb_path(root, base, dataset, split, f)
        if not os.path.exists(src):
            continue
        n_base += 1
        dst = emb_path(root, name, dataset, split, f)
        if os.path.exists(dst):
            continue
        derive_file(src, dst, rttms[f], factor, max_seconds)
        n_new += 1
    log(f"[{dataset}/{split}] {name}: {n_base} base files, {n_new} derived files written, "
        f"{n_base - n_new} cached")
    return n_base, n_new


# ---------------------------------------------------------------------------
# Step 2: embeddings -> labels -> RTTM (one file, one configuration)
# ---------------------------------------------------------------------------


def vad_select(d, regions):
    """Oracle VAD on one embedding file. Returns (X, centers, seg_times, seg_group).

    ``X`` and ``centers`` are the rows that the clusterer gets. A base set
    keeps the embeddings whose window centre is in a speech region, and
    each kept embedding labels the frames nearest to its centre
    (``seg_times = centers``, ``seg_group = None``).

    A derived set (``derive_file``) has the base embeddings of each group
    in ``member_centers`` and ``member_group``. The VAD runs on the members,
    and a group stays if one of its members stays. Each kept member labels
    the frames nearest to its centre with the label of its group
    (``seg_times`` = the kept member centres, ``seg_group`` = the row of
    their group in ``X``). Thus a derived embedding labels the span of its
    group, and labels that are constant over each group of the base set
    give the same segments as the derived set.
    """
    if "member_centers" not in d:
        keep = select_in_regions(d["centers"], regions)
        centers = d["centers"][keep]
        return d["emb"][keep], centers, centers, None
    members = np.asarray(d["member_centers"], dtype=np.float64)
    group = np.asarray(d["member_group"], dtype=np.int64)
    mkeep = select_in_regions(members, regions)
    keep = np.zeros(len(d["centers"]), dtype=bool)
    keep[group[mkeep]] = True
    row = np.cumsum(keep) - 1
    return d["emb"][keep], d["centers"][keep], members[mkeep], row[group[mkeep]]


def expand_labels(labels, seg_group):
    """Labels of the times that ``labels_to_segments`` gets (see ``vad_select``)."""
    labels = np.asarray(labels, dtype=np.int64)
    return labels if seg_group is None else labels[seg_group]


def cluster_job(job):
    """Cluster one file with one configuration. ``job`` is a plain dict (picklable).

    Keys: root, embedding, dataset, split, file_id, tag, kind, params,
    ref_rttm, max_seconds.
    """
    out = sys_dir(job["root"], job["embedding"], job["dataset"], job["split"], job["tag"])
    stats_path = os.path.join(out, "stats", job["file_id"] + ".json")
    cached = data.load_json(stats_path)
    if cached is not None:
        return cached
    d = load_embeddings(emb_path(job["root"], job["embedding"], job["dataset"],
                                 job["split"], job["file_id"]))
    ref = read_rttm(job["ref_rttm"])
    regions = cut_regions(speech_regions(ref), job.get("max_seconds"))
    # Oracle VAD: keep the embeddings whose window centre is in reference speech.
    X, centers, seg_times, seg_group = vad_select(d, regions)
    t0 = time.perf_counter()
    if X.shape[0] > 0:
        res = run_method(job["kind"], X, job["params"])
        final, causal, step_ms = res.final, res.causal, res.step_cpu_ms
        n_reclusters, extra = res.n_reclusters, res.extra
    else:
        final = causal = np.zeros(0, dtype=np.int64)
        step_ms, n_reclusters, extra = np.zeros(0), 0, {}
    wall = time.perf_counter() - t0
    gap = job.get("merge_gap", 0.0)
    final_segments = labels_to_segments(seg_times, expand_labels(final, seg_group), regions)
    write_rttm(os.path.join(out, "final", job["file_id"] + ".rttm"), job["file_id"],
               final_segments, merge_gap=gap)
    streaming = job["kind"] in STREAMING_KINDS
    causal_segments = None
    if streaming:
        causal_segments = labels_to_segments(seg_times, expand_labels(causal, seg_group),
                                             regions)
        write_rttm(os.path.join(out, "causal", job["file_id"] + ".rttm"), job["file_id"],
                   causal_segments, merge_gap=gap)
    # Speaker counts (see score.MIN_SPEAKER_S): the system count comes from the
    # segments that are scored, the reference count from the reference turns in
    # the same part of the file. The raw counts are kept as well.
    max_s = job.get("max_seconds")
    ref_turns = [(s, s + d, spk) for _, s, d, spk in ref]
    n_spk_ref = count_speakers(ref_turns, MIN_SPEAKER_S, max_s)
    n_spk_ref_all = count_speakers(ref_turns, 0.0, max_s)
    stats = {
        "file_id": job["file_id"],
        "tag": job["tag"],
        "method": job.get("method"),
        "kind": job["kind"],
        "params": job["params"],
        "streaming": streaming,
        "duration_s": float(d["duration_s"]),
        "n_embeddings": int(X.shape[0]),
        "cpu_ms_total": float(np.sum(step_ms)),
        "cpu_ms_step": summarize_ms(step_ms) if streaming else None,
        "wall_s": wall,
        "n_reclusters": int(n_reclusters),
        "recluster_fraction": (n_reclusters / X.shape[0]) if (streaming and X.shape[0]) else None,
        "min_speaker_s": MIN_SPEAKER_S,
        "n_speakers_sys": count_speakers(final_segments, MIN_SPEAKER_S),
        "n_speakers_sys_causal": (count_speakers(causal_segments, MIN_SPEAKER_S)
                                  if streaming else None),
        "n_speakers_sys_labels": int(len(np.unique(final))),
        "n_speakers_ref": n_spk_ref,
        "n_speakers_ref_all": n_spk_ref_all,
        "peak_rss_mb": peak_rss_mb(),
        "extra": extra,
    }
    data.save_json(stats_path, stats)
    return stats


def run_jobs(jobs, n_workers, deadline=None, log=print, failures=None):
    """Run cluster jobs in worker processes. Stop submitting after ``deadline``.

    ``deadline`` is a ``time.time()`` value or None. Jobs that already run
    at the deadline finish. Returns (results, n_not_started). Each job runs
    in one worker process, so its CPU time is not mixed with other jobs.

    A job that raises an exception is logged and recorded in ``failures``
    (a ``Failures``), and the other jobs continue.
    """
    jobs = list(jobs)
    failures = failures if failures is not None else Failures()
    results, pending, i, stopped, n_done = [], {}, 0, False, 0
    # "spawn" starts clean worker processes: no CUDA or thread-pool state
    # from the notebook process is copied into them.
    with ProcessPoolExecutor(max_workers=n_workers, mp_context=get_context("spawn")) as pool:
        while True:
            while not stopped and i < len(jobs) and len(pending) < 2 * n_workers:
                if deadline is not None and time.time() >= deadline:
                    stopped = True
                    log(f"  time budget reached: {len(jobs) - i} jobs not started")
                    break
                pending[pool.submit(cluster_job, jobs[i])] = jobs[i]
                i += 1
            if not pending:
                break
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for fut in done:
                job = pending.pop(fut)
                try:
                    results.append(fut.result())
                    failures.ok("cluster", cluster_job_id(job))
                except Exception as e:  # one bad job must not stop the run
                    failures.add("cluster", cluster_job_id(job), job["file_id"],
                                 f"{type(e).__name__}: {e}", log)
                n_done += 1
                if n_done % 100 == 0:
                    log(f"  {n_done} / {len(jobs)} jobs done")
    return results, len(jobs) - i


# ---------------------------------------------------------------------------
# Step 3: score one configuration
# ---------------------------------------------------------------------------


def score_config(root, dscore_dir, refs_root, embedding, dataset, split, tag,
                 output, collar, file_ids, max_seconds=None, merge_gap=0.0):
    """Score the RTTMs of one configuration with dscore (cached).

    Files without a system RTTM are listed as missing and left out. Before
    dscore runs, each system RTTM goes through ``repair_rttm``. This repairs
    files that an older version of the code wrote into a cache that a later
    run continues (for example turns of 0.000 s). If dscore fails, the
    ``DscoreError`` goes to the caller.
    """
    out = sys_dir(root, embedding, dataset, split, tag)
    score_path = os.path.join(root, "scores", embedding, split_key(dataset, split), tag,
                              f"{output}_collar{collar}.json")
    rttms, uems = data.reference_files(refs_root, dataset, split)
    sys_paths = {f: os.path.join(out, output, f + ".rttm") for f in file_ids}
    present = sorted(f for f, p in sys_paths.items() if os.path.exists(p))
    missing = sorted(set(file_ids) - set(present))
    cached = data.load_json(score_path)
    if cached is not None and cached["files"] == present:
        return cached
    if not present:
        return None
    for f in present:
        repair_rttm(sys_paths[f], merge_gap)
    uem_lines = []
    for f in present:
        lines = uem_lines_for(f, uems.get(f), max_seconds)
        if lines:
            uem_lines += lines
    per_file, overall = run_dscore(dscore_dir, [rttms[f] for f in present],
                                   [sys_paths[f] for f in present], collar=collar,
                                   uem_lines=uem_lines or None)
    result = {"embedding": embedding, "dataset": dataset, "split": split, "tag": tag,
              "output": output, "collar": collar, "files": present, "missing": missing,
              "overall": overall, "per_file": per_file}
    data.save_json(score_path, result)
    return result


def try_score_config(failures, log, root, dscore_dir, refs_root, embedding, dataset, split, tag,
                     output, collar, file_ids, max_seconds=None, merge_gap=0.0):
    """``score_config``, but a failure is logged and recorded, and None is returned."""
    job_id = score_job_id(embedding, dataset, split, tag, output, collar)
    try:
        sc = score_config(root, dscore_dir, refs_root, embedding, dataset, split, tag,
                          output, collar, file_ids, max_seconds, merge_gap)
    except DscoreError as e:
        failures.add("score", job_id, e.file_id, e.message, log)
        return None
    except Exception as e:  # for example a reference file that cannot be read
        failures.add("score", job_id, None, f"{type(e).__name__}: {e}", log)
        return None
    if sc is not None:
        failures.ok("score", job_id)
    return sc


# ---------------------------------------------------------------------------
# Step 4: label stability of a causal output (E5, docs/framing.md section 8)
# ---------------------------------------------------------------------------


def file_steps(root, embedding, dataset, split, file_id, ref_rttm, max_seconds=None):
    """The streaming steps of one file: times, spans and the reference.

    Returns a dict: ``times`` (one time per kept member, see
    ``vad_select``), ``row`` (the step of each time, None for a base set),
    ``n_steps``, ``span_starts`` / ``span_ends`` (the base hop around each
    time), ``turns`` (reference turns, start, end, speaker) and ``speech_s``
    (oracle speech of the scored part).
    """
    with np.load(emb_path(root, embedding, dataset, split, file_id)) as z:
        d = {k: z[k] for k in z.files if k in ("centers", "member_centers", "member_group",
                                                "hop_s", "base_hop_s")}
    ref = read_rttm(ref_rttm)
    regions = cut_regions(speech_regions(ref), max_seconds)
    if "member_centers" in d:
        members = np.asarray(d["member_centers"], dtype=np.float64)
        group = np.asarray(d["member_group"], dtype=np.int64)
        mkeep = select_in_regions(members, regions)
        keep = np.zeros(len(d["centers"]), dtype=bool)
        keep[group[mkeep]] = True
        times, row, n_steps = members[mkeep], (np.cumsum(keep) - 1)[group[mkeep]], int(keep.sum())
        hop = float(d.get("base_hop_s", 0.4))
    else:
        times = d["centers"][select_in_regions(d["centers"], regions)]
        row, n_steps = None, len(times)
        hop = float(d.get("hop_s", 0.4))
    turns = [(s, s + du, spk) for _, s, du, spk in ref]
    if max_seconds is not None:
        turns = [(a, min(b, max_seconds), spk) for a, b, spk in turns if a < max_seconds]
    return {"times": times, "row": row, "n_steps": n_steps, "span_starts": times - hop / 2,
            "span_ends": times + hop / 2, "turns": turns,
            "speech_s": float(sum(b - a for a, b in regions))}


def causal_stability(sys_rttm, steps):
    """E5 values of one causal RTTM (``score.label_stability``) for the steps of ``file_steps``.

    The emitted label of each step comes from the causal RTTM: each 10 ms
    frame has the label of the nearest embedding time
    (``labels_to_segments``), so the turn at the time of an embedding has
    its label. A derived step takes the label at its first kept member.
    The dominant reference speaker of a step is the one with the most
    speech in the span of the step (the base hop around each base time; for
    a derived step, the spans of all its members).
    """
    sys_turns = [(s, s + d, spk) for _, s, d, spk in read_rttm(sys_rttm)]
    at = labels_at_times(sys_turns, steps["times"])
    names = {name: i for i, name in enumerate(sorted({a for a in at if a is not None}))}
    member_labels = np.array([names.get(a, -1) for a in at], dtype=np.int64)
    if steps["row"] is None:
        labels = member_labels
        dom = dominant_speakers(steps["turns"], steps["span_starts"], steps["span_ends"])
    else:
        labels = np.full(steps["n_steps"], -1, dtype=np.int64)
        first = np.ones(len(steps["row"]), dtype=bool)
        first[1:] = steps["row"][1:] != steps["row"][:-1]
        labels[steps["row"][first]] = member_labels[first]
        dom = dominant_speakers(steps["turns"], steps["span_starts"], steps["span_ends"],
                                groups=steps["row"], n_groups=steps["n_steps"])
    return label_stability(labels, dom, steps["speech_s"])
