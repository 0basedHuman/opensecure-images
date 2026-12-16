"""Offline policy fixtures only. No scanner, signature or runtime claims."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from policies.normalize import normalize, parse
from policies.release import CHECKS, SCANS, evaluate

DIGEST = "sha256:" + "1" * 64
STAMP = "2026-01-01T00:00:00Z"
CVE = "CVE-2026-1111"


class Preflight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subject = {
            "digest": DIGEST,
            "arch": "amd64",
            "family": "coder-workspace",
            "variant": "minimal",
        }
        subject["lock_sha256"] = "c" * 64
        self.manifest = dict(
            subject,
            schema=1,
            created=STAMP,
            repository="0basedHuman/opensecure-images",
            checks={},
            scans={},
            exceptions=[],
        )
        self.runtime = dict(
            subject,
            run_id="123",
            run_attempt="2",
            completed=STAMP,
            passed=True,
            cleanup=True,
        )
        self.junit = (
            f'<testsuite run_id="123" run_attempt="2" digest="{DIGEST}" arch="amd64" tests="1" failures="0">'
            '<testcase name="agent-restart"/></testsuite>'
        )
        self.files = {}
        for gate, names in CHECKS.items():
            if gate == "A08":
                names += " agent_connected ssh terminal persistence shell"
            self.files[gate + ".json"] = dict(
                subject, gate=gate, checks=dict.fromkeys(names.split(), True)
            )
        for name in SCANS:
            self.manifest["scans"][name] = {
                "version": "fixture",
                "exit": 0,
                "completed": STAMP,
                "database": STAMP,
            }
        self.package = {
            "name": "demo",
            "version": "1",
            "type": "deb",
            "purl": "pkg:deb/demo@1",
        }
        self.target = {"Target": "fixture", "Class": "os-pkgs", "Vulnerabilities": []}
        self.files["sbom.syft.json"] = {
            "descriptor": {"name": "syft"},
            "artifacts": [self.package],
        }
        self.files["trivy.json"] = {
            "SchemaVersion": 2,
            "ArtifactType": "container_image",
            "Results": [self.target],
        }
        self.files["grype.json"] = {"descriptor": {"name": "grype"}, "matches": []}
        self.files["grype.json"]["descriptor"]["db"] = {
            "status": {"built": STAMP, "valid": True}
        }
        self.files["kev.json"] = {"count": 1, "vulnerabilities": [{"cveID": CVE}]}

        image = {
            "architecture": "amd64",
            "os": "linux",
            "imageID": "sha256:" + "b" * 64,
            "manifestDigest": DIGEST,
        }
        self.files["sbom.syft.json"]["source"] = {"metadata": image}
        self.files["grype.json"]["source"] = {"target": dict(image)}
        self.files["trivy.json"]["Metadata"] = {
            "ImageConfig": image,
            "ImageID": image["imageID"],
        }
        self.target["Packages"] = [self.package]
        self.files["trivy.json"]["Trivy"] = {"Version": "fixture"}
        for name in ("sbom.syft.json", "grype.json"):
            self.files[name]["descriptor"]["version"] = "fixture"

    def test_grype_embedded_status(self):
        db = self.files["grype.json"]["descriptor"]["db"]
        for status in (
            {},
            {"valid": 1, "built": STAMP},
            {"valid": False, "built": STAMP},
            {"valid": True, "built": "2025-12-31T23:59:00Z"},
            {"valid": True, "built": "2025-01-01T00:00:00Z"},
        ):
            db["status"] = status
            self.assertFalse(self.decision()["eligible"])

    def test_runtime_subject(self):
        for key, value in (
            ("run_id", "999"),
            ("run_attempt", "1"),
            ("cleanup", False),
            ("passed", 1),
            ("digest", "wrong"),
            ("arch", "arm64"),
            ("completed", "2025-01-01T00:00:00Z"),
        ):
            before = self.runtime[key]
            self.runtime[key] = value
            self.assertFalse(self.decision()["eligible"])
            self.runtime[key] = before

    def test_junit(self):
        good = self.junit
        for bad in (
            "",
            "<",
            "<!DOCTYPE foo>" + good,
            good.replace("123", "124"),
            good.replace("agent-restart", "demo"),
            good.replace("amd64", "arm64"),
            good.replace(DIGEST, "wrong"),
            good.replace('failures="0"', 'failures="1"'),
            good.replace("/>", "><skipped/></testcase>"),
            good.replace("/>", "><failure/></testcase>"),
        ):
            self.junit = bad
            self.assertFalse(self.decision()["eligible"])
        self.junit = good
        sha = self.seal()
        (self.root / "junit.xml").write_text(good + " ")
        self.assertFalse(self.decision(sha=sha)["eligible"])
        sha = self.seal()
        (self.root / "runtime-report.json").unlink()
        self.assertFalse(self.decision(sha=sha)["eligible"])

    def test_empty_and_wrong_image(self):
        self.target["Packages"] = []
        self.assertFalse(self.decision()["eligible"])
        self.target["Packages"] = [self.package]
        self.files["grype.json"]["source"]["target"]["imageID"] = "sha256:" + "c" * 64
        self.assertFalse(self.decision()["eligible"])
        self.files["grype.json"]["source"]["target"]["imageID"] = "sha256:" + "b" * 64
        self.files["grype.json"]["source"]["target"]["manifestDigest"] = (
            "sha256:" + "b" * 64
        )
        self.assertFalse(self.decision()["eligible"])
        self.files["grype.json"] = {"matches": []}
        self.assertFalse(self.decision()["eligible"])

    def write(self, name, data):
        raw = json.dumps(data).encode()
        (self.root / name).write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def seal(self):
        raw = self.junit.encode()
        (self.root / "junit.xml").write_bytes(raw)
        self.runtime["junit_sha256"] = hashlib.sha256(raw).hexdigest()
        self.files["A08.json"].update(
            run_id="123",
            run_attempt="2",
            runtime_sha256=self.write("runtime-report.json", self.runtime),
        )
        for name, data in self.files.items():
            sha = self.write(name, data)
            if name in SCANS:
                self.manifest["scans"][name]["sha256"] = sha
            else:
                self.manifest["checks"][name[:-5]] = sha
        return self.write("preflight.json", self.manifest)

    def decision(self, post=True, arch="amd64", sha=None):
        from datetime import datetime, timezone

        return evaluate(
            self.root,
            DIGEST,
            arch,
            sha or self.seal(),
            post,
            datetime(2026, 1, 1, 3, tzinfo=timezone.utc),
        )

    def test_copy_and_alias(self):
        self.assertTrue(self.decision()["eligible"])
        self.assertFalse(self.decision()["publication_authorized"])
        del self.files["A11.json"]
        del self.manifest["checks"]["A11"]
        self.assertTrue(self.decision(False)["eligible"])
        self.assertFalse(self.decision()["eligible"])

    def test_all_requirements_mandatory(self):
        for name, data in self.files.items():
            for key in data.get("checks", {}):
                with self.subTest(file=name, check=key):
                    data["checks"][key] = False
                    self.assertFalse(self.decision()["eligible"])
                    data["checks"][key] = True

    def test_untrusted_subject(self):
        self.assertFalse(self.decision(arch="arm64")["eligible"])
        for key, value in (
            ("variant", "gpu"),
            ("variant", "fips"),
            ("repository", "fork"),
            ("exceptions", [{"expires": "2020-01-01"}]),
            ("exceptions", [{}]),
            ("digest", "sha256:" + "2" * 64),
        ):
            original = self.manifest[key]
            self.manifest[key] = value
            self.assertFalse(self.decision()["eligible"])
            self.manifest[key] = original
        self.files["A08.json"]["digest"] = "wrong"
        self.assertFalse(self.decision()["eligible"])

    def test_scan_metadata(self):
        for name in SCANS:
            meta = self.manifest["scans"][name]
            for key, bad in [
                ("exit", 1),
                ("completed", "2040-01-01T00:00:00Z"),
                ("completed", "2025-01-01T00:00:00Z"),
                ("version", ""),
            ]:
                original = meta[key]
                meta[key] = bad
                self.assertFalse(self.decision()["eligible"])
                meta[key] = original
        self.manifest["scans"]["trivy.json"]["database"] = "2024-01-01T00:00:00Z"
        self.assertFalse(self.decision()["eligible"])

    def test_substitution(self):
        sha = self.seal()
        self.write("trivy.json", {})
        self.assertFalse(self.decision(sha=sha)["eligible"])
        with self.assertRaises(ValueError):
            parse('{"exit":1,"exit":0}')

    def test_secret(self):
        self.target["Secrets"] = [{"Match": "test-only"}]
        result = self.decision()
        self.assertEqual(result["gates"]["A06"], "blocked")
        self.assertNotIn("test-only", json.dumps(result))

    def test_inventory_loss(self):
        self.files["sbom.syft.json"]["artifacts"] = []
        self.assertFalse(self.decision()["eligible"])

    def test_vulnerabilities(self):
        row = {
            "VulnerabilityID": CVE,
            "PkgName": "demo",
            "InstalledVersion": "1",
            "PkgIdentifier": {"PURL": self.package["purl"]},
            "Severity": "LOW",
        }
        self.target["Vulnerabilities"].append(row)
        self.assertFalse(self.decision()["eligible"])
        row["VulnerabilityID"] = "CVE-2026-9999"
        self.assertTrue(self.decision()["eligible"])
        for severity in ("HIGH", "CRITICAL", "UNKNOWN"):
            row["Severity"] = severity
            self.assertFalse(self.decision()["eligible"])
        row["Severity"] = "LOW"
        self.files["grype.json"]["matches"].append(
            {
                "vulnerability": {"id": "GHSA-demo", "severity": "High"},
                "relatedVulnerabilities": [{"id": row["VulnerabilityID"]}],
                "artifact": self.package,
            }
        )
        findings = normalize(*(self.files[name] for name in SCANS[:3]))["findings"]
        self.assertEqual(len(findings), 1)
        self.assertTrue(findings[0]["severity_disagreement"])
        self.assertFalse(self.decision()["eligible"])
