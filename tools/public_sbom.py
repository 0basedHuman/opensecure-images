# SPDX-License-Identifier: Apache-2.0
"""Publish only package identities from the six pinned upstream inventories."""

import hashlib
import json
import re
from pathlib import Path

from tools.fetch import REPOS

DAY = "2026-12-19"
ROOT = Path("docs/rescans") / DAY
DEST = Path("docs/sboms") / DAY


def summary(family):
    return json.loads((ROOT / (family + ".json")).read_bytes())


def field(value):
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[a-zA-Z0-9@_][a-zA-Z0-9@_. +:/~-]{0,255}", value)
        or any(x in value for x in ("..", "://", "/Users/", "/home/"))
    ):
        raise ValueError("unexpected package field")
    return value


def render(family, raw):
    source = summary(family)
    if hashlib.sha256(raw).hexdigest() != source["sha256"]["sbom.syft.json"]:
        raise ValueError("inventory hash mismatch")
    items = json.loads(raw)["artifacts"]
    if len(items) != source["package_records"]:
        raise ValueError("package count mismatch")
    components = []
    for i, item in enumerate(items, 1):
        kind = field(item["type"])
        components.append(
            {
                "bom-ref": f"package-{i}",
                "name": field(item["name"]),
                "version": field(item["version"]),
                "type": {
                    "model": "machine-learning-model",
                    "binary": "application",
                }.get(kind, "library"),
                "properties": [{"name": "syft:package:type", "value": kind}],
            }
        )
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {
            "component": {
                "type": "container",
                "name": source["reference"],
                "version": source["digest"],
                "hashes": [
                    {"alg": "SHA-256", "content": source["digest"].split(":")[1]}
                ],
            },
            "properties": [
                {"name": "opensecure:scope", "value": "historical upstream only"},
                {"name": "opensecure:platform", "value": source["platform"]},
                {
                    "name": "opensecure:source:sha256",
                    "value": source["sha256"]["sbom.syft.json"],
                },
            ],
        },
        "components": components,
    }


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    for family in REPOS:
        raw = (
            Path(".private/dec19/.private/raw") / family / "sbom.syft.json"
        ).read_bytes()
        report = render(family, raw)
        (DEST / (family + ".cdx.json")).write_text(json.dumps(report, indent=2) + "\n")
        print(family, len(report["components"]))
