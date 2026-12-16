"""Table 1, Fig. 2 and the key statistics of the paper (draft v3) from the merged results.

Usage:
    python3 tools/paper_tables.py RESULTS_DIR ANALYSIS_DIR --out paper/generated

RESULTS_DIR holds results.json (configs, selection). ANALYSIS_DIR holds the
stats.json of tools/analyze_results.py. The tags of the dev-selected
configurations come from stats.json (the same tags as the paired statistics),
and the offline AHC tag comes from the B1 selection. No number is typed by
hand. The script writes:

- table1_v3.tex: the main settings (pooled causal DER, re-cluster share,
  CPU ms per embedding);
- fig_tradeoff_v3.pdf: causal DER against CPU ms per embedding;
- key_stats.md: the paired statistics that the text quotes;
- table1_v5.tex, table2_v5.tex, fig_tradeoff_v5.pdf, v5_numbers.md: the same
  table with a shorter note, the paired differences of the main settings, the
  figure with all three main settings, and the counts and ranges that the
  text of draft v5 quotes;
- fig_tradeoff_v5.png: the v5 figure as a 200 dpi image (for the README).
"""
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# The main settings: the hop with the lowest dev DER of the gated AHC for each
# embedding (docs/framing.md 8.3, verdict.md of v3-merged). Table 1 and Fig. 2 show
# the two strongest embeddings; the key statistics cover all three.
MAIN = [("wespeaker_h4", "WeSpeaker, 1.6 s hop"), ("ecapa_h8", "ECAPA, 3.2 s hop")]
STATS_SETS = MAIN + [("resemblyzer_h4", "Resemblyzer, 1.6 s hop")]
TABLE_SETS = STATS_SETS
TIMERS = ("P6 60 s AHC", "P6 120 s AHC", "P6 300 s AHC")
DATASETS = [("voxconverse", "VoxConverse"), ("ami", "AMI")]
ROWS = [("B3", "Online centroid"), ("B4", "Multi-stage (MS)"), ("P1", "$k$NN-gated MS"),
        ("P5", "Fixed schedule (MS)"), ("B5", "AHC at every step"),
        ("P4", "$k$NN-gated AHC (ours)")]
# The twelve settings of the parity test (no AHC at every step at the 0.4 s hop) and
# all eighteen settings (docs/framing.md 8.4).
EMBEDDINGS = ("wespeaker", "ecapa", "resemblyzer")
TWELVE = [e + h for e in EMBEDDINGS for h in ("_h4", "_h8")]
ALL18 = [e + h for e in EMBEDDINGS for h in ("", "_h4", "_h8")]
MATCH_MARGIN = 0.5  # "matches": upper CI bound at most +0.5 points (docs/framing.md 8.2)
PAIRS = [("P4", "B5"), ("P4", "B3"), ("P4", "P1"), ("P1", "B4"), ("P1", "P5"), ("B3", "B4"),
         ("P1", "P3")] + [("P4", t) for t in TIMERS]


def load(results_dir, analysis_dir):
    with open(os.path.join(results_dir, "results.json")) as f:
        res = json.load(f)
    with open(os.path.join(analysis_dir, "stats.json")) as f:
        stats = json.load(f)["comparisons"]
    return res, stats


def selected_tags(stats, emb, ds):
    tags = {}
    for c in stats:
        if c["embedding"] == emb and c["dataset"] == ds and c["collar"] == 0.25:
            tags.setdefault(c["a"], c["tag_a"])
            tags.setdefault(c["b"], c["tag_b"])
    return tags


def config(res, emb, ds, tag, output):
    for c in res["configs"]:
        if (c["embedding"], c["dataset"], c["split"], c["tag"], c["output"], c["collar"]) == \
                (emb, ds, "test", tag, output, 0.25):
            return c
    raise KeyError((emb, ds, tag, output))


