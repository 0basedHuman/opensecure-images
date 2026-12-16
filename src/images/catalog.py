"""The strict JSON subset of YAML avoids implicit dates, aliases and YAML tags."""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator as Schema


def record(**fields):
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }


def string(pattern):
    return {
        "type": "string",
        "maxLength": 240,
        "pattern": r"^(?:" + pattern + r")(?![\s\S])",
    }


def many(item, minimum=1):
    return {
        "type": "array",
        "items": item,
        "minItems": minimum,
        "maxItems": 128,
        "uniqueItems": True,
    }


def number(maximum):
    return {"type": "integer", "minimum": 1, "maximum": maximum}


NAME = string("[a-z][a-z0-9]*(-[a-z0-9]+)*")
ATOM = string("[a-zA-Z0-9][a-zA-Z0-9_+-]*([.][a-zA-Z0-9_+-]+)*")
TAG = string("[a-zA-Z0-9][a-zA-Z0-9_+-]*([.][a-zA-Z0-9_+-]+)*")
REF = string(
    r"(docker\.io|quay\.io|ghcr\.io|cgr\.dev)(/[a-z0-9]+([._-][a-z0-9]+)*)+:[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}"
)
ARCH = {"enum": ["arm64", "amd64"]}
DIGEST = string("sha256:[a-f0-9]{64}")
PATH = string("(/[a-zA-Z0-9_-]+([.][a-zA-Z0-9_-]+)*)+")
MANIFEST = Schema(
    record(
        id=NAME,
        family=NAME,
        variant=NAME,
        repo=string("[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+([.][a-zA-Z0-9_-]+)*"),
        selection={"enum": ["stable-release", "snapshot"]},
        upstream=REF,
        base=REF,
        toolchain=REF,
        license=ATOM,
        redistribution={"enum": ["pending", "reviewed"]},
        engine={"enum": ["buildkit", "apko"]},
        abi=ATOM,
        architectures=many(ARCH),
        dependencies=many(
            record(
                name=ATOM,
                version=ATOM,
                url=string(
                    r"https://(github\.com|deb\.debian\.org|files\.pythonhosted\.org|packages\.wolfi\.dev)(/[a-zA-Z0-9_+-]+([.][a-zA-Z0-9_+-]+)*)+"
                ),
                checksum=DIGEST,
            ),
            0,
        ),
        runtime=record(
            entrypoint=PATH,
            user=string("[1-9][0-9]{0,8}:[1-9][0-9]{0,8}"),
            ports=many(number(65535), 0),
            writable=many(PATH, 0),
            environment=many(string("[A-Z][A-Z_0-9]*"), 0),
            capabilities={"const": []},
        ),
        tests=record(required=many(NAME), optional=many(NAME, 0)),
        fips={"const": "disabled"},
        owners=many(ATOM),
        support=NAME,
        eol=string("[0-9]{4}-[0-9]{2}-[0-9]{2}"),
        schedule={"const": "6h"},
        resources=record(
            cpu=number(16), memoryMiB=number(32768), timeoutSeconds=number(3600)
        ),
        eligibility={"enum": ["disabled", "candidate"]},
    )
)
IMAGE = record(
    reference=REF, index=DIGEST, platforms=many(record(arch=ARCH, digest=DIGEST))
)
LOCK = Schema(
    record(
        id=NAME,
        intent=DIGEST,
        dependencies=MANIFEST.schema["properties"]["dependencies"],
        context=DIGEST,
        source=string("[0-9a-f]{40}"),
        version=TAG,
        upstream=IMAGE,
        base=IMAGE,
        toolchain=IMAGE,
    )
)


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate key")
    return data


def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
        raise ValueError("invalid catalog file")
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def digest(data):
    return (
        "sha256:"
        + hashlib.sha256(
            json.dumps(
                data, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()
        ).hexdigest()
    )


def require_stable(tag):
    Schema(TAG).validate(tag)
    if not re.fullmatch(r"v?(?:0|[1-9][0-9]*)(?:[.](?:0|[1-9][0-9]*)){2}", tag):
        raise ValueError("unsupported stable version")


@dataclass(frozen=True)
class Variant:
    intent: dict
    lock: dict | None

    def current(self):
        if date.fromisoformat(self.intent["eol"]) <= datetime.now(timezone.utc).date():
            raise ValueError("support expired")

    def checked(self, context):
        self.current()
        if (
            not self.lock
            or self.lock["intent"] != digest(self.intent)
            or self.lock["dependencies"] != self.intent["dependencies"]
            or self.lock["context"] != context
        ):
            raise ValueError("missing lock or drift")
        if (
            self.intent["selection"] == "snapshot"
            and self.lock["version"] != "snapshot-" + self.lock["source"]
        ):
            raise ValueError("wrong snapshot")
        if self.intent["selection"] == "stable-release":
            require_stable(self.lock["version"])
        if any(
            self.intent[k] != self.lock[k]["reference"]
            for k in ("base", "upstream", "toolchain")
        ):
            raise ValueError("wrong reference")
        for key in ("base", "upstream", "toolchain"):
            if sorted(self.intent["architectures"]) != sorted(
                x["arch"] for x in self.lock[key]["platforms"]
            ):
                raise ValueError("platform mismatch")
        return self.lock


def load(root=Path("catalog")):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("missing catalog")
    result = {}
    for path in sorted(root.iterdir()):
        if path.name == "README.md" or path.name.endswith(".lock.json"):
            continue
        data = read(path)
        MANIFEST.validate(data)
        key = data["id"]
        if (
            path.name != key + ".yaml"
            or key in result
            or key != data["family"] + "-" + data["variant"]
        ):
            raise ValueError("unexpected variant")
        date.fromisoformat(data["eol"])
        names = [x["name"] for x in data["dependencies"]]
        if len(set(names)) != len(names) or set(data["tests"]["required"]) & set(
            data["tests"]["optional"]
        ):
            raise ValueError("ambiguous contract")
        lockfile = root / (key + ".lock.json")
        lock = None
        if lockfile.exists() or lockfile.is_symlink():
            lock = read(lockfile)
            LOCK.validate(lock)
            if lock["id"] != key:
                raise ValueError("wrong lock")
        result[key] = Variant(data, lock)
    if any(
        p.name.removesuffix(".lock.json") not in result
        for p in root.glob("*.lock.json")
    ):
        raise ValueError("orphan lock")
    return result
