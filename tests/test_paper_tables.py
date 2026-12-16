"""tools/paper_tables.py reads the selected tags from stats.json, never from hand-typed values."""
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import paper_tables  # noqa: E402

RUN = os.path.join(ROOT, "kaggle", "runs", "v3-merged")


@pytest.mark.skipif(not os.path.exists(os.path.join(RUN, "analysis", "stats.json")),
                    reason="no merged v3 run")
def test_main_table_uses_the_selected_gated_ahc(tmp_path):
    paper_tables.main([os.path.join(RUN, "results"), os.path.join(RUN, "analysis"),
                       "--out", str(tmp_path)])
    tex = (tmp_path / "table1_v3.tex").read_text()
    assert r"\textbf{$k$NN-gated AHC (ours)} & 6.72 & 15\% & 0.75 & 14.34$^\dagger$ & 7\% & 1.07" in tex
    assert "Offline AHC (reference) & 6.66 & -- & -- & 15.18 & -- & --" in tex
    assert "Offline AHC (reference) & 5.53 & -- & -- & 14.36 & -- & --" in tex
    cost = (tmp_path / "cost_stats.md").read_text()
    assert "- P4 - B1 (offline AHC): -0.51 [-0.92, -0.04], n 16" in cost
    stats = (tmp_path / "key_stats.md").read_text()
    assert "- P4 - B5: -0.73 [-1.12, -0.36]" in stats


@pytest.mark.skipif(not os.path.exists(os.path.join(RUN, "analysis", "stats.json")),
                    reason="no merged v3 run")
def test_v5_paired_table_and_numbers(tmp_path):
    paper_tables.main([os.path.join(RUN, "results"), os.path.join(RUN, "analysis"),
                       "--out", str(tmp_path)])
    tex = (tmp_path / "table2_v5.tex").read_text()
    # Outperforms (CI below 0) is bold; "does not match" (upper bound above +0.5) has an asterisk.
    assert r"AMI & $\mathbf{-0.73}$ & $\mathbf{-0.80}$ & $\mathbf{-1.95}$ & 14.6 \\" in tex
    assert r"VoxConverse & $\mathbf{-0.75}$ & $+0.29$$^\ast$ & $\mathbf{-1.58}$ & 7.4 \\" in tex
    assert r"{\scriptsize[$-0.92$, $-0.04$]}" in tex
    nums = (tmp_path / "v5_numbers.md").read_text()
    assert "- comparisons: 12; outperforms 8, matches 4, does not match 0" in nums
    assert "- re-cluster rate of P4 (%): 5.1 to 17.1" in nums
    assert "- P1 - P5: CI below 0 in 15 of 18, CI above 0 in 0" in nums
    assert "- timers: 108 comparisons; timer higher (mean) in 106, CI below 0 in 96" in nums
    t1 = (tmp_path / "table1_v5.tex").read_text()
    assert "lowest pooled DER" not in t1 and "MS: multi-stage." in t1
    assert (tmp_path / "fig_tradeoff_v5.pdf").stat().st_size > 0
    assert (tmp_path / "fig_tradeoff_v5.png").stat().st_size > 0


def test_outcome_words():
    assert paper_tables.outcome({"ci_high": -0.01}) == "outperforms"
    assert paper_tables.outcome({"ci_high": 0.5}) == "matches"
    assert paper_tables.outcome({"ci_high": 0.51}) == "does not match"