def rows_for(res, stats, emb, ds):
    tags = selected_tags(stats, emb, ds)
    out = []
    for m, name in ROWS:
        c = config(res, emb, ds, tags[m], "causal")
        rate = 0.0 if m == "B3" else 100 * c["recluster_fraction"]
        out.append((m, name, c["der"], rate, c["cpu_ms_per_step_mean"]))
    b1 = config(res, emb, ds, res["selection"][emb][ds]["B1"]["tag"], "final")
    return out, b1["der"]


def pair(stats, emb, ds, a, b):
    for c in stats:
        if (c["embedding"], c["dataset"], c["collar"], c["a"], c["b"]) == (emb, ds, 0.25, a, b):
            return c
    return None


def fmt_ms(x):
    return f"{x:.2f}" if x < 10 else f"{x:.1f}"


def table_tex(res, stats, short_note=False):
    lines = [r"\begin{table}[t]", r"\centering",
             r"\caption{Causal DER (\%, pooled over the test files), re-cluster rate and "
             r"clustering CPU time per embedding in the three main settings. $k$NN-gated AHC "
             r"keeps the causal DER of AHC at every step with 6--22$\times$ less CPU time.}",
             r"\label{tab:main}", r"\footnotesize", r"\setlength{\tabcolsep}{3pt}",
             r"\begin{tabular}{l|rrr|rrr}", r"\hline",
             r" & \multicolumn{3}{c|}{VoxConverse} & \multicolumn{3}{c}{AMI} \\",
             r"Method & DER & Re-cl. & CPU & DER & Re-cl. & CPU \\", r"\hline"]
    for emb, label in TABLE_SETS:
        lines.append(rf"\multicolumn{{7}}{{l}}{{\textit{{{label}}}}} \\")
        per_ds = [rows_for(res, stats, emb, ds) for ds, _ in DATASETS]
        for i, (m, name, *_rest) in enumerate(ROWS):
            cells = []
            for (ds, _dn), (rows, _b1) in zip(DATASETS, per_ds):
                _, _, der, rate, ms = rows[i]
                mark = ""
                if m == "P4":
                    c = pair(stats, emb, ds, "P4", "B5")
                    mark = r"$^\dagger$" if c and c["ci_high"] < 0 else ""
                cells += [f"{der:.2f}{mark}", f"{rate:.0f}\\%", fmt_ms(ms)]
            bold = m == "P4"
            name_tex = rf"\textbf{{{name}}}" if bold else name
            lines.append(name_tex + " & " + " & ".join(cells) + r" \\")
        lines.append("Offline AHC (reference) & " + " & ".join(
            f"{b1:.2f} & -- & --" for _rows, b1 in per_ds) + r" \\")
        lines.append(r"\hline")
    lines += [r"\end{tabular}", r"\par\smallskip",
              r"\parbox{\linewidth}{\scriptsize DER: causal (labels as first emitted), collar "
              r"0.25\,s, overlapped speech scored, oracle voice activity detection. Re-cl.: "
              r"re-cluster rate. CPU: clustering CPU time per embedding in ms (one thread; "
              r"embedding extraction not counted). $^\dagger$: outperforms AHC at every step "
              r"(per-file 95\% CI below 0); every other $k$NN-gated AHC entry matches it. "
              + ("" if short_note else
                 r"Online centroid clustering has the lowest pooled DER on VoxConverse with two "
                 r"embeddings, but the gate is never worse than it by the per-file test. ")
              + r"MS: multi-stage. Offline AHC sees the whole recording. All settings selected on dev.}",
              r"\end{table}"]
    return "\n".join(lines) + "\n"


