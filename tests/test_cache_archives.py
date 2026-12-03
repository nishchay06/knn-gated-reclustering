"""Restore the cache from a Kaggle _output_.zip or a diar-cache.tar (v3-S1 was blocked)."""
import os
import tarfile
import zipfile

from diar import data


def _write(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def test_cache_from_kaggle_output_zip(tmp_path):
    inp = tmp_path / "input" / "notebooks" / "me" / "nb"
    inp.mkdir(parents=True)
    with zipfile.ZipFile(inp / "_output_.zip", "w") as z:
        z.writestr("diar-cache/full/emb/ecapa/voxconverse_test/a.npz", "emb")
        z.writestr("diar-cache/refs/dscore/scorelib/md-eval-22.pl", "#!/usr/bin/perl\n")
        z.writestr("results/summary.md", "skip me")
        z.writestr("../evil.txt", "no")
        z.writestr("diar-cache/../../evil2.txt", "no")
    archives = data.find_cache_archives(str(tmp_path / "input"))
    assert archives == [str(inp / "_output_.zip")]
    work = tmp_path / "work"
    dest = work / "diar-cache"
    logs = []
    assert data.restore_caches([], str(dest), log=logs.append, archives=archives) == archives
    assert (dest / "full" / "emb" / "ecapa" / "voxconverse_test" / "a.npz").read_text() == "emb"
    assert os.access(dest / "refs" / "dscore" / "scorelib" / "md-eval-22.pl", os.X_OK)
    assert not (work / "results").exists()
    assert not (tmp_path / "evil.txt").exists() and not (tmp_path / "evil2.txt").exists()


def test_pack_then_restore_from_tar(tmp_path):
    cache = tmp_path / "work1" / "diar-cache"
    _write(str(cache / "full" / "stats" / "s.json"), "{}")
    tar_path = str(tmp_path / "work1" / "diar-cache.tar")
    data.pack_cache(str(cache), tar_path, log=lambda *a: None)
    assert not cache.exists() and os.path.exists(tar_path)
    with tarfile.open(tar_path) as t:
        assert "diar-cache/full/stats/s.json" in t.getnames()
    dest = tmp_path / "work2" / "diar-cache"
    data.restore_caches([], str(dest), log=lambda *a: None, archives=[tar_path])
    assert (dest / "full" / "stats" / "s.json").read_text() == "{}"


def test_directories_win_over_archives(tmp_path):
    src = tmp_path / "input" / "old" / "diar-cache"
    _write(str(src / "f.txt"), "dir")
    arc = tmp_path / "input" / "old" / "_output_.zip"
    with zipfile.ZipFile(arc, "w") as z:
        z.writestr("diar-cache/f.txt", "zip")
    dest = tmp_path / "work" / "diar-cache"
    data.restore_caches(data.find_caches(str(tmp_path / "input")), str(dest), log=lambda *a: None,
                        archives=[str(arc)])
    assert (dest / "f.txt").read_text() == "dir"


def test_pack_cell_runs_in_every_mode():
    """v3-S1 (EMBED_ONLY) did not pack the cache: the pack call sat in the guarded report cell."""
    import json
    nb = json.load(open(os.path.join(os.path.dirname(__file__), "..", "kaggle", "run_all.ipynb")))
    last = "".join(nb["cells"][-1]["source"])
    assert "data.pack_cache(" in last and "EMBED_ONLY:" not in last.split("if PACK_CACHE")[1]
    assert not last.lstrip().startswith("if EMBED_ONLY")
    guarded = [c for c in nb["cells"] if "if EMBED_ONLY:" in "".join(c["source"])]
    assert all("pack_cache(" not in "".join(c["source"]) for c in guarded)
