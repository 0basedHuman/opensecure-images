import json
import shutil
from pathlib import Path

import pytest

from tools.catalog_report import render


def test_report_current():
    assert render(Path(".")) == Path("docs/inventory.html").read_text()


@pytest.mark.parametrize(
    "problem", ["substitution", "failed", "missing", "role", "equivalent"]
)
def test_report_rejects_inconsistent_evidence(tmp_path, problem):
    shutil.copytree("docs/baseline", tmp_path / "docs/baseline")
    (tmp_path / "research").mkdir()
    shutil.copy("research/opportunities.json", tmp_path / "research")
    path = tmp_path / "docs/baseline/coder.json"
    data = json.loads(path.read_text())
    if problem == "substitution":
        data["steps"]["syft"]["digest"] = "sha256:" + "a" * 64
    if problem == "failed":
        data["steps"]["trivy"]["exit"] = 1
    if problem == "missing":
        del data["steps"]["grype"]
    if problem == "role":
        data["reference"] = "codercom/coder:latest"
    if problem == "equivalent":
        data["qualification"] = "qualified"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        render(tmp_path)