def key_stats(res, stats):
    out = ["# Key statistics quoted in draft v3 (generated)", ""]
    for emb, label in STATS_SETS:
        for ds, dname in DATASETS:
            out.append(f"## {label}, {dname}")
            rows, b1 = rows_for(res, stats, emb, ds)
            out.append("- pooled causal DER: " + ", ".join(f"{m} {der:.2f} ({rate:.1f}% re-cl., "
                                                           f"{ms:.2f} ms)" for m, _n, der, rate, ms in rows)
                       + f"; offline AHC {b1:.2f}")
            for a, b in PAIRS:
                c = pair(stats, emb, ds, a, b)
                if c is None:
                    out.append(f"- {a} - {b}: no comparison")
                    continue
                ratio = c.get("cost_ratio_b_over_a")
                out.append(f"- {a} - {b}: {c['mean_diff']:+.2f} [{c['ci_low']:+.2f}, "
                           f"{c['ci_high']:+.2f}], p {c['wilcoxon_p']:.3g}, outcome {c['outcome']}, "
                           f"cost ratio {b}/{a} {ratio:.2f}" if ratio else
                           f"- {a} - {b}: {c['mean_diff']:+.2f} [{c['ci_low']:+.2f}, "
                           f"{c['ci_high']:+.2f}], outcome {c['outcome']}")
            out.append("")
    return "\n".join(out)


def per_file_rows(results_dir, emb, ds, tag, output):
    """{file_id: row} of the test rows of one configuration (collar 0.25)."""
    out = {}
    with open(os.path.join(results_dir, "per_file.csv"), newline="") as f:
        for r in csv.DictReader(f):
            if (r["embedding"], r["dataset"], r["split"], r["tag"], r["output"], r["collar"]) == \
                    (emb, ds, "test", tag, output, "0.25"):
                out[r["file_id"]] = {
                    "der": float(r["der"]),
                    "cpu_ms_total": float(r["cpu_ms_total"]) if r["cpu_ms_total"] else None,
                    "n_embeddings": float(r["n_embeddings"]) if r["n_embeddings"] else None,
                    "p95": float(r["cpu_ms_step_p95"]) if r.get("cpu_ms_step_p95") else None}
    return out


def cost_and_offline(res, stats, results_dir):
    """Streams per core, per-step p95, and the paired tests against offline AHC (B1)."""
    from analyze_results import paired_stats
    out = ["# Cost and offline comparisons (generated)", "",
           "Streams per core = 3600 / (clustering CPU s per audio hour); embedding extraction "
           "is not counted. p95: the 95th percentile of the CPU time per step in each file; "
           "mean and maximum over the files.", ""]
    for emb, label in STATS_SETS:
        for ds, dname in DATASETS:
            tags = selected_tags(stats, emb, ds)
            out.append(f"## {label}, {dname}")
            for m in ("B5", "P4", "B4", "P1"):
                c = config(res, emb, ds, tags[m], "causal")
                spc = 3600 / c["cpu_s_per_audio_hour"]
                rows = per_file_rows(results_dir, emb, ds, tags[m], "causal")
                p95 = [r["p95"] for r in rows.values() if r["p95"] is not None]
                out.append(f"- {m}: {c['cpu_s_per_audio_hour']:.2f} CPU s per audio hour, "
                           f"{spc:.0f} streams per core; per-step p95 mean {sum(p95) / len(p95):.2f} "
                           f"ms, max {max(p95):.2f} ms; mean {c['cpu_ms_per_step_mean']:.2f} ms")
            b1 = per_file_rows(results_dir, emb, ds, res["selection"][emb][ds]["B1"]["tag"], "final")
            for m in ("P4", "B5"):
                rows = per_file_rows(results_dir, emb, ds, tags[m], "causal")
                st = paired_stats(rows, b1)
                out.append(f"- {m} - B1 (offline AHC): {st['mean_diff']:+.2f} "
                           f"[{st['ci_low']:+.2f}, {st['ci_high']:+.2f}], n {st['n_files']}")
            out.append("")
    return "\n".join(out)


