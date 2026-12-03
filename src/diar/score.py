"""RTTM input/output, label-to-segment conversion and DER scoring with dscore.

dscore (https://github.com/nryant/dscore, BSD-2-Clause) wraps the NIST
md-eval.pl scorer. We call its ``score.py`` in a subprocess and parse the
per-file table.

Scoring protocols (see the paper plan, section 3.5):
* VoxConverse: collar 0.25 s, overlapped speech scored, no UEM.
* AMI: collar 0.25 s ("Fair") and collar 0 ("Full"), overlapped speech scored,
  with the UEM files of the BUT AMI setup.
"""

import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

import numpy as np

# RTTM times are written with this many decimals (1 ms).
RTTM_DECIMALS = 3
# Shortest turn that the writer keeps. dscore rejects a turn of 0.000 s.
MIN_TURN_S = 0.001


# ---------------------------------------------------------------------------
# RTTM files
# ---------------------------------------------------------------------------


def read_rttm(path):
    """Return a list of (file_id, start, duration, speaker) for SPEAKER lines."""
    segments = []
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 8 and parts[0] == "SPEAKER":
                segments.append((parts[1], float(parts[3]), float(parts[4]), parts[7]))
    return segments


def clean_turns(turns, merge_gap=0.0, decimals=RTTM_DECIMALS, min_dur=MIN_TURN_S):
    """Post-process (start, end, speaker) turns before they go into an RTTM file.

    1. Round start and end to ``decimals`` (the precision that is written).
    2. Drop turns that are shorter than ``min_dur`` after rounding. This
       includes turns of 0 s or less, which dscore rejects.
    3. Merge turns of the same speaker when the gap between them is at most
       ``merge_gap`` seconds. With the default 0.0, only turns that touch or
       overlap merge, so the speech of each speaker does not change. A larger
       value also fills short pauses of one speaker.

    Returns the turns sorted by start time, then end time, then speaker.
    """
    eps = 1e-9
    by_speaker = {}
    for start, end, spk in turns:
        start, end = round(float(start), decimals), round(float(end), decimals)
        if round(end - start, decimals) < min_dur - eps:
            continue
        by_speaker.setdefault(spk, []).append([start, end])
    out = []
    for spk, items in by_speaker.items():
        items.sort()
        merged = [items[0]]
        for start, end in items[1:]:
            if start - merged[-1][1] <= merge_gap + eps:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        out += [(a, b, spk) for a, b in merged]
    out.sort(key=lambda t: (t[0], t[1], str(t[2])))
    return out


def format_rttm(file_id, turns, decimals=RTTM_DECIMALS):
    """RTTM text for (start, end, speaker) turns that ``clean_turns`` returned."""
    lines = []
    for start, end, spk in turns:
        dur = round(end - start, decimals)
        lines.append(f"SPEAKER {file_id} 1 {start:.{decimals}f} {dur:.{decimals}f} "
                     f"<NA> <NA> {spk} <NA> <NA>\n")
    return "".join(lines)


def _write_text(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def write_rttm(path, file_id, segments, merge_gap=0.0):
    """Write (start, end, label) segments as an RTTM file (speaker name "spk<label>").

    The segments go through ``clean_turns`` first: no turn is shorter than
    1 ms, and touching turns of one speaker are one turn.
    """
    turns = clean_turns([(a, b, f"spk{label}") for a, b, label in segments], merge_gap)
    _write_text(path, format_rttm(file_id, turns))


def repair_rttm(path, merge_gap=0.0):
    """Apply ``clean_turns`` to an RTTM file that is already on disk.

    System RTTMs that an older version of the code wrote can contain turns of
    0.000 s, and dscore rejects the whole file. The file is written again only
    if something changes. Returns True if the file changed.
    """
    by_file = {}
    for fid, start, dur, spk in read_rttm(path):
        by_file.setdefault(fid, []).append((start, start + dur, spk))
    with open(path) as f:
        old = f.read()
    new = "".join(format_rttm(fid, clean_turns(turns, merge_gap))
                  for fid, turns in by_file.items())
    if new == old:
        return False
    _write_text(path, new)
    return True


def merge_intervals(intervals):
    """Union of (start, end) intervals, sorted."""
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(a, b) for a, b in merged]


