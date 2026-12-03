"""tools/overlap_floor.py: overlapped speech and the DER floor of a one-label system."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import overlap_floor  # noqa: E402


def test_floor_counts_missed_speakers_in_overlap(tmp_path):
    rttm = tmp_path / "a.rttm"
    # speaker A 0-10 s, speaker B 5-15 s: 15 s of speech, 5 s overlapped, 20 s of speaker time.
    rttm.write_text("SPEAKER a 1 0.0 10.0 <NA> <NA> A <NA> <NA>\n"
                    "SPEAKER a 1 5.0 10.0 <NA> <NA> B <NA> <NA>\n")
    n, hours, ovl, flo = overlap_floor.floor([str(rttm)])
    assert n == 1 and abs(hours * 3600 - 15.0) < 1e-6
    assert abs(ovl - 100 * 5 / 15) < 1e-6
    assert abs(flo - 100 * 5 / 20) < 1e-6