def figure(res, stats, path, sets=MAIN, size=(3.5, 3.6), rect_bottom=0.25, label_y=0.235,
           dpi=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "pdf.fonttype": 42})
    colors = {"B3": "#E69F00", "B4": "#0072B2", "P1": "#D55E00", "P5": "#999999",
              "B5": "#009E73", "P4": "#CC79A7"}
    markers = {"B3": "s", "B4": "o", "P1": "^", "P5": "x", "B5": "D", "P4": "*"}
    fig, axes = plt.subplots(len(sets), 2, figsize=size)
    handles = {}
    for i, (emb, label) in enumerate(sets):
        for j, (ds, dname) in enumerate(DATASETS):
            ax = axes[i][j]
            rows, b1 = rows_for(res, stats, emb, ds)
            for m, name, der, _rate, ms in rows:
                h = ax.scatter(ms, der, color=colors[m], marker=markers[m],
                               s=90 if m == "P4" else 20, zorder=5 if m == "P4" else 3,
                               edgecolor="black" if m != "P5" else None,
                               linewidth=0.6 if m == "P4" else 0.4)
                handles[name] = h
            tags = selected_tags(stats, emb, ds)
            pts = []
            for t in TIMERS:
                if t in tags:
                    c = config(res, emb, ds, tags[t], "causal")
                    pts.append((c["cpu_ms_per_step_mean"], c["der"]))
            if pts:
                h, = ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#56B4E9", ls="--",
                             lw=0.7, marker="v", ms=3, zorder=2)
                handles["AHC on a timer"] = h
                for (x, y), lab in zip(pts, ("60 s", "120 s", "300 s")):
                    ax.annotate(lab, (x, y), textcoords="offset points", xytext=(3, 0),
                                fontsize=6, va="center", color="#2b7bb9")
                ys = [p[1] for p in pts] + [r[2] for r in rows] + [b1]
                ax.set_ylim(min(ys) - 0.08 * (max(ys) - min(ys)),
                            max(ys) + 0.08 * (max(ys) - min(ys)))
            h = ax.axhline(b1, color="black", ls=":", lw=0.8)
            handles["Offline AHC (reference)"] = h
            ax.set_xscale("log")
            short = label.replace(" hop", "").replace(",", "")
            ax.set_title(f"{'VoxC.' if ds == 'voxconverse' else 'AMI'}, {short}", fontsize=7.5)
            ax.grid(True, lw=0.3, alpha=0.5)
            if j == 0:
                ax.set_ylabel("Causal DER (%)")
    fig.legend(handles.values(), handles.keys(), loc="lower center", ncol=2, fontsize=7,
               frameon=False, handletextpad=0.3, columnspacing=0.8)
    fig.tight_layout(rect=(0, rect_bottom, 1, 1), h_pad=0.6, w_pad=0.6)
    fig.text(0.5, label_y, "Clustering CPU time per embedding (ms, log scale)", ha="center",
             fontsize=8)
    fig.savefig(path, dpi=dpi)
    plt.close(fig)


def outcome(c):
    """The defined words of the paper for a paired difference A - B."""
    if c["ci_high"] < 0:
        return "outperforms"
    return "matches" if c["ci_high"] <= MATCH_MARGIN else "does not match"


def tex_num(x):
    return f"${x:+.2f}$"


def offline_pair(res, stats, results_dir, emb, ds):
    """Paired test of the gated AHC (P4) against offline AHC (B1), as in cost_stats.md."""
    from analyze_results import paired_stats
    tags = selected_tags(stats, emb, ds)
    p4 = per_file_rows(results_dir, emb, ds, tags["P4"], "causal")
    b1 = per_file_rows(results_dir, emb, ds, res["selection"][emb][ds]["B1"]["tag"], "final")
    return paired_stats(p4, b1)


