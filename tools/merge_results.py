"""Merge the results of one method from a second run into the results of a first run.

Usage:
    python3 tools/merge_results.py BASE EXTRA --out OUT [--methods P3]
        [--embeddings resemblyzer_h4 ecapa_h4 ...]

BASE and EXTRA are ``results/`` directories (or ``results.zip`` files) of
two Kaggle runs. The script writes ``OUT/results.json`` and
``OUT/per_file.csv``. Then run ``tools/analyze_results.py OUT``.

The script takes every row of the given methods (default: P3) from EXTRA,
and every other row from BASE. It stops with an error if the two runs do not
have the same dev selections of B1, B3 and B4 for each embedding and dataset.
It also stops if the ``_up<hash>`` of the merged tags does not match the hash
of the gated methods in BASE. Thus the merged methods ran on the same
upstream settings as the methods in BASE.

Use case: Kaggle attached the cache of full-v1 (version 6) instead of the
cache of full-v2 (version 9) as the input of full-v2b. So full-v2b has P3,
and full-v2 has B4, P1 and P2.

``--embeddings`` (the v3 run, docs/framing.md section 8): also take every
row of these embedding sets from EXTRA, with their dev selections. These
sets (for example ``ecapa_h4``) are not in BASE, so the upstream checks
apply only to the cells that exist in both runs. For the v3 run:

    python3 tools/merge_results.py kaggle/runs/full-v2-merged/results \
        kaggle/runs/v3/results --out kaggle/runs/v3-merged/results \
        --methods P4 P5 --embeddings resemblyzer_h4 ecapa_h4 resemblyzer_h8 ecapa_h8

Columns of per_file.csv that only EXTRA has (the E5 label stability) are
added. A BASE row gets their values from the EXTRA row of the same
configuration, output, collar and file, if EXTRA has one (the same tag
gives the same labels), else they stay empty.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import zipfile

UPSTREAM = ("B1", "B3", "B4")
UP_HASH = re.compile(r"_up([0-9a-f]+)$")


def load(path):
    """Return (results, per_file rows, per_file header) of a results directory or zip."""
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            def member(name):
                hits = [n for n in z.namelist() if n.endswith("/" + name) or n == name]
                if len(hits) != 1:
                    raise SystemExit(f"{path}: expected one {name}, found {hits}")
                return z.read(hits[0]).decode("utf-8")
            results_text, per_file_text = member("results.json"), member("per_file.csv")
    else:
        with open(os.path.join(path, "results.json")) as f:
            results_text = f.read()
        with open(os.path.join(path, "per_file.csv"), newline="") as f:
            per_file_text = f.read()
    reader = csv.DictReader(io.StringIO(per_file_text))
    rows = list(reader)
    return json.loads(results_text), rows, reader.fieldnames


def expected_stamp(selection, emb, ds, method):
    """The ``_up`` hash that ``method`` must have under the dev selection ``selection``."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
    from diar.experiment import upstream_stamp
    return upstream_stamp(selection[emb][ds], method)


def check_same_upstream(base, extra, base_rows, extra_rows, methods, embeddings=()):
    """Stop if the B1, B3, B4 selections differ, or if a merged tag has a wrong ``_up`` hash.

    Only the cells that exist in both runs are checked. The cells of
    ``embeddings`` come from EXTRA as a whole.
    """
    problems = []
    for emb, by_ds in (extra.get("selection") or {}).items():
        if emb in embeddings:
            continue
        for ds, chosen in by_ds.items():
            if ds not in (base.get("selection") or {}).get(emb, {}):
                continue
            other = (base.get("selection") or {}).get(emb, {}).get(ds, {})
            for m in UPSTREAM:
                a, b = (other.get(m) or {}).get("tag"), (chosen.get(m) or {}).get("tag")
                if a != b:
                    problems.append(f"{emb}/{ds} {m}: BASE {a} against EXTRA {b}")
    if not problems:
        seen = set()
        for r in extra_rows:
            key = (r["embedding"], r["dataset"], r["method"], r["tag"])
            if r["method"] not in methods or key in seen or r["embedding"] in embeddings:
                continue
            seen.add(key)
            m = UP_HASH.search(r["tag"])
            want = expected_stamp(base["selection"], r["embedding"], r["dataset"], r["method"])
            if not m or m.group(1) != want:
                problems.append(f"{r['embedding']}/{r['dataset']} {r['tag']}: upstream hash "
                                f"of BASE is {want}")
    if problems:
        raise SystemExit("the runs do not have the same upstream settings:\n  " +
                         "\n  ".join(problems))


def mentions(row, methods, embeddings=()):
    """True if a failure row (or a warning) belongs to one of ``methods`` or ``embeddings``."""
    text = row.get("job_id", "") + " " + row.get("error", "")
    return (any(f"/{m}-selection" in text or f"/{m}_" in text or text.startswith(f"{m}_")
                for m in methods)
            or any(text.startswith(f"{e}/") or f"({e})" in text for e in embeddings))


