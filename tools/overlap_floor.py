"""Overlapped speech and the DER floor of a one-label system, from reference RTTM files.

Usage:
    python3 tools/overlap_floor.py NAME=RTTM_DIR [NAME=RTTM_DIR ...]

For example, with the official references at the pinned commits of
``src/diar/data.py``:

    python3 tools/overlap_floor.py \\
        "VoxConverse test=refs/voxconverse/test" \\
        "AMI test=refs/ami/only_words/rttms/test"

For each directory, the script reads every ``*.rttm`` file and prints:

- the speech time (the time with at least one speaker),
- the overlapped speech: the share of the speech time with two or more
  speakers,
- the DER floor of a system that gives one label to each instant: in a span
  with k > 1 speakers, at least k - 1 speakers are missed. The floor is the
  missed speaker time divided by the total speaker time, at collar 0 and with
  no UEM (the whole reference).

The pipeline of this repository gives one label to each embedding, so this
floor applies to every method in the paper.
"""
import collections
import glob
import os
import sys


def floor(paths):
    """(files, speech hours, overlapped speech %, DER floor %) for the RTTM files in ``paths``."""
    total_ref = missed = overlap = speech = 0.0
    for path in paths:
        events = collections.Counter()
        with open(path) as f:
            for line in f:
                fields = line.split()
                if not fields or fields[0] != "SPEAKER":
                    continue
                start, dur = float(fields[3]), float(fields[4])
                events[round(start, 3)] += 1
                events[round(start + dur, 3)] -= 1
        active, last = 0, None
        for t in sorted(events):
            if last is not None and active > 0:
                dt = t - last
                total_ref += active * dt
                speech += dt
                if active > 1:
                    missed += (active - 1) * dt
                    overlap += dt
            active += events[t]
            last = t
    return len(paths), speech / 3600, 100 * overlap / speech, 100 * missed / total_ref


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        raise SystemExit(__doc__)
    lines = []
    for arg in argv:
        name, _, directory = arg.partition("=")
        paths = sorted(glob.glob(os.path.join(directory, "*.rttm")))
        if not paths:
            raise SystemExit(f"no RTTM files in {directory}")
        n, hours, ovl, flo = floor(paths)
        lines.append(f"{name}: {n} files, {hours:.1f} h of speech, overlapped speech {ovl:.1f}%, "
                     f"DER floor of a one-label system (collar 0, no UEM) {flo:.1f}%")
    print("\n".join(lines))
    return lines


if __name__ == "__main__":
    main()