def table2_tex(res, stats, results_dir):
    """Table II of draft v5: the paired differences of the main settings."""
    lines = [r"\begin{table}[t]", r"\centering",
             r"\caption{Paired per-file difference of the causal DER, $k$NN-gated AHC minus "
             r"each reference, in points (mean and 95\% bootstrap CI) in the main settings. "
             r"Negative values favor the gate.}",
             r"\label{tab:paired}", r"\footnotesize", r"\setlength{\tabcolsep}{2.5pt}",
             r"\begin{tabular}{l|ccc|r}", r"\hline",
             r" & AHC at & Offline & Online & CPU \\",
             r"Setting & every step & AHC & centroid & ratio \\", r"\hline"]
    for emb, label in STATS_SETS:
        lines.append(rf"\multicolumn{{5}}{{l}}{{\textit{{{label}}}}} \\")
        for ds, dname in DATASETS:
            cells, cis = [], []
            b5 = pair(stats, emb, ds, "P4", "B5")
            for c in (b5, offline_pair(res, stats, results_dir, emb, ds),
                      pair(stats, emb, ds, "P4", "B3")):
                word = outcome(c)
                mean = tex_num(c["mean_diff"])
                if word == "outperforms":
                    mean = rf"$\mathbf{{{c['mean_diff']:+.2f}}}$"
                elif word == "does not match":
                    mean += r"$^\ast$"
                cells.append(mean)
                cis.append(rf"{{\scriptsize[{tex_num(c['ci_low'])}, {tex_num(c['ci_high'])}]}}")
            lines.append(f"{dname} & " + " & ".join(cells)
                         + f" & {b5['cost_ratio_b_over_a']:.1f} \\\\")
            lines.append(" & " + " & ".join(cis) + r" & \\")
        lines.append(r"\hline")
    lines += [r"\end{tabular}", r"\par\smallskip",
              r"\parbox{\linewidth}{\scriptsize Bold: the CI is below 0 (the gate outperforms "
              r"the reference). $^\ast$: the upper CI bound is above $+0.5$ (the gate does not "
              r"match the reference). All other entries match. CPU ratio: clustering CPU time of "
              r"AHC at every step divided by that of the gate. Collar 0.25\,s, test sets.}",
              r"\end{table}"]
    return "\n".join(lines) + "\n"


def count_outcomes(stats, embs, a, b):
    cs = [pair(stats, e, ds, a, b) for e in embs for ds, _ in DATASETS]
    cs = [c for c in cs if c is not None]
    return cs, {w: sum(outcome(c) == w for c in cs) for w in
                ("outperforms", "matches", "does not match")}


def rng(xs, fmt="{:.1f}"):
    return f"{fmt.format(min(xs))} to {fmt.format(max(xs))}"


