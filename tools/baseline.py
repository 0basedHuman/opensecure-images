"""Scan an anonymous, digest-pinned upstream OCI layout. Never run image code."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from tools.transport import verify

ROOT = Path(".private").resolve()
ENV = {
    "PATH": os.environ["PATH"],
    "HOME": str(ROOT / "anonymous"),
    "DOCKER_CONFIG": str(ROOT / "anonymous"),
    "GRYPE_DB_AUTO_UPDATE": "false",
    "GRYPE_DB_CACHE_DIR": str(ROOT / "grype"),
    "TRIVY_CACHE_DIR": str(ROOT / "trivy"),
    "SYFT_CHECK_FOR_APP_UPDATE": "false",
    "GRYPE_CHECK_FOR_APP_UPDATE": "false",
}


OUTPUTS = {
    "syft": ["sbom.syft.json", "sbom.spdx.json", "sbom.cdx.json"],
    "trivy": ["trivy.json"],
    "grype": ["grype.json"],
}


def fingerprint(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot(step):
    paths = {
        "syft": [],
        "trivy": ["trivy/db/trivy.db", "trivy/java-db/trivy-java.db"],
        "grype": ["grype/6/vulnerability.db"],
    }[step]
    state = {
        "binary": fingerprint(Path(shutil.which(step))),
        "feeds": {f: fingerprint(ROOT / f) for f in paths},
    }
    if step == "trivy":
        state["metadata"] = {
            kind: json.loads((ROOT / "trivy" / kind / "metadata.json").read_bytes())
            for kind in ("db", "java-db")
        }
    return state


def fresh_directory(directory):
    # Refuse in-place retries. Keep every failed and historical attempt intact.
    for files in OUTPUTS.values():
        for file in files:
            if (directory / file).exists() or (directory / file).is_symlink():
                raise FileExistsError(
                    "prior reports present, start a fresh evidence directory"
                )
    (directory / "attempt").mkdir()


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
    verify(directory / "oci", digest, "amd64")
    fresh_directory(directory)
    steps = {
        "syft": "syft scan oci-dir:oci -q -o syft-json=sbom.syft.json -o spdx-json=sbom.spdx.json -o cyclonedx-json=sbom.cdx.json",
        "trivy": "trivy image --input oci --offline-scan --skip-db-update --skip-java-db-update --skip-check-update --scanners vuln --quiet --format json --output trivy.json",
        "grype": "grype sbom:sbom.syft.json -q -o json --file grype.json",
    }
    for step, command in steps.items():
        result = directory / (step + ".status")
        before = snapshot(step)
        with (directory / (step + ".log")).open("w") as log:
            try:
                code = subprocess.run(
                    command.split(),
                    check=False,
                    env=ENV,
                    cwd=directory,
                    timeout=600,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                ).returncode
            except subprocess.TimeoutExpired:
                code = 124
        outputs = {
            f: fingerprint(directory / f)
            for f in OUTPUTS[step]
            if (directory / f).is_file()
        }
        if not code and (
            len(outputs) != len(OUTPUTS[step]) or before != snapshot(step)
        ):
            code = 125
        result.write_text(
            json.dumps(
                {
                    "exit": code,
                    "inputs": before,
                    "outputs": outputs,
                    "command": command,
                    "digest": digest,
                    "at": datetime.now(timezone.utc).isoformat(),
                }
            )
        )
        print(name, step, code, flush=True)
        if step == "syft" and code:
            return False
    verify(directory / "oci", digest, "amd64")
    return all(
        json.loads((directory / (s + ".status")).read_text())["exit"] == 0
        for s in steps
    )


if __name__ == "__main__":
    results = [scan(n) for n in sys.argv[1:]]
    sys.exit(int(not results or not all(results)))