def speech_regions(rttm_segments):
    """Oracle VAD: the union of all reference speaker turns.

    The ends are rounded to 1 microsecond. Without this, float error in
    ``start + duration`` (for example 27.119999999999997) leaves a gap of
    almost zero between two turns that touch, and the region splits in two.
    """
    return merge_intervals([(round(s, 6), round(s + d, 6)) for _, s, d, _ in rttm_segments])


def reference_stats(rttm_segments):
    """Number of speakers, total speech (union) and the end of the last turn."""
    regions = speech_regions(rttm_segments)
    return {
        "n_speakers": len({spk for *_, spk in rttm_segments}),
        "speech_s": float(sum(b - a for a, b in regions)),
        "last_end_s": float(max((b for _, b in regions), default=0.0)),
    }


# ---------------------------------------------------------------------------
# Labels -> segments
# ---------------------------------------------------------------------------


# A speaker counts for the speaker-count metric only with at least this much
# speech (in seconds) in the scored part of the file. Without the minimum, one
# stray embedding (0.4 s) in its own cluster made a file "wrong", and a
# reference speaker who says one word counted as much as the main speaker.
MIN_SPEAKER_S = 2.0


def speaker_speech(turns):
    """{speaker: speech seconds} for (start, end, speaker) turns."""
    out = {}
    for a, b, spk in turns:
        out[spk] = out.get(spk, 0.0) + max(0.0, b - a)
    return out


def count_speakers(turns, min_speech_s=MIN_SPEAKER_S, max_seconds=None):
    """Number of speakers with at least ``min_speech_s`` of speech.

    ``turns``: (start, end, speaker). ``max_seconds``: count only speech
    before this time (QUICK mode), None = all.
    """
    if max_seconds is not None:
        turns = [(a, min(b, max_seconds), spk) for a, b, spk in turns if a < max_seconds]
    return sum(1 for v in speaker_speech(turns).values() if v >= min_speech_s - 1e-9)


def select_in_regions(times, regions):
    """Boolean mask: which time points fall inside one of the regions."""
    times = np.asarray(times)
    mask = np.zeros(len(times), dtype=bool)
    for a, b in regions:
        mask |= (times >= a) & (times < b)
    return mask


def labels_to_segments(centers, labels, regions, step=0.01, min_frame=MIN_TURN_S):
    """Turn per-embedding labels into speaker segments inside the speech regions.

    Every 10 ms frame inside a speech region gets the label of the embedding
    whose window centre is nearest in time. Adjacent frames with the same
    label merge into one segment. So the output covers all oracle speech,
    and each embedding labels about one hop (0.4 s) around its centre.

    Frame count: ``(b - a) / step`` can be a little more than an integer
    because of float error (for example 26.200000000000003 / 0.01). A plain
    ``ceil`` then adds a last frame of almost 0 s, and if the label changes
    on that frame the result is a turn of 0.000 s, which dscore rejects. So
    the count has a small tolerance, and a last partial frame shorter than
    ``min_frame`` joins the frame before it. The last segment of a region
    always ends at the region end.
    """
    centers = np.asarray(centers, dtype=np.float64)
    labels = np.asarray(labels)
    if len(centers) == 0:
        return []
    order = np.argsort(centers)
    centers, labels = centers[order], labels[order]
    segments = []
    for a, b in regions:
        length = b - a
        n = int(np.ceil(length / step - 1e-6))
        if n <= 0:
            continue
        if n > 1 and length - (n - 1) * step < min_frame:
            n -= 1
        t = a + (np.arange(n) + 0.5) * step          # frame centres
        right = np.clip(np.searchsorted(centers, t), 0, len(centers) - 1)
        left = np.clip(right - 1, 0, len(centers) - 1)
        nearest = np.where(np.abs(centers[left] - t) <= np.abs(centers[right] - t), left, right)
        frame_labels = labels[nearest]
        change = np.flatnonzero(np.diff(frame_labels)) + 1
        bounds = np.concatenate([[0], change, [n]])
        for i0, i1 in zip(bounds[:-1], bounds[1:]):
            end = b if i1 == n else a + i1 * step
            segments.append((a + i0 * step, end, int(frame_labels[i0])))
    return segments


