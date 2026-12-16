"""Check a separately reviewed G00 decision before invoking the builder."""

import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .catalog import DIGEST, Schema, digest, read


def qualify(stage, reviewed):
    key = stage.variant.intent["id"]
    record = read(Path("research") / f"{key}-{stage.arch}.json")
    if digest(record) != reviewed or record["equivalent"] is not False:
        raise ValueError("unreviewed opportunity or existing equivalent")
    if (
        record["variant"] != key
        or record["arch"] != stage.arch
        or record["lock"] != stage.lock_hash
        or record["baseline"] != stage.reference("upstream")
    ):
        raise ValueError("wrong opportunity context")
    observed = datetime.fromisoformat(record["surveyed"].replace("Z", "+00:00"))
    if not timedelta() <= datetime.now(timezone.utc) - observed <= timedelta(days=30):
        raise ValueError("stale survey")
    if set(record["evidence"]) != {
        "need",
        "gap",
        "improvement",
        "rights",
        "cost",
        "contribution",
        "survey",
        "inventory",
        "runtime",
    }:
        raise ValueError("missing opportunity evidence")
    for value in record["evidence"].values():
        Schema(DIGEST).validate(value)
        path = Path("research/evidence") / value[7:]
        if (
            path.is_symlink()
            or not path.is_file()
            or path.stat().st_size > 16 * 1024 * 1024
        ):
            raise ValueError("invalid evidence object")
        if hashlib.sha256(path.read_bytes()).hexdigest() != value[7:]:
            raise ValueError("substituted evidence")
