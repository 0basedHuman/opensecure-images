import json
import subprocess

import pytest

from tools import governance as g


def settings():
    return {
        "": {
            "full_name": g.REPO,
            "visibility": "public",
            "default_branch": "main",
            "archived": False,
        },
        g.BRANCH: {"commit": {"sha": "a" * 40}, "protected": True},
        g.BRANCH + "/protection": {
            "required_pull_request_reviews": {
                "required_approving_review_count": 1,
                "dismiss_stale_reviews": True,
                "require_code_owner_reviews": True,
                "require_last_push_approval": True,
            },
            "required_status_checks": {
                "strict": True,
                "checks": [{"context": "Verify code and catalog", "app_id": 15368}],
            },
            "enforce_admins": {"enabled": True},
            "required_conversation_resolution": {"enabled": True},
            "allow_force_pushes": {"enabled": False},
            "allow_deletions": {"enabled": False},
        },
        "/collaborators?per_page=100": [
            {"id": i, "type": "User", "permissions": {"push": True}} for i in (1, 2)
        ],
        "/environments?per_page=100": {"environments": [{"name": "release"}]},
        g.ENV: {
            "name": "release",
            "can_admins_bypass": False,
            "deployment_branch_policy": {
                "custom_branch_policies": True,
                "protected_branches": False,
            },
            "protection_rules": [
                {
                    "type": "required_reviewers",
                    "prevent_self_review": True,
                    "reviewers": [{"id": 4}],
                }
            ],
        },
        g.ENV + "/deployment-branch-policies": {
            "total_count": 1,
            "branch_policies": [{"name": "main", "type": "branch"}],
        },
        "/actions/permissions/workflow": {
            "default_workflow_permissions": "read",
            "can_approve_pull_request_reviews": False,
        },
    }


def test_observation_is_never_approval():
    result = g.audit(settings().__getitem__)
    assert result["status"] == "manual_review_required"
    assert result["release_authorized"] is False


@pytest.mark.parametrize(
    "path,keys,value",
    [
        ("", ["visibility"], "private"),
        (g.BRANCH, ["protected"], False),
        (g.BRANCH, ["commit", "sha"], "untrusted output"),
        (
            g.BRANCH + "/protection",
            ["required_pull_request_reviews", "require_last_push_approval"],
            False,
        ),
        (
            g.BRANCH + "/protection",
            ["required_pull_request_reviews", "bypass_pull_request_allowances"],
            {"users": [1]},
        ),
        (
            g.BRANCH + "/protection",
            ["required_status_checks", "checks", 0, "app_id"],
            None,
        ),
        (g.BRANCH + "/protection", ["enforce_admins", "enabled"], False),
        (g.BRANCH + "/protection", ["allow_force_pushes", "enabled"], True),
        ("/collaborators?per_page=100", [1, "type"], "Bot"),
        (g.ENV, ["protection_rules", 0, "prevent_self_review"], False),
        (g.ENV, ["can_admins_bypass"], True),
        (g.ENV + "/deployment-branch-policies", ["branch_policies", 0, "type"], "tag"),
        (g.ENV + "/deployment-branch-policies", ["total_count"], 2),
        ("/actions/permissions/workflow", ["default_workflow_permissions"], "write"),
    ],
)
def test_insecure_settings(path, keys, value):
    data = settings()
    obj = data[path]
    for key in keys[:-1]:
        obj = obj[key]
    obj[keys[-1]] = value
    report = g.audit(data.__getitem__)
    assert report["status"] == "blocked"
    assert "untrusted output" not in json.dumps(report)


def test_read_failure_and_head_drift():
    data = settings()

    def read(path):
        if path == g.ENV:
            raise subprocess.CalledProcessError(1, "private")
        if path == g.BRANCH + "/protection":
            data[g.BRANCH]["commit"]["sha"] = "b" * 40
        return data[path]

    report = g.audit(read)
    assert report["checks"]["unchanged_head"] == "blocked"
    assert report["checks"]["release_environment"] == "unknown"
    assert report["status"] == "blocked"
    assert "private" not in json.dumps(report)
