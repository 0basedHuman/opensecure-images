import json
from pathlib import Path

import pytest

from tools.rescan_report import compare, render

DAY = "2026-12-19"
SNAPSHOT = Path("docs/rescans") / DAY


def test_report():
    assert render(Path("."), DAY) == (SNAPSHOT / "README.md").read_text()


@pytest.mark.parametrize(
    "fault", ["stale", "different", "missing", "failed", "coverage", "partial", "normalized", "kev"]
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
    if fault == "normalized":
        del new["sha256"]["normalized.json"]
    if fault == "kev":
        new["feeds"]["kev_sha256"] = ""
    if fault == "partial":
        new["steps"]["syft"]["outputs"].popitem()
    if fault == "failed":
        new["steps"]["grype"]["exit"] = 1
    if fault == "coverage":
        new["inventory_by_type"]["deb"] -= 1
    with pytest.raises(ValueError):
        compare(old, new, DAY)


def test_feed_precision():
    from policies.release import fresh
    from policies.timestamps import timestamp

    now = timestamp("2026-12-20T06:00:00Z")
    assert fresh("2026-12-19T07:05:14.796755081Z", now)
    assert not fresh("2026-12-19T05:59:59.999999999Z", now)
    assert not fresh("2026-12-20T06:00:01.1Z", now)
    for invalid in ["2026-12-19", "2026-12-19T07:05:14", "2026-12-19T07:05:14+03:99"]:
        with pytest.raises(ValueError):
            timestamp(invalid)
