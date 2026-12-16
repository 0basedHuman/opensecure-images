"""Generate compact, allowlisted measurements from local upstream reports."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from policies.normalize import normalize, parse, require
from tools.baseline import OUTPUTS
from tools.transport import verify


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(name):
    p = Path(".private/raw") / name
    require(
        name
        in {
            c["family"].removesuffix("-workspace")
            for c in json.loads(Path("research/opportunities.json").read_text())[
                "candidates"
            ]
        }
    )
    digest = (p / "digest").read_text().strip()
    blobs = verify(p / "oci", digest, "amd64")
    config = parse(blobs[1].read_bytes())
    meta = config["config"]
    status = {
        tool: parse((p / (tool + ".status")).read_bytes())
        for tool in ("syft", "trivy", "grype")
    }
    require(all(s["exit"] == 0 and s["digest"] == digest for s in status.values()))
    files = [
        "sbom.syft.json",
        "trivy.json",
        "grype.json",
        "sbom.cdx.json",
        "sbom.spdx.json",
    ]
    for tool, expected in OUTPUTS.items():
        require(status[tool]["outputs"] == {f: sha(p / f) for f in expected})
    syft, trivy, grype = (parse((p / f).read_bytes()) for f in files[:3])
    require(trivy["Metadata"]["ImageID"] == "sha256:" + blobs[1].name)
    for subject in (syft["source"]["metadata"], grype["source"]["target"]):
        require(
            subject["manifestDigest"] == digest
            and subject["imageID"] == trivy["Metadata"]["ImageID"]
        )
    result = normalize(syft, trivy, grype)
    (p / "normalized.json").write_text(json.dumps(result, sort_keys=True))
    kev = parse(Path(".private/kev.json").read_bytes())
    known = {r["cveID"] for r in kev["vulnerabilities"]}
    require(len(known) == kev["count"] > 0)
    groups = result["findings"]
    db = grype["descriptor"]["db"]["status"]
    require(db["valid"])
    report = {
        "schema": 1,
        "scope": "upstream only, no applicability or release decision",
        "reference": (p / "ref").read_text().strip(),
        "index": (p / "index").read_text().strip(),
        "digest": digest,
        "platform": "linux/amd64",
        "config": trivy["Metadata"]["ImageID"],
        "created": config.get("created"),
        "user": meta.get("User") or "default",
        "entrypoint": meta.get("Entrypoint"),
        "os": trivy["Metadata"].get("OS"),
        "compressed_layer_bytes": sum(b.stat().st_size for b in blobs[2:]),
        "versions": [
            syft["descriptor"]["version"],
            trivy["Trivy"]["Version"],
            grype["descriptor"]["version"],
        ],
        "feeds": {
            "trivy": status["trivy"]["inputs"]["metadata"],
            "grype": {k: db[k] for k in ("built", "schemaVersion", "from")},
            "kev": kev["catalogVersion"],
            "kev_sha256": sha(Path(".private/kev.json")),
        },
        "steps": status,
        "earlier_failures": [parse(f.read_bytes()) for f in sorted(p.glob("*.first"))],
        "sha256": {f: sha(p / f) for f in files + ["normalized.json"]},
        "inventory_by_type": Counter(item["type"] for item in result["packages"]),
        "package_records": len(result["packages"]),
        "scanner_records": {
            tool: Counter(
                o["severity"]
                for g in groups
                for o in g["observations"]
                if o["tool"] == tool
            )
            for tool in ("grype", "trivy")
        },
        "advisory_package_groups": len(groups),
        "single_scanner_groups": sum(g["single_scanner"] for g in groups),
        "kev_alias_matches": sum(
            any(known.intersection(o["aliases"]) for o in g["observations"])
            for g in groups
        ),
        "coverage_review": "pending",
        "qualification": "blocked",
    }
    (Path("docs/baseline") / (name + ".json")).write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(
        name,
        report["package_records"],
        len(groups),
        report["kev_alias_matches"],
        report["user"],
    )


if __name__ == "__main__":
    for family in sys.argv[1:]:
        summarize(family)
