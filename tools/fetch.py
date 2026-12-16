"""Fetch a previously recorded upstream subject anonymously into an empty directory."""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

from tools.transport import verify

REPOS = {
    "coder": "codercom/example-minimal",
    "llama-cpp": "ghcr.io/ggml-org/llama.cpp",
    "docling-serve": "quay.io/docling-project/docling-serve-cpu",
    "infinity": "ghcr.io/michaelfeil/infinity_v3",
    "speaches": "ghcr.io/speaches-ai/speaches",
    "xinference": "xprobe/xinference",
}


def fetch(name):
    root = Path(".private").resolve()
    repo = REPOS[name]
    record = json.loads((Path("docs/baseline") / (name + ".json")).read_text())
    for field in ("index", "digest"):
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", record[field]):
            raise ValueError("invalid pin")
    if (
        not record["reference"].startswith(repo + ":")
        or record["platform"] != "linux/amd64"
    ):
        raise ValueError("unexpected upstream")
    p = root / "raw" / name
    p.mkdir(parents=True, exist_ok=False)
    anon = root / "anonymous"
    anon.mkdir(exist_ok=True)

    def crane(*args):
        return subprocess.check_output(
            ["crane", *args],
            cwd=p,
            timeout=900,
            text=True,
            env={
                "PATH": os.environ["PATH"],
                "DOCKER_CONFIG": str(anon),
                "HOME": str(anon),
            },
        )

    if (
        crane(
            "digest", "--platform", "linux/amd64", repo + "@" + record["index"]
        ).strip()
        != record["digest"]
    ):
        raise ValueError("wrong index membership")
    crane("pull", "--format", "oci", repo + "@" + record["digest"], "oci")
    verify(p / "oci", record["digest"], "amd64")
    for key in ("index", "digest", "reference"):
        (p / ("ref" if key == "reference" else key)).write_text(record[key] + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("family", choices=REPOS)
    fetch(parser.parse_args().family)
