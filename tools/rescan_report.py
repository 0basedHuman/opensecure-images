"""Validate and compare upstream observations without altering the baseline."""

import re
import sys
from datetime import timedelta
from pathlib import Path

from policies.normalize import parse, require
from policies.timestamps import timestamp
from tools.baseline import OUTPUTS
from tools.fetch import REPOS


def compare(original, current, day):
    for field in ("digest", "index", "config", "platform", "reference", "versions"):
        require(original[field] == current[field])
    require(
        current["qualification"] == "blocked"
        and current["coverage_review"] == "pending"
    )
    require(current["inventory_by_type"] == original["inventory_by_type"])
    require(
        current["package_records"] == sum(current["inventory_by_type"].values()) > 0
    )
    require(set(current["steps"]) == {"grype", "syft", "trivy"})
    require(
        current["feeds"]["trivy"]["db"]
        == current["steps"]["trivy"]["inputs"]["metadata"]["db"]
    )
    reports = {"normalized.json"}.union(*OUTPUTS.values())
    require(set(current["sha256"]) == reports)
    require(re.fullmatch("[a-f0-9]{64}", current["sha256"]["normalized.json"]))
    require(re.fullmatch("[a-f0-9]{64}", current["feeds"]["kev_sha256"]))
    for tool, step in current["steps"].items():
        require(
            step["digest"] == original["digest"]
            and type(step["exit"]) is int
            and step["exit"] == 0
        )
        observed = timestamp(step["at"])
        require(observed.date().isoformat() == day)
        require(observed > timestamp(original["steps"][tool]["at"]))
        require(re.fullmatch("[a-f0-9]{64}", step["inputs"]["binary"]))
        require(
            set(step["outputs"]) == set(OUTPUTS[tool])
            and all(
                current["sha256"][key] == value and re.fullmatch("[a-f0-9]{64}", value)
                for key, value in step["outputs"].items()
            )
        )
        if tool != "syft":
            built = (
                current["feeds"]["grype"]["built"]
                if tool == "grype"
                else current["feeds"]["trivy"]["db"]["UpdatedAt"]
            )
            require(timedelta() <= observed - timestamp(built) <= timedelta(hours=24))
            require(step["inputs"]["feeds"])
    return tuple(
        current[key] - original[key]
        for key in ("advisory_package_groups", "kev_alias_matches")
    )


def render(root, day):
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day))
    lines = [
        f"# Upstream rescan for {day} UTC",
        "",
        "These results cover the original six Linux amd64 manifests. The table compares advisory and package groups with the December 16 baseline using the same scanner versions. No image was rebuilt. Changes can reflect feed revisions or normalization differences. Each group with a KEV alias needs separate applicability review. No fix or release is asserted.",
        "",
        "| Upstream | Syft records | Groups | Change | KEV groups | Change |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    identity = None
    for name in REPOS:
        old = parse((root / "docs/baseline" / (name + ".json")).read_bytes())
        new = parse((root / "docs/rescans" / day / (name + ".json")).read_bytes())
        groups, kev = compare(old, new, day)
        hashes = {tool: step["inputs"] for tool, step in new["steps"].items()}
        inputs = (hashes, new["feeds"]["kev_sha256"])
        if identity is not None:
            require(identity == inputs)
        identity = inputs
        lines.append(
            f"| [{name}]({name}.json) | {new['package_records']} | {new['advisory_package_groups']} | {groups:+} | {new['kev_alias_matches']} | {kev:+} |"
        )
    lines.extend(
        [
            "",
            "Scanner binaries, database bytes and the KEV snapshot matched across all six runs. Trivy vulnerability and Grype feed timestamps were within 24 hours at scan time. These are historical observations only. The Java feed has a separate update cadence. See [the review](../../review.md) for gaps.",
            "",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    day = sys.argv[1]
    print(render(Path("."), day), end="")
