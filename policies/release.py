"""Evaluate an externally authenticated, platform-specific evidence manifest."""

import argparse
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .normalize import normalize, parse, require, rows, string

CHECKS = {
    "G00": "current_survey demand gap measured_improvement rights affordable contribution",
    "A01": "trusted_inputs checksums supported upstream_signature_policy",
    "A02": "clean_build native_arch abi",
    "A03": "redistribution notices source_obligations fixture_license",
    "A04": "inventory_complete spdx cyclonedx metadata_preserved coverage_review",
    "A05": "scanner_coverage no_filters advisory_review fixes_verified kev epss",
    "A06": "nonroot filesystem privileges secret_free layers config restricted_kubernetes",
    "A07": "startup health operation shutdown negative_tests",
    "A08": "compatible real_e2e offline_dependencies",
    "A09": "crypto_inventory no_fips_claim",
    "A10": "signature provenance signer_identity evidence_hashes lock_identity",
    "A11": "anonymous_pull digest_readback anonymous_signature public_evidence",
    "A12": "notes diffs support evidence_links limitations",
    "A13": "matched_baseline parity independent_rebuild",
    "A14": "rollback retry reconciliation least_privilege latest_revision anti_replay review",
}
FAMILIES = {
    "coder-workspace",
    "llama-cpp",
    "infinity",
    "docling-serve",
    "speaches",
    "xinference",
}
SCANS = ("sbom.syft.json", "trivy.json", "grype.json", "kev.json")
INVALID = (
    ET.ParseError,
    KeyError,
    TypeError,
    ValueError,
    AttributeError,
    OSError,
    RecursionError,
    OverflowError,
)


def fresh(timestamp, now):
    when = datetime.fromisoformat(string(timestamp).replace("Z", "+00:00"))
    return timedelta() <= now - when <= timedelta(hours=24)


def read(root, name, checksum):
    path = root / name
    require(path.is_file() and not path.is_symlink())
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == checksum)
    return parse(raw)


def runtime(root, evidence, manifest, now):
    report = read(root, "runtime-report.json", evidence["runtime_sha256"])
    require(re.fullmatch(r"[1-9][0-9]{0,19}", evidence["run_id"]))
    require(report["run_id"] == evidence["run_id"])
    require(re.fullmatch(r"[1-9][0-9]{0,9}", evidence["run_attempt"]))
    require(report["run_attempt"] == evidence["run_attempt"])
    for key in ("digest", "arch", "lock_sha256", "family", "variant"):
        require(report[key] == manifest[key])
    require(fresh(report["completed"], now))
    require(report["cleanup"] is True and report["passed"] is True)
    path = root / "junit.xml"
    require(path.is_file() and not path.is_symlink())
    with path.open("rb") as f:
        raw = f.read(1048577)
    require(
        len(raw) <= 1048576
        and hashlib.sha256(raw).hexdigest() == report["junit_sha256"]
    )
    # Accept only the small, UTF-8, declaration-free suite emitted by the harness.
    require(b"<!" not in raw and b"<?" not in raw and b"\0" not in raw)
    suite = ET.fromstring(raw.decode("utf-8"))
    require(
        set(suite.attrib)
        <= {
            "run_id",
            "run_attempt",
            "digest",
            "arch",
            "name",
            "time",
            "tests",
            "failures",
            "errors",
            "skipped",
            "disabled",
        }
    )
    require(suite.tag == "testsuite" and len(suite) > 0)
    for key in ("run_id", "run_attempt", "digest", "arch"):
        require(suite.get(key) == report[key])
    require(suite.get("tests") == str(len(suite)) and suite.get("failures") == "0")
    require(all(suite.get(k, "0") == "0" for k in ("skipped", "errors", "disabled")))
    expected = (
        "agent-restart" if manifest["family"] == "coder-workspace" else "real-model"
    )
    names = set()
    for case in suite:
        require(case.tag == "testcase" and case.get("status", "passed") == "passed")
        require(set(case.attrib) <= {"name", "status", "time", "classname"})
        require(all(child.tag == "system-out" and len(child) == 0 for child in case))
        names.add(string(case.get("name")))
    require(len(names) == len(suite) and expected in names)


