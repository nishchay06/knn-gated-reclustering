"""Tests for RTTM handling and label-to-segment conversion (numpy only)."""

import os

import numpy as np

from diar.score import (labels_to_segments, parse_dscore_table, read_rttm, speech_regions,
                        uem_lines_for, write_rttm)


def test_labels_to_segments_cover_speech_only():
    regions = [(1.0, 3.0), (5.0, 6.0)]
    centers = np.array([1.2, 1.6, 2.0, 2.4, 2.8, 5.2, 5.6])
    labels = np.array([0, 0, 1, 1, 1, 0, 0])
    segs = labels_to_segments(centers, labels, regions)
    total = sum(b - a for a, b, _ in segs)
    assert abs(total - 3.0) < 1e-6
    assert all(any(a >= r0 - 1e-9 and b <= r1 + 1e-9 for r0, r1 in regions) for a, b, _ in segs)
    assert [s[2] for s in segs] == [0, 1, 0]
    assert abs(segs[0][1] - 1.8) < 0.011  # boundary halfway between centres 1.6 and 2.0


def test_rttm_round_trip(tmp_path):
    path = os.path.join(str(tmp_path), "x.rttm")
    write_rttm(path, "f1", [(0.5, 1.5, 0), (1.0, 2.0, 1)])
    segs = read_rttm(path)
    assert segs[0] == ("f1", 0.5, 1.0, "spk0")
    assert speech_regions(segs) == [(0.5, 2.0)]


def test_parse_dscore_tsv_table():
    text = ("File           \t  DER\t  JER\n"
            "abc            \t 12.50\t 30.00\n"
            "*** OVERALL ***\t 12.50\t 30.00\n")
    rows = parse_dscore_table(text)
    assert rows["abc"]["DER"] == 12.5
    assert rows["*** OVERALL ***"]["JER"] == 30.0


def test_uem_lines_cut_at_max_seconds(tmp_path):
    uem = os.path.join(str(tmp_path), "a.uem")
    with open(uem, "w") as f:
        f.write("a 1 0.000 2142.709\n")
    assert uem_lines_for("a", uem, 300.0) == ["a 1 0.000 300.000"]
    assert uem_lines_for("b", None, 300.0) == ["b 1 0.000 300.000"]
    assert uem_lines_for("b", None, None) is None