# ---------------------------------------------------------------------------
# Label stability (E5 of the v3 experiments, docs/framing.md section 8)
# ---------------------------------------------------------------------------


def _speech_before(starts, ends, t):
    """Seconds of the sorted, disjoint intervals (starts, ends) before each time in ``t``."""
    t = np.asarray(t, dtype=np.float64)
    if len(starts) == 0:
        return np.zeros(len(t))
    lengths = ends - starts
    cum = np.concatenate([[0.0], np.cumsum(lengths)])
    i = np.searchsorted(starts, t, side="right") - 1      # the last interval that starts <= t
    j = np.maximum(i, 0)
    part = np.clip(t - starts[j], 0.0, lengths[j])
    return np.where(i >= 0, cum[j] + part, 0.0)


def speech_in_spans(turns, span_starts, span_ends):
    """Reference speech of each speaker in each span.

    ``turns``: (start, end, speaker). Returns (an array (n_spans,
    n_speakers) of seconds, the sorted speaker names).
    """
    speakers = sorted({spk for _, _, spk in turns})
    out = np.zeros((len(span_starts), len(speakers)))
    for j, spk in enumerate(speakers):
        iv = merge_intervals([(a, b) for a, b, x in turns if x == spk and b > a])
        a = np.array([x for x, _ in iv], dtype=np.float64)
        b = np.array([y for _, y in iv], dtype=np.float64)
        out[:, j] = _speech_before(a, b, span_ends) - _speech_before(a, b, span_starts)
    return out, speakers


def dominant_speakers(turns, span_starts, span_ends, groups=None, n_groups=None):
    """Index of the reference speaker with the most speech in each span (-1: no speech).

    With ``groups`` (one group index per span), the speech of the spans of
    one group is added first, and the result has one value per group. Ties
    go to the first speaker in sorted order.
    """
    speech, _ = speech_in_spans(turns, span_starts, span_ends)
    if groups is not None:
        total = np.zeros((int(n_groups), speech.shape[1]))
        np.add.at(total, np.asarray(groups, dtype=np.int64), speech)
        speech = total
    if speech.shape[1] == 0:
        return np.full(speech.shape[0], -1, dtype=np.int64)
    best = np.argmax(speech, axis=1)
    return np.where(speech.max(axis=1) > 0.0, best, -1).astype(np.int64)


def label_stability(labels, dominant, speech_s):
    """E5: label changes of one causal output per minute of speech, and the spurious ones.

    ``labels``: the emitted label of each embedding (time order).
    ``dominant``: the dominant reference speaker of each embedding (-1 for
    none, see ``dominant_speakers``). A change is a pair of consecutive
    embeddings with different emitted labels. A change is spurious if the
    two embeddings have the same dominant reference speaker. ``speech_s``:
    the oracle speech of the scored part of the file, in seconds.
    """
    labels = np.asarray(labels)
    dominant = np.asarray(dominant, dtype=np.int64)
    changes = labels[1:] != labels[:-1]
    same_ref = (dominant[1:] == dominant[:-1]) & (dominant[1:] >= 0)
    n_changes = int(np.sum(changes))
    n_spurious = int(np.sum(changes & same_ref))
    minutes = float(speech_s) / 60.0
    return {"n_label_changes": n_changes, "n_spurious_changes": n_spurious,
            "speech_min": minutes,
            "label_changes_per_min": n_changes / minutes if minutes > 0 else None,
            "spurious_changes_per_min": n_spurious / minutes if minutes > 0 else None}


