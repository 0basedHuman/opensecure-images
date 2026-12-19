"""Replay a single upstream measurement in a fresh Linux amd64 checkout."""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryFile

from tools.fetch import REPOS

# GitHub REST release asset digests, independently checked against downloaded bytes.
PINS = {
    "crane": (
        "google/go-containerregistry/releases/download/v0.22.1/go-containerregistry_Linux_x86_64.tar.gz",
        "0ab7a1d6932a213aed964ce97666c3077fe691c8606413674a8b3e0b9ec4cda0",
    ),
    "syft": (
        "anchore/syft/releases/download/v1.57.2/syft_1.57.2_linux_amd64.tar.gz",
        "ad92bd3ec1b94a3df01d4d0aec199afa9c42b72e86da436ff5f837914d32706b",
    ),
    "grype": (
        "anchore/grype/releases/download/v0.122.1/grype_0.122.1_linux_amd64.tar.gz",
        "f1ba7e2917ee1395618de20a98da0aa7c0fb1788927797651047c50502a37538",
    ),
    "trivy": (
        "aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz",
        "c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6",
    ),
}
KEV = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"


def run(*argv, env, output=subprocess.DEVNULL):
    subprocess.run(
        argv,
        check=True,
        timeout=1900,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=output,
        stderr=subprocess.DEVNULL,
    )


def download(url, file, env):
    run(
        "/usr/bin/curl",
        "-q",
        "--fail",
        "--silent",
        "--location",
        "--proto",
        "=https",
        "--max-redirs",
        "4",
        "--max-filesize",
        "67108864",
        "--max-time",
        "180",
        url,
        env=env,
        output=file,
    )


def install(archive, target, expected):
    archive.seek(0)
    if hashlib.sha256(archive.read()).hexdigest() != expected:
        raise ValueError("archive hash mismatch")
    archive.seek(0)
    with tarfile.open(fileobj=archive, mode="r:gz") as tar:
        (entry,) = [m for m in tar if m.name == target.name]
        if not entry.isfile() or not 0 < entry.size <= 512 * 1024**2:
            raise ValueError("invalid binary")
        with tar.extractfile(entry) as source, target.open("xb") as out:
            shutil.copyfileobj(source, out)
    target.chmod(0o500)


def summary(family):
    data = json.loads((Path("docs/baseline") / (family + ".json")).read_bytes())
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", data["digest"]):
        raise ValueError("invalid digest")
    result = {"family": family, "digest": data["digest"], "scope": "upstream only"}
    for key in ("package_records", "advisory_package_groups", "kev_alias_matches"):
        if type(data[key]) is not int or data[key] < 0:
            raise ValueError("invalid measurement")
        result[key] = data[key]
    for tool in ("syft", "trivy", "grype"):
        step = data["steps"][tool]
        if (
            type(step["exit"]) is not int
            or step["exit"] != 0
            or step["digest"] != data["digest"]
        ):
            raise ValueError("scanner failure")
        result[tool + "_exit"] = step["exit"]
    for file in (
        "sbom.syft.json",
        "sbom.spdx.json",
        "sbom.cdx.json",
        "grype.json",
        "trivy.json",
    ):
        value = data["sha256"][file]
        if not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError("invalid evidence digest")
        result[file + "_sha256"] = value
    return result


def execute(family):
    if family is not None and family not in REPOS:
        raise ValueError("unknown family")
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("Linux amd64 required")
    root = Path(".private")
    root.mkdir(mode=0o700)
    root = root.resolve()
    binaries = root / "bin"
    binaries.mkdir()
    (root / "anonymous").mkdir()
    env = {
        "PATH": f"{binaries}:/usr/bin:/bin",
        "HOME": str(root / "anonymous"),
        "DOCKER_CONFIG": str(root / "anonymous"),
        "TRIVY_CACHE_DIR": str(root / "trivy"),
        "GRYPE_DB_CACHE_DIR": str(root / "grype"),
        "GRYPE_CHECK_FOR_APP_UPDATE": "false",
    }
    for tool in PINS if family else ["crane"]:
        print("Checking", tool, flush=True)
        path, sha = PINS[tool]
        with TemporaryFile() as file:
            download("https://github.com/" + path, file, env)
            install(file, binaries / tool, sha)
    if family is None:
        return
    print("Fetching CISA KEV", flush=True)
    with (root / "kev.json").open("xb") as file:
        download(KEV, file, env)
    for flag in ("--download-db-only", "--download-java-db-only"):
        print("Refreshing Trivy", flag, flush=True)
        run("trivy", "image", flag, env=env)
    print("Refreshing Grype", flush=True)
    run("grype", "db", "update", env=env)
    for module in ("tools.fetch", "tools.baseline", "tools.summarize"):
        print("Running", module, flush=True)
        run(sys.executable, "-m", module, family, env=env)
    print(json.dumps(summary(family), sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--family", choices=REPOS)
    selection.add_argument("--crane-only", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        execute(args.family)
    except subprocess.CalledProcessError as exc:
        print("Blocked, subprocess exit", exc.returncode)
        return 1
    except (
        OSError,
        tarfile.TarError,
        ValueError,
        TypeError,
        KeyError,
        subprocess.TimeoutExpired,
    ) as exc:
        print("Blocked", type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