def merge_selections(base, extra, methods, embeddings):
    """The dev selections of the merged results (``selection`` and ``<method>_selection``)."""
    out = {}
    keys = sorted(k for k in set(base) | set(extra) if k == "selection" or k.endswith("_selection"))
    for key in keys:
        b, e = base.get(key) or {}, extra.get(key) or {}
        if key == "selection":
            merged = {emb: {ds: dict(cell) for ds, cell in by_ds.items()}
                      for emb, by_ds in b.items()}
            for emb, by_ds in e.items():
                if emb in embeddings:
                    continue
                for ds, cell in by_ds.items():   # for example the P5 period of a hop-1 cell
                    for m in methods:
                        if m in cell and ds in merged.get(emb, {}):
                            merged[emb][ds][m] = cell[m]
        elif key[:-len("_selection")].upper() in methods:
            merged = dict(e)
        else:
            merged = dict(b)
        for emb in embeddings:
            if emb in e:
                merged[emb] = e[emb]
        out[key] = merged
    return out


def merge(base, extra, base_rows, extra_rows, methods, embeddings=()):
    check_same_upstream(base, extra, base_rows, extra_rows, methods, embeddings)

    def take(r):
        return r.get("method") in methods or r.get("embedding") in embeddings

    if not any(take(r) for r in extra_rows):
        raise SystemExit(f"EXTRA has no per-file rows of {', '.join(methods + embeddings)}")
    missing = [e for e in embeddings if not any(r["embedding"] == e for r in extra_rows)]
    if missing:
        raise SystemExit(f"EXTRA has no per-file rows of the embedding sets {', '.join(missing)}")
    out = dict(base)
    out["configs"] = ([c for c in base["configs"] if not take(c)] +
                      [c for c in extra["configs"] if take(c)])
    out["streaming_comparison"] = (
        [c for c in base.get("streaming_comparison", []) if not take(c)] +
        [c for c in extra.get("streaming_comparison", []) if take(c)])
    out.update(merge_selections(base, extra, methods, embeddings))
    out["failed"] = ([r for r in base.get("failed", []) if not mentions(r, methods, embeddings)]
                     + [r for r in extra.get("failed", []) if mentions(r, methods, embeddings)])
    out["grid_warnings"] = (
        [w for w in base.get("grid_warnings", [])
         if not mentions({"job_id": str(w)}, methods, embeddings)] +
        [w for w in extra.get("grid_warnings", [])
         if mentions({"job_id": str(w)}, methods, embeddings)])
    out["merged"] = {"methods": list(methods), "embeddings": list(embeddings),
                     "base_created_utc": base.get("created_utc"),
                     "extra_created_utc": extra.get("created_utc"),
                     "extra_environment": extra.get("environment"),
                     "extra_settings": extra.get("settings"),
                     "note": ("Rows of these methods and embedding sets come from EXTRA. CPU "
                              "times of EXTRA come "
                              "from another Kaggle session (see extra_environment.cpu_model). "
                              "The settings of these methods (for example p3_margins) are in "
                              "extra_settings, not in settings.")}
    rows = ([r for r in base_rows if not take(r)] + [r for r in extra_rows if take(r)])
    return out, rows


ROW_KEY = ("embedding", "dataset", "split", "tag", "output", "collar", "file_id")


def fill_new_columns(rows, extra_rows, new_columns):
    """Give rows without ``new_columns`` the values of the EXTRA row with the same key."""
    if not new_columns:
        return 0
    index = {tuple(r.get(k) for k in ROW_KEY): r for r in extra_rows}
    n = 0
    for r in rows:
        if all(c in r for c in new_columns):
            continue
        other = index.get(tuple(r.get(k) for k in ROW_KEY))
        for c in new_columns:
            r[c] = other.get(c, "") if other else ""
        n += other is not None
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("base")
    ap.add_argument("extra")
    ap.add_argument("--out", required=True)
    ap.add_argument("--methods", nargs="+", default=["P3"])
    ap.add_argument("--embeddings", nargs="+", default=[],
                    help="also take every row of these embedding sets from EXTRA")
    a = ap.parse_args(argv)
    base, base_rows, header = load(a.base)
    extra, extra_rows, extra_header = load(a.extra)
    lost = [c for c in header if c not in extra_header]
    if lost:
        raise SystemExit(f"per_file.csv of EXTRA has no column {', '.join(lost)}:\n  "
                         f"{header}\n  {extra_header}")
    new_columns = [c for c in extra_header if c not in header]
    out, rows = merge(base, extra, base_rows, extra_rows, tuple(a.methods),
                      tuple(a.embeddings))
    filled = fill_new_columns(rows, extra_rows, new_columns)
    header = header + new_columns
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "results.json"), "w") as f:
        json.dump(out, f, indent=1)
    with open(os.path.join(a.out, "per_file.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {a.out}: {len(rows)} per-file rows, {len(out['configs'])} configurations; "
          f"{', '.join(list(a.methods) + list(a.embeddings))} from {a.extra}"
          + (f"; new columns {', '.join(new_columns)} ({filled} BASE rows filled from EXTRA)"
             if new_columns else ""))


if __name__ == "__main__":
    sys.exit(main())
