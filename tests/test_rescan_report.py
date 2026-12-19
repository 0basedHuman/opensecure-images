import json
from pathlib import Path

import pytest

from tools.rescan_report import compare, render

DAY = "2026-12-19"
SNAPSHOT = Path("docs/rescans") / DAY


def test_report():
    assert render(Path("."), DAY) == (SNAPSHOT / "README.md").read_text()


@pytest.mark.parametrize(
    "fault", ["stale", "different", "missing", "failed", "coverage"]
)
def test_invalid_rescan(fault):
    old = json.loads(Path("docs/baseline/coder.json").read_text())
    new = json.loads((SNAPSHOT / "coder.json").read_text())
    if fault == "stale":
        new["feeds"]["grype"]["built"] = old["feeds"]["grype"]["built"]
    if fault == "different":
        new["config"] = "sha256:" + "0" * 64
    if fault == "missing":
        del new["steps"]["syft"]
    if fault == "failed":
        new["steps"]["grype"]["exit"] = 1
    if fault == "coverage":
        new["inventory_by_type"]["deb"] -= 1
    with pytest.raises(ValueError):
        compare(old, new, DAY)
