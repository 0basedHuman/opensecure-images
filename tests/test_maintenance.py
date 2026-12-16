from unittest.mock import Mock, patch

import pytest

from tools.maintenance import SCHEDULES, check


@pytest.mark.parametrize("cron", SCHEDULES)
def test_empty(cron):
    assert check(cron, {}, {}) == {
        "operation": SCHEDULES[cron],
        "status": "no-targets",
        "results": {},
    }


def test_invalid():
    with pytest.raises(ValueError):
        check("anything", {}, {})
    with pytest.raises(ValueError):
        check("rescan", {}, {"missing": {}})
    with pytest.raises(ValueError):
        check(
            "rescan",
            {"a": Mock(intent={"architectures": ["amd64"]})},
            {"a": {"arm64": "latest"}},
        )


@patch("tools.maintenance.context_hash", return_value="context")
@patch("tools.maintenance.dispatch")
def test_exact_digest(dispatch, context):
    variant = Mock(intent={"architectures": ["amd64"]})
    catalog = {"a": variant}
    digest = "sha256:" + "b" * 64
    releases = {"a": {"amd64": digest}}
    assert check("rescan", catalog, releases)["status"] == "ok"
    dispatch.assert_called_once_with("rescan", variant, "context", "amd64", digest)
    dispatch.return_value = {"digest": digest}
    check("rebuild", catalog, releases)
    dispatch.assert_called_with("reproduce", variant, "context", "amd64", digest)
    dispatch.side_effect = RuntimeError("sensitive")
    report = check("rebuild", catalog, releases)
    assert report["status"] == "blocked"
    assert "sensitive" not in str(report)