def labels_at_times(turns, times):
    """The speaker of the turn that contains each time, from (start, end, speaker) turns.

    A time in no turn gets the speaker of the nearest turn. With the turns
    of a system RTTM (``labels_to_segments``), the time of an embedding gets
    the label of that embedding, because each 10 ms frame has the label of
    the nearest embedding time. Returns a list of speaker names.
    """
    if not turns:
        return [None] * len(times)
    turns = sorted(turns)
    starts = np.array([a for a, _, _ in turns])
    ends = np.array([b for _, b, _ in turns])
    out = []
    for t in np.asarray(times, dtype=np.float64):
        i = int(np.searchsorted(starts, t, side="right")) - 1
        if i >= 0 and t < ends[i]:
            out.append(turns[i][2])
            continue
        cands = [j for j in (i, i + 1) if 0 <= j < len(turns)]
        dist = [max(starts[j] - t, t - ends[j], 0.0) for j in cands]
        out.append(turns[cands[int(np.argmin(dist))]][2])
    return out


# ---------------------------------------------------------------------------
# dscore
# ---------------------------------------------------------------------------


class DscoreError(RuntimeError):
    """dscore stopped with an error.

    ``file_id`` is the file that dscore named in its error message (for
    example the RTTM with a turn of 0 s), or None. ``message`` is the short
    form of the error for logs and ``failures.csv``.
    """

    def __init__(self, stderr):
        self.stderr = stderr or ""
        errors = [line.strip() for line in self.stderr.splitlines() if "ERROR" in line]
        self.message = " | ".join(errors) if errors else self.stderr.strip()[-500:]
        m = re.search(r"Invalid RTTM file: (\S+?\.rttm)", self.stderr)
        self.file_id = os.path.basename(m.group(1))[:-len(".rttm")] if m else None
        super().__init__(f"dscore failed:\n{self.stderr[-2000:]}")


def parse_dscore_table(text):
    """Parse the tab-separated table of ``score.py --table_fmt tsv``.

    Returns {file_id: {"DER": ..., "JER": ...}} with the key "*** OVERALL ***"
    for the overall row.
    """
    rows = {}
    header = None
    for line in text.splitlines():
        cols = [c.strip() for c in line.split("\t")]
        if len(cols) < 3:
            continue
        if cols[0] == "File":
            header = cols
            continue
        if header is None:
            continue
        rows[cols[0]] = {h: float(v) for h, v in zip(header[1:], cols[1:])}
    return rows


# dscore starts the NIST scorer as a program: ``subprocess.check_output([MDEVAL_BIN, ...])``
# in scorelib/metrics.py, with MDEVAL_BIN = scorelib/md-eval-22.pl. That needs the
# executable bit. Kaggle inputs do not keep it, so a dscore copy that cell 4 restores from
# an earlier output fails with "PermissionError: [Errno 13]" on every call (full-v2,
# version 8). This launcher runs dscore's score.py and starts each ".pl" program as
# "perl <script>", so the executable bit does not matter. dscore's files do not change.
# Arguments: dscore directory, score.py path, then the arguments of score.py.
DSCORE_LAUNCHER = r"""
import runpy
import subprocess
import sys

dscore_dir, script = sys.argv[1], sys.argv[2]
_check_output = subprocess.check_output


def check_output(cmd, *args, **kwargs):
    if isinstance(cmd, (list, tuple)) and cmd and str(cmd[0]).endswith(".pl"):
        cmd = ["perl", *cmd]
    return _check_output(cmd, *args, **kwargs)


subprocess.check_output = check_output
sys.path.insert(0, dscore_dir)
sys.argv = [script] + sys.argv[3:]
runpy.run_path(script, run_name="__main__")
"""

# Files of dscore that must exist (relative to the dscore directory).
DSCORE_FILES = ("score.py", os.path.join("scorelib", "metrics.py"),
                os.path.join("scorelib", "md-eval-22.pl"))


def is_script(path):
    """True for files that are programs: ``*.pl``, ``*.sh``, or a first line with "#!"."""
    if path.endswith((".pl", ".sh")):
        return True
    try:
        with open(path, "rb") as f:
            return f.read(2) == b"#!"
    except OSError:
        return False


