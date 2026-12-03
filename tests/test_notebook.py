"""The Kaggle notebook must be valid JSON and carry an exact copy of src/diar."""

import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTEBOOK = os.path.join(REPO, "kaggle", "run_all.ipynb")


def writefile_cells():
    with open(NOTEBOOK) as f:
        nb = json.load(f)
    out = {}
    for cell in nb["cells"]:
        src = "".join(cell["source"])
        if cell["cell_type"] == "code" and src.startswith("%%writefile "):
            first, _, body = src.partition("\n")
            out[first.split("{CODE}/", 1)[1]] = body
    return out


def test_notebook_copies_match_repository():
    cells = writefile_cells()
    modules = sorted(f for f in os.listdir(os.path.join(REPO, "src", "diar")) if f.endswith(".py"))
    assert sorted(k[len("diar/"):] for k in cells if k.startswith("diar/")) == modules
    for name in modules:
        with open(os.path.join(REPO, "src", "diar", name)) as f:
            assert cells["diar/" + name].rstrip("\n") == f.read().rstrip("\n"), (
                f"kaggle/run_all.ipynb is out of date for {name}: run tools/build_notebook.py")
    with open(os.path.join(REPO, "requirements.txt")) as f:
        assert cells["requirements.txt"].rstrip("\n") == f.read().rstrip("\n")