def scans(root, manifest, now):
    reports = []
    require(set(manifest["scans"]) == set(SCANS))
    for name in SCANS:
        meta = manifest["scans"][name]
        require(type(meta["exit"]) is int and meta["exit"] == 0)
        require(string(meta["version"]) and fresh(meta["completed"], now))
        if name != SCANS[0]:
            require(fresh(meta["database"], now))
        reports.append(read(root, name, meta["sha256"]))
    syft, trivy, grype, kev = reports
    require(trivy["SchemaVersion"] == 2 and trivy["ArtifactType"] == "container_image")
    require(any(t.get("Class") in ("os-pkgs", "lang-pkgs") for t in trivy["Results"]))
    require(
        grype["descriptor"]["name"] == "grype" and syft["descriptor"]["name"] == "syft"
    )
    status = grype["descriptor"]["db"]["status"]
    require(status["valid"] is True and fresh(status["built"], now))
    require(status["built"] == manifest["scans"]["grype.json"]["database"])
    # A scanner's empty matches array is meaningful only with a bound subject.
    image = syft["source"]["metadata"]
    require(image["manifestDigest"] == manifest["digest"])
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", image["imageID"]))
    require(trivy["Metadata"]["ImageID"] == image["imageID"])
    require(any(rows(t.get("Packages", [])) for t in trivy["Results"]))
    for metadata in (image, trivy["Metadata"]["ImageConfig"]):
        require(
            metadata["architecture"] == manifest["arch"] and metadata["os"] == "linux"
        )
    for key in ("imageID", "manifestDigest", "architecture", "os"):
        require(grype["source"]["target"][key] == image[key])
    for name, version in zip(
        SCANS[:3],
        (
            syft["descriptor"]["version"],
            trivy["Trivy"]["Version"],
            grype["descriptor"]["version"],
        ),
        strict=True,
    ):
        require(version == manifest["scans"][name]["version"])
    result = normalize(syft, trivy, grype)
    exploited = {string(x["cveID"]).upper() for x in rows(kev["vulnerabilities"])}
    require(exploited and type(kev["count"]) is int and len(exploited) == kev["count"])
    require(all(re.fullmatch(r"CVE-\d{4}-\d{4,}", cve) for cve in exploited))
    allowed = not result["ignored"]
    for group in result["findings"]:
        for obs in group["observations"]:
            if (
                obs["severity"] not in {"MEDIUM", "LOW", "NEGLIGIBLE"}
                or obs.get("kev")
                or not exploited.isdisjoint(obs["aliases"])
                or not any(re.fullmatch(r"CVE-\d{4}-\d{4,}", i) for i in obs["aliases"])
            ):
                allowed = False
    return allowed, not result["secret_detected"]


def evaluate(root, digest, arch, manifest_sha256, post_copy=False, now=None):
    now = now or datetime.now(timezone.utc)
    gates = dict.fromkeys(CHECKS, "blocked")
    report = {
        "policy": 1,
        "gates": gates,
        "phase": "alias" if post_copy else "copy",
        "eligible": False,
        "publication_authorized": False,
    }
    try:
        require(
            re.fullmatch(r"sha256:[a-f0-9]{64}", digest) and arch in ("amd64", "arm64")
        )
        manifest = read(root, "preflight.json", manifest_sha256)
        require(
            set(manifest)
            == {
                "schema",
                "lock_sha256",
                "family",
                "variant",
                "digest",
                "arch",
                "checks",
                "exceptions",
                "scans",
                "created",
                "repository",
            }
        )
        require(type(manifest["schema"]) is int and manifest["schema"] == 1)
        require(re.fullmatch(r"[a-f0-9]{64}", manifest["lock_sha256"]))
        require(manifest["repository"] == "0basedHuman/opensecure-images")
        require(manifest["digest"] == digest and manifest["arch"] == arch)
        require(fresh(manifest["created"], now))
        family = manifest["family"]
        require(family in FAMILIES)
        require(
            manifest["variant"] == ("minimal" if family == "coder-workspace" else "cpu")
        )
        require(manifest["exceptions"] == [])
        require(
            set(manifest["checks"]) == set(CHECKS) - (set() if post_copy else {"A11"})
        )
        for gate, names in CHECKS.items():
            if gate == "A11" and not post_copy:
                gates[gate] = "pending"
                continue
            if gate == "A08":
                names += (
                    " agent_connected ssh terminal persistence shell"
                    if family == "coder-workspace"
                    else " real_model"
                )
            required = set(names.split())
            evidence = read(root, gate + ".json", manifest["checks"][gate])
            if gate == "A08":
                runtime(root, evidence, manifest, now)
            if (
                evidence["digest"] == digest
                and evidence["arch"] == arch
                and evidence["lock_sha256"] == manifest["lock_sha256"]
                and evidence["gate"] == gate
                and evidence["family"] == family
                and evidence["variant"] == manifest["variant"]
                and set(evidence["checks"]) == required
                and all(evidence["checks"][k] is True for k in required)
            ):
                gates[gate] = "pass"
        safe, clean = scans(root, manifest, now)
        if not safe:
            gates["A05"] = "blocked"
        if not clean:
            gates["A06"] = "blocked"
        report["eligible"] = "blocked" not in gates.values()
    except INVALID:
        gates.update(dict.fromkeys(CHECKS, "blocked"))
        report["error"] = "invalid, missing, stale or mismatched evidence"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--digest", required=True)
    parser.add_argument("--arch", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--post-copy", action="store_true")
    args = parser.parse_args()
    report = evaluate(
        args.directory, args.digest, args.arch, args.manifest_sha256, args.post_copy
    )
    print(json.dumps(report, sort_keys=True))
    print(" ".join(f"{k}={v}" for k, v in report["gates"].items()), file=sys.stderr)
    print("Offline preflight only. Publication disabled.", file=sys.stderr)
    return 0 if report["eligible"] else 1


if __name__ == "__main__":
    sys.exit(main())
