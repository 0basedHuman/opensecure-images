"""Read-only discovery, digest rescanning and reproducibility checks."""

import json
import subprocess
import sys
from pathlib import Path

from jsonschema import ValidationError

from images.adapters import dispatch
from images.catalog import DIGEST, Schema, load, read
from images.discovery import context_hash, reconcile, resolve

ERRORS = (
    KeyError,
    ValueError,
    TypeError,
    RuntimeError,
    OSError,
    subprocess.SubprocessError,
    ValidationError,
)

SCHEDULES = {
    "17 */6 * * *": "discover",
    "37 2 * * *": "rescan",
    "47 4 * * 0": "rebuild",
}


def check(task, catalog, supported):
    task = SCHEDULES.get(task, task)
    if task not in {"validate", *SCHEDULES.values()}:
        raise ValueError("invalid operation")
    if not isinstance(supported, dict) or not supported.keys() <= catalog.keys():
        raise ValueError("invalid release index")
    for key, platforms in supported.items():
        if not isinstance(platforms, dict) or not platforms:
            raise ValueError("missing platforms")
        if set(platforms) != set(catalog[key].intent["architectures"]):
            raise ValueError("platform drift")
        for digest in platforms.values():
            Schema(DIGEST).validate(digest)
    jobs = supported if task == "rescan" else catalog
    result = {}
    for key in jobs:
        variant = catalog[key]
        try:
            if task == "discover":
                changes = reconcile(variant.lock, resolve(variant))
                result[key] = {"changes": changes, "review_required": bool(changes)}
                continue
            context = context_hash(key)
            variant.checked(context)
            if task == "validate":
                result[key] = "validated"
                continue
            output = {}
            for arch in variant.intent["architectures"]:
                if task == "rescan":
                    digest = supported[key][arch]
                    dispatch("rescan", variant, context, arch, digest)
                else:
                    digest = dispatch("build", variant, context, arch, None)["digest"]
                    # Require a separate, independently rebuilt platform image.
                    dispatch("reproduce", variant, context, arch, digest)
                output[arch] = digest
            result[key] = output
        except ERRORS as error:
            # Isolate one failed variant without printing logs from untrusted inputs.
            result[key] = {"blocked": type(error).__name__}
    status = "ok" if jobs else "no-targets"
    if any(isinstance(row, dict) and "blocked" in row for row in result.values()):
        status = "blocked"
    return {"operation": task, "status": status, "results": result}


def main():
    try:
        (task,) = sys.argv[1:]
        report = check(task, load(), read(Path(".github/supported.json")))
    except ERRORS as error:
        report = {"status": "blocked", "error": type(error).__name__}
    print(json.dumps(report, sort_keys=True))
    return int(report["status"] == "blocked")


if __name__ == "__main__":
    sys.exit(main())