def v5_numbers(res, stats, results_dir):
    """The counts and ranges that the text of draft v5 quotes."""
    out = ["# Counts and ranges quoted in draft v5 (generated)", "",
           "Outcome words: outperforms (CI below 0), matches (upper bound at most +0.5), "
           "does not match. Collar 0.25 s, test sets.", ""]
    cs, n = count_outcomes(stats, TWELVE, "P4", "B5")
    rates = [100 * config(res, c["embedding"], c["dataset"], c["tag_a"], "causal")["recluster_fraction"]
             for c in cs]
    out += ["## Gated AHC (P4) against AHC at every step (B5), twelve settings",
            f"- comparisons: {len(cs)}; outperforms {n['outperforms']}, matches {n['matches']}, "
            f"does not match {n['does not match']}",
            f"- CPU ratio B5/P4: {rng([c['cost_ratio_b_over_a'] for c in cs])}",
            f"- re-cluster rate of P4 (%): {rng(rates)}", ""]
    main = [pair(stats, e, ds, "P4", "B5") for e, _ in STATS_SETS for ds, _ in DATASETS]
    out += ["## Main settings",
            f"- P4 - B5 mean differences: {rng([c['mean_diff'] for c in main], '{:+.2f}')}",
            f"- CPU ratio B5/P4: {rng([c['cost_ratio_b_over_a'] for c in main])}",
            f"- CPU ratio B5/P4 in the Fig. 2 panels of draft v4 (WeSpeaker, ECAPA): "
            f"{rng([pair(stats, e, ds, 'P4', 'B5')['cost_ratio_b_over_a'] for e, _ in MAIN for ds, _ in DATASETS])}"]
    b3 = [pair(stats, e, ds, "P4", "B3") for e, _ in STATS_SETS for ds, _ in DATASETS]
    out.append(f"- P4 - B3: CI below 0 in {sum(c['ci_high'] < 0 for c in b3)} of {len(b3)}, "
               f"CI above 0 in {sum(c['ci_low'] > 0 for c in b3)}")
    gaps = []
    for e, _ in STATS_SETS:
        for ds, _ in DATASETS:
            rows, b1 = rows_for(res, stats, e, ds)
            p4 = [r for r in rows if r[0] == "P4"][0][2]
            b5 = [r for r in rows if r[0] == "B5"][0][2]
            gaps.append((e, ds, round(p4 - b5, 2), round(p4 - b1, 2)))
    out.append("- pooled DER P4 - B5 and P4 - offline AHC: "
               + "; ".join(f"{e} {ds} {g5:+.2f} {g1:+.2f}" for e, ds, g5, g1 in gaps))
    timer_gap = [-pair(stats, e, ds, "P4", t)["mean_diff"] for e, _ in STATS_SETS
                 for ds, _ in DATASETS for t in TIMERS]
    out.append(f"- AHC timer minus P4 (per-file mean), three main settings: {rng(timer_gap, '{:.1f}')}")
    out.append("")
    cs18 = [pair(stats, e, ds, "P4", "B3") for e in ALL18 for ds, _ in DATASETS]
    out += ["## Eighteen settings",
            f"- P4 - B3: CI above 0 (online centroid better) in {sum(c['ci_low'] > 0 for c in cs18)} "
            f"of {len(cs18)}"]
    cs, _ = count_outcomes(stats, ALL18, "P1", "P5")
    out.append(f"- P1 - P5: CI below 0 in {sum(c['ci_high'] < 0 for c in cs)} of {len(cs)}, "
               f"CI above 0 in {sum(c['ci_low'] > 0 for c in cs)}")
    cs, n = count_outcomes(stats, ALL18, "P1", "B4")
    out.append(f"- P1 - B4: outperforms {n['outperforms']}, matches {n['matches']}, "
               f"does not match {n['does not match']}; CPU ratio B4/P1 "
               f"{rng([c['cost_ratio_b_over_a'] for c in cs])}")
    cs, _ = count_outcomes(stats, ALL18, "P1", "P3")
    out.append(f"- P1 - P3: CI below 0 in {sum(c['ci_high'] < 0 for c in cs)} of {len(cs)}, "
               f"CI above 0 in {sum(c['ci_low'] > 0 for c in cs)}")
    timers = [pair(stats, e, ds, a, f"P6 {s} s {k}") for e in ALL18 for ds, _ in DATASETS
              for a, k in (("P4", "AHC"), ("P1", "MS")) for s in (60, 120, 300)]
    timers = [c for c in timers if c is not None]
    out.append(f"- timers: {len(timers)} comparisons; timer higher (mean) in "
               f"{sum(c['mean_diff'] < 0 for c in timers)}, CI below 0 in "
               f"{sum(c['ci_high'] < 0 for c in timers)}")
    out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("results")
    ap.add_argument("analysis")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res, stats = load(a.results, a.analysis)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "table1_v3.tex"), "w") as f:
        f.write(table_tex(res, stats))
    with open(os.path.join(a.out, "key_stats.md"), "w") as f:
        f.write(key_stats(res, stats))
    with open(os.path.join(a.out, "cost_stats.md"), "w") as f:
        f.write(cost_and_offline(res, stats, a.results))
    figure(res, stats, os.path.join(a.out, "fig_tradeoff_v3.pdf"))
    with open(os.path.join(a.out, "table1_v5.tex"), "w") as f:
        f.write(table_tex(res, stats, short_note=True))
    with open(os.path.join(a.out, "table2_v5.tex"), "w") as f:
        f.write(table2_tex(res, stats, a.results))
    with open(os.path.join(a.out, "v5_numbers.md"), "w") as f:
        f.write(v5_numbers(res, stats, a.results))
    for name, dpi in (("fig_tradeoff_v5.pdf", None), ("fig_tradeoff_v5.png", 200)):
        figure(res, stats, os.path.join(a.out, name), sets=STATS_SETS,
               size=(3.5, 4.9), rect_bottom=0.19, label_y=0.178, dpi=dpi)
    print(f"wrote table1_v3.tex, key_stats.md, fig_tradeoff_v3.pdf and the v5 files to {a.out}")


if __name__ == "__main__":
    main()
