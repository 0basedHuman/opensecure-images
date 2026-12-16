"""Render searchable static baseline evidence, independent of the empty release list."""

import re
from html import escape
from pathlib import Path

from policies.normalize import parse, require
from tools.fetch import REPOS


def render(root):
    rows = []
    opportunities = parse((root / "research/opportunities.json").read_bytes())[
        "candidates"
    ]
    primary = {
        item["family"].removesuffix("-workspace"): item
        for item in opportunities
        if item["role"] == "primary"
    }
    require(primary.keys() == REPOS.keys())
    for name, repo in REPOS.items():
        record = parse((root / "docs/baseline" / (name + ".json")).read_bytes())
        require(
            record["reference"] == primary[name]["reference"]
            and record["reference"].startswith(repo + ":")
        )
        require(record["qualification"] == primary[name]["status"] == "blocked")
        require(record["platform"] == "linux/amd64")
        require(set(record["steps"]) == {"trivy", "grype", "syft"})
        require(re.fullmatch(r"sha256:[a-f0-9]{64}", record["digest"]))
        for step in record["steps"].values():
            require(
                step["digest"] == record["digest"]
                and type(step["exit"]) is int
                and step["exit"] == 0
            )
        require(
            record["package_records"] == sum(record["inventory_by_type"].values()) > 0
        )
        require(
            all(
                re.fullmatch("[a-f0-9]{64}", record["sha256"][file])
                for file in [
                    "sbom.spdx.json",
                    "sbom.syft.json",
                    "sbom.cdx.json",
                    "trivy.json",
                    "grype.json",
                    "normalized.json",
                ]
            )
        )
        row = [
            name,
            record["reference"],
            record["digest"],
            record["user"],
            record["package_records"],
            record["compressed_layer_bytes"],
            record["kev_alias_matches"],
        ]
        cells = "".join("<td>" + escape(str(item)) + "</td>" for item in row)
        rows.append(
            f'<tr>{cells}<td><a href="baseline/{name}.json">Evidence for {name}</a></td></tr>'
        )
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Upstream image inventory</title>
<style>body{font:1rem/1.6 system-ui;margin:3vw;color:#173047}td,th{padding:.6em;text-align:left;vertical-align:top;border-bottom:1px solid #acc;overflow-wrap:anywhere}th{background:#e4f3ee}table{border-collapse:collapse;min-width:60rem}div{overflow:auto}td:nth-child(3){font: .85rem/1.6 monospace;min-width:14em}</style>
<h1>Upstream image inventory</h1>
<p>Historical Linux amd64 measurements, 16 December 2026 UTC. All six opportunities are blocked. No project releases.</p>
<p>Use browser Find to search by digest or family. KEV counts cover advisory and package groups with a CISA alias match. Applicability and coverage require review. Default means the image specifies no user. See <a href="review.md">review and limitations</a>.</p>
<div><table><thead><tr><th>Family</th><th>Upstream</th><th>Platform digest</th><th>User</th><th>Syft records</th><th>Compressed layer bytes</th><th>KEV groups</th><th>Scan metadata</th></tr></thead><tbody>"""
        + "\n".join(rows)
        + "</tbody></table></div></html>\n"
    )


if __name__ == "__main__":
    Path("docs/inventory.html").write_text(render(Path(".")))
