"""Scan an anonymous, digest-pinned upstream OCI layout. Never run image code."""

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(".private").resolve()
os.environ.update(
    DOCKER_CONFIG=str(ROOT / "anonymous"),
    GRYPE_DB_AUTO_UPDATE="false",
    GRYPE_DB_CACHE_DIR=str(ROOT / "grype"),
    TRIVY_CACHE_DIR=str(ROOT / "trivy"),
    SYFT_CHECK_FOR_APP_UPDATE="false",
    GRYPE_CHECK_FOR_APP_UPDATE="false",
)


def scan(name):
    directory = ROOT / "raw" / name
    if name not in {
        "coder",
        "llama-cpp",
        "infinity",
        "docling-serve",
        "speaches",
        "xinference",
    }:
        raise ValueError("unknown family")
    digest = (directory / "digest").read_text().strip()
    (manifest,) = json.loads((directory / "oci/index.json").read_text())["manifests"]
    if manifest["digest"] != digest:
        raise ValueError("digest substitution")
    steps = {
        "syft": "syft scan oci-dir:oci -q -o syft-json=sbom.syft.json -o spdx-json=sbom.spdx.json -o cyclonedx-json=sbom.cdx.json",
        "trivy": "trivy image --input oci --offline-scan --skip-db-update --skip-java-db-update --skip-check-update --scanners vuln --quiet --format json --output trivy.json",
        "grype": "grype sbom:sbom.syft.json -q -o json --file grype.json",
    }
    for step, command in steps.items():
        result = directory / (step + ".status")
        if result.exists() and json.loads(result.read_text())["exit"] == 0:
            continue
        with (directory / (step + ".log")).open("w") as log:
            try:
                code = subprocess.run(
                    command.split(),
                    check=False,
                    cwd=directory,
                    timeout=600,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                ).returncode
            except subprocess.TimeoutExpired:
                code = 124
        result.write_text(
            json.dumps(
                {
                    "exit": code,
                    "command": command,
                    "digest": digest,
                    "at": datetime.now(timezone.utc).isoformat(),
                }
            )
        )
        print(name, step, code, flush=True)
    return all(
        json.loads((directory / (s + ".status")).read_text())["exit"] == 0
        for s in steps
    )


if __name__ == "__main__":
    results = [scan(n) for n in sys.argv[1:]]
    sys.exit(int(not results or not all(results)))
