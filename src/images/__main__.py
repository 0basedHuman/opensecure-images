import argparse
import json
import subprocess
import sys
import uuid
from pathlib import Path

from jsonschema import ValidationError

from .adapters import dispatch
from .catalog import DIGEST, Schema, digest, load, read
from .discovery import context_hash, reconcile, require_stable, resolve

ALL = ("validate", "discover", "report", "plan")
SINGLE = ("resolve", "build", "test", "scan", "rescan", "compare", "verify", "promote")


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=ALL + SINGLE)
    parser.add_argument("id", nargs="?")
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--digest")
    parser.add_argument("--arch", choices=["arm64", "amd64"])
    parser.add_argument("--manifest-sha256")
    args = parser.parse_args()
    if args.command in SINGLE and not args.id:
        parser.error("variant ID required")
    return args


def normalized(path):
    if not path or not path.is_dir():
        raise ValueError("missing evidence")
    return json.loads(
        subprocess.run(
            [sys.executable, "-m", "policies.normalize", str(path.resolve())],
            capture_output=True,
            check=True,
            timeout=120,
        ).stdout
    )


def delta(left, right):
    changes = {}
    for key, fields in [
        ("packages", ("name", "version", "purl", "type")),
        ("findings", ("name", "version", "purl", "id")),
    ]:

        def index(report, key=key, fields=fields):
            return {
                json.dumps({f: item[f] for f in fields}, sort_keys=True)
                for item in report[key]
            }

        a, b = index(left), index(right)
        changes[key] = {
            "only_baseline": [json.loads(x) for x in sorted(a - b)],
            "only_candidate": [json.loads(x) for x in sorted(b - a)],
        }
    return changes


def bind(v, directory):
    lock = Path("catalog") / (v.intent["id"] + ".lock.json")
    manifest = read(directory / "preflight.json")
    if (
        v.intent["redistribution"] != "reviewed"
        or v.intent["eligibility"] != "candidate"
    ):
        raise ValueError("ineligible")
    if (
        any(manifest[k] != v.intent[k] for k in ("family", "variant"))
        or digest(read(lock)) != digest(v.lock)
        or manifest["lock_sha256"] != digest(v.lock).removeprefix("sha256:")
    ):
        raise ValueError("wrong evidence context")


def execute(args, v):
    data = v.intent
    cmd = args.command
    if cmd == "report":
        return {
            "eligibility": data["eligibility"],
            "locked": v.lock is not None,
            "eol": data["eol"],
        }
    if cmd in ("resolve", "discover"):
        new = resolve(v)
        changed = reconcile(v.lock, new)
        return {
            "changes": changed,
            "proposal": new if changed or cmd == "resolve" else None,
        }
    context = context_hash(data["id"])
    lock = v.checked(context)
    if data["selection"] == "stable-release":
        require_stable(lock["version"])
    if cmd == "validate":
        return "locked"
    if cmd == "plan":
        return {
            "engine": data["engine"],
            "platforms": lock["base"]["platforms"],
            "version": lock["version"],
            "tests": data["tests"],
            "eligibility": data["eligibility"],
        }
    if cmd == "compare":
        left, right = normalized(args.baseline), normalized(args.directory)
        return {
            "delta": delta(left, right),
            "baseline": left,
            "candidate": right,
            "matched": False,
        }
    if cmd in ("verify", "promote"):
        Schema(DIGEST).validate(args.digest)
        if (
            not args.directory
            or args.arch not in data["architectures"]
            or not args.manifest_sha256
        ):
            raise ValueError("missing trusted inputs")
        bind(v, args.directory)
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "policies.release",
                str(args.directory.resolve()),
                "--digest",
                args.digest,
                "--arch",
                args.arch,
                "--manifest-sha256",
                args.manifest_sha256,
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        return {"preflight": json.loads(result.stdout), "promotion": "disabled"}
    return dispatch(cmd, v, context, args.arch, args.digest)


def main():
    args = arguments()
    log = {"command": args.command, "run": str(uuid.uuid4())}
    try:
        variants = load()
        keys = [args.id] if args.id else variants
        results = {key: execute(args, variants[key]) for key in keys}
    except (
        KeyError,
        IndexError,
        TypeError,
        ValueError,
        OSError,
        RuntimeError,
        ValidationError,
        subprocess.SubprocessError,
    ) as exc:
        print(json.dumps(dict(log, status="blocked", error=type(exc).__name__)))
        return 1
    print(json.dumps(dict(log, status="ok", results=results), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
