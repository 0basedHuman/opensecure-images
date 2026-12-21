"""Read-only settings diagnostics. Never authorize release or log API payloads."""

import json
import re
import subprocess
import sys
from datetime import datetime, timezone

REPO = "0basedHuman/opensecure-images"
BRANCH = "/branches/main"
ENV = "/environments/release"


def get(path):
    result = subprocess.run(
        [
            "gh",
            "api",
            "--hostname",
            "github.com",
            "--method",
            "GET",
            "repos/" + REPO + path,
        ],
        capture_output=True,
        check=True,
        timeout=30,
    )
    return json.loads(result.stdout)


def protection(data):
    review = data["required_pull_request_reviews"]
    status = data["required_status_checks"]
    count = review["required_approving_review_count"]
    return (
        type(count) is int
        and count >= 1
        and all(
            review[k] is True
            for k in (
                "dismiss_stale_reviews",
                "require_code_owner_reviews",
                "require_last_push_approval",
            )
        )
        and not any(review.get("bypass_pull_request_allowances", {}).values())
        and status["strict"] is True
        and any(
            c["context"] == "Verify code and catalog" and c["app_id"] == 15368
            for c in status["checks"]
        )
        and data["enforce_admins"]["enabled"] is True
        and data["required_conversation_resolution"]["enabled"] is True
        and data["allow_force_pushes"]["enabled"] is False
        and data["allow_deletions"]["enabled"] is False
    )


def environment(data, policies):
    rules = [r for r in data["protection_rules"] if r["type"] == "required_reviewers"]
    targets = policies["branch_policies"]
    return (
        data["name"] == "release"
        and data["can_admins_bypass"] is False
        and data["deployment_branch_policy"]["custom_branch_policies"] is True
        and data["deployment_branch_policy"]["protected_branches"] is False
        and len(rules) == 1
        and rules[0]["prevent_self_review"] is True
        and bool(rules[0]["reviewers"])
        and policies["total_count"] == len(targets) == 1
        and targets[0]["type"] == "branch"
        and targets[0]["name"] == "main"
    )


def audit(fetch=get):
    results = {}

    def check(name, fn):
        try:
            results[name] = "observed" if fn() is True else "blocked"
        except (
            KeyError,
            TypeError,
            ValueError,
            IndexError,
            AttributeError,
            OSError,
            subprocess.SubprocessError,
        ):
            results[name] = "unknown"

    def destination():
        repo = fetch("")
        return (
            repo["full_name"] == REPO
            and repo["visibility"] == "public"
            and repo["default_branch"] == "main"
            and repo["archived"] is False
        )

    def defaults():
        token = fetch("/actions/permissions/workflow")
        return (
            token["default_workflow_permissions"] == "read"
            and token["can_approve_pull_request_reviews"] is False
        )

    def reviewers():
        users = fetch("/collaborators?per_page=100")
        return (
            len(
                {
                    u["id"]
                    for u in users
                    if u["type"] == "User" and u["permissions"]["push"] is True
                }
            )
            >= 2
        )

    def release():
        listing = fetch("/environments?per_page=100")
        return any(
            e["name"] == "release" for e in listing["environments"]
        ) and environment(fetch(ENV), fetch(ENV + "/deployment-branch-policies"))

    sha = None

    def branch():
        nonlocal sha
        data = fetch(BRANCH)
        if not re.fullmatch("[0-9a-f]{40}", data["commit"]["sha"]):
            raise ValueError
        sha = data["commit"]["sha"]
        return data["protected"] is True

    check("destination", destination)
    check("main_protected", branch)
    check(
        "classic_branch_controls",
        lambda: (
            results["main_protected"] == "observed"
            and protection(fetch(BRANCH + "/protection"))
        ),
    )
    check("two_writer_accounts", reviewers)
    check("release_environment", release)
    check("token_defaults", defaults)
    check(
        "unchanged_head",
        lambda: sha is not None and fetch(BRANCH)["commit"]["sha"] == sha,
    )
    return {
        "repository": REPO,
        "sha": sha,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "checks": results,
        "release_authorized": False,
        "status": "manual_review_required"
        if set(results.values()) == {"observed"}
        else "blocked",
    }


if __name__ == "__main__":
    report = audit()
    print(json.dumps(report, indent=2))
    sys.exit(1 if report["status"] == "blocked" else 0)
