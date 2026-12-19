"""Read-only drift detection for investigated upstream images, including unqualified ones."""

import json
import re
import subprocess
import sys
from pathlib import Path

from jsonschema import ValidationError

from images.catalog import DIGEST, REF, Schema, read
from images.discovery import resolve_image
from tools.fetch import REPOS


def check(name, record):
    repo = REPOS[name]
    reference = record["reference"]
    if not reference.startswith(repo + ":") or record["platform"] != "linux/amd64":
        raise ValueError("unexpected upstream")
    if not re.fullmatch(
        "[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", reference[len(repo) + 1 :]
    ):
        raise ValueError("invalid tag")
    for key in ("index", "digest"):
        Schema(DIGEST).validate(record[key])
    if "." not in repo.split("/")[0]:
        reference = "docker.io/" + reference
    Schema(REF).validate(reference)
    observed = resolve_image(reference, ["amd64"])
    newer = {"index": observed["index"], "digest": observed["platforms"][0]["digest"]}
    changed = [key for key in newer if newer[key] != record[key]]
    return {"status": "review" if changed else "unchanged", "changes": changed, **newer}


def main():
    results = {}
    for name in REPOS:
        try:
            results[name] = check(name, read(Path("docs/baseline") / (name + ".json")))
        except (
            ValueError,
            TypeError,
            KeyError,
            OSError,
            ValidationError,
            subprocess.SubprocessError,
        ) as exc:
            results[name] = {"status": "blocked", "error": type(exc).__name__}
    print(json.dumps({"upstream_only": results}, sort_keys=True))
    return int(any(row["status"] == "blocked" for row in results.values()))


if __name__ == "__main__":
    sys.exit(main())