def make_scripts_executable(root):
    """``chmod 0o755`` every program under ``root`` (see ``is_script``).

    Kaggle inputs do not keep the executable bit. Returns the list of files
    whose mode changed.
    """
    changed = []
    for path, _, files in os.walk(root):
        for name in files:
            p = os.path.join(path, name)
            if os.path.islink(p) or not is_script(p):
                continue
            if stat.S_IMODE(os.stat(p).st_mode) != 0o755:
                os.chmod(p, 0o755)
                changed.append(p)
    return sorted(changed)


def dscore_problems(dscore_dir):
    """What is wrong with a dscore installation: a list of texts (empty: no problem).

    Checks that the files exist, that ``perl`` is on the PATH, and that every
    program under ``dscore_dir`` has the executable bit. ``run_dscore`` does
    not need the bit (it starts the scorer with ``perl``), but a missing bit
    shows that ``make_scripts_executable`` did not run after a cache restore.
    """
    problems = [f"missing file {os.path.join(dscore_dir, f)}" for f in DSCORE_FILES
                if not os.path.isfile(os.path.join(dscore_dir, f))]
    if shutil.which("perl") is None:
        problems.append("perl is not on the PATH (md-eval-22.pl is a Perl script)")
    if os.path.isdir(dscore_dir):
        for path, _, files in os.walk(dscore_dir):
            for name in sorted(files):
                p = os.path.join(path, name)
                if is_script(p) and not os.access(p, os.X_OK):
                    problems.append(f"no executable bit: {p} "
                                    f"(mode {oct(stat.S_IMODE(os.stat(p).st_mode))})")
    return problems


def run_dscore(dscore_dir, ref_paths, sys_paths, collar=0.25, uem_lines=None,
               ignore_overlaps=False):
    """Score system RTTMs against reference RTTMs with dscore.

    ``uem_lines``: optional list of UEM lines ("<file> 1 <start> <end>"),
    one or more per file. Without a UEM, dscore takes the scoring region
    from the extent of the reference and system turns (the VoxSRC practice
    for VoxConverse). Returns (per_file, overall); per_file maps file IDs to
    {"DER", "JER", ...} in percent. dscore runs through ``DSCORE_LAUNCHER``,
    so md-eval-22.pl needs no executable bit.
    """
    with tempfile.TemporaryDirectory() as tmp:
        ref_list = os.path.join(tmp, "ref.scp")
        sys_list = os.path.join(tmp, "sys.scp")
        with open(ref_list, "w") as f:
            f.write("\n".join(ref_paths) + "\n")
        with open(sys_list, "w") as f:
            f.write("\n".join(sys_paths) + "\n")
        cmd = [sys.executable, "-c", DSCORE_LAUNCHER, os.path.abspath(dscore_dir),
               os.path.join(os.path.abspath(dscore_dir), "score.py"),
               "-R", ref_list, "-S", sys_list, "--collar", str(collar),
               "--table_fmt", "tsv"]
        if ignore_overlaps:
            cmd.append("--ignore_overlaps")
        if uem_lines:
            uem = os.path.join(tmp, "all.uem")
            with open(uem, "w") as f:
                f.write("\n".join(uem_lines) + "\n")
            cmd += ["-u", uem]
        proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise DscoreError(proc.stderr)
    rows = parse_dscore_table(proc.stdout)
    overall = rows.pop("*** OVERALL ***", None)
    if overall is None:
        raise RuntimeError(f"could not parse dscore output:\n{proc.stdout[-2000:]}")
    return rows, overall


def uem_lines_for(file_id, uem_path=None, max_seconds=None):
    """UEM lines for one file: the official UEM (if any), cut at ``max_seconds``.

    Returns None if there is neither a UEM file nor a time limit.
    """
    if uem_path is None and max_seconds is None:
        return None
    if uem_path is None:
        return [f"{file_id} 1 0.000 {max_seconds:.3f}"]
    lines = []
    with open(uem_path) as f:
        for line in f:
            parts = line.split()
            if len(parts) < 4:
                continue
            start, end = float(parts[2]), float(parts[3])
            if max_seconds is not None:
                end = min(end, max_seconds)
            if end > start:
                lines.append(f"{parts[0]} {parts[1]} {start:.3f} {end:.3f}")
    return lines
