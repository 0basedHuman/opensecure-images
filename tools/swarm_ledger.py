#!/usr/bin/env python3
"""Coordinator-only DAG ledger; no worker launching or release authorization."""

import argparse
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def validate(data):
    if data.get("schema_version") != 1:
        raise ValueError("unsupported ledger schema")
    tasks = data["tasks"]
    by_id = {t["id"]: t for t in tasks}
    if len(by_id) != len(tasks):
        raise ValueError("duplicate task ID")
    visiting, visited = set(), set()

    def visit(key):
        if key in visiting:
            raise ValueError("dependency cycle")
        if key not in by_id:
            raise ValueError(f"unknown task: {key}")
        if key in visited:
            return
        visiting.add(key)
        for dep in by_id[key]["depends_on"]:
            visit(dep)
        visiting.remove(key)
        visited.add(key)

    for key, t in by_id.items():
        visit(key)
        if t["state"] not in {"pending", "running", "completed", "blocked", "failed"}:
            raise ValueError(f"invalid state: {key}")
        if t["state"] == "completed" and (
            not t["evidence"]
            or any(by_id[d]["state"] != "completed" for d in t["depends_on"])
        ):
            raise ValueError(
                f"completed task has missing evidence or dependencies: {key}"
            )
    return by_id


def ready(data):
    tasks = validate(data)
    return [
        t
        for t in tasks.values()
        if t["state"] == "pending"
        and all(tasks[d]["state"] == "completed" for d in t["depends_on"])
    ]


def transition(data, key, action, owner=None, evidence=None, reason=None):
    tasks = validate(data)
    t = tasks[key]
    now = datetime.now(timezone.utc).isoformat()
    if action == "claim":
        if key not in {x["id"] for x in ready(data)} or not owner:
            raise ValueError("task not ready or missing owner")
        t.update(
            state="running",
            owner=owner,
            attempt=t["attempt"] + 1,
            started_at=now,
            heartbeat_at=now,
            reason=None,
            evidence=[],
        )
    elif action == "heartbeat":
        if t["state"] != "running" or t["owner"] != owner:
            raise ValueError("heartbeat requires current running owner")
        t["heartbeat_at"] = now
    elif action == "complete":
        if (
            t["state"] != "running"
            or t["owner"] != owner
            or not evidence
            or not all(x.strip() for x in evidence)
        ):
            raise ValueError("completion requires running owner and evidence")
        t.update(state="completed", evidence=evidence, finished_at=now)
    elif action in {"block", "fail"}:
        if (
            t["state"] not in {"running", "pending"}
            or not reason
            or (t["state"] == "running" and t["owner"] != owner)
        ):
            raise ValueError(
                "blocking/failing requires reason and current owner for running task"
            )
        t.update(
            state="blocked" if action == "block" else "failed",
            reason=reason,
            evidence=evidence or [],
            finished_at=now,
        )
    elif action == "requeue":
        if t["state"] not in {"blocked", "failed"} or not reason:
            raise ValueError(
                "requeue requires failed/blocked state and changed-condition reason"
            )
        t.update(state="pending", owner=None, reason=reason, evidence=[])
    else:
        raise ValueError("unknown action")
    t.setdefault("history", []).append(
        {
            "action": action,
            "at": now,
            "owner": owner,
            "reason": reason,
            "evidence": evidence or [],
        }
    )
    validate(data)
    return t


def save(path, data):
    # Atomic replacement only; caller MUST enforce one coordinator writer.
    fd, name = tempfile.mkstemp(prefix=".ledger-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--ledger",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "docs/swarm-tasks.json",
    )
    p.add_argument(
        "action",
        choices=[
            "ready",
            "status",
            "claim",
            "heartbeat",
            "complete",
            "block",
            "fail",
            "requeue",
        ],
    )
    p.add_argument("task", nargs="?")
    p.add_argument("--owner")
    p.add_argument("--evidence", action="append")
    p.add_argument("--reason")
    args = p.parse_args()
    try:
        data = json.loads(args.ledger.read_text())
        validate(data)
        if args.action == "ready":
            result = ready(data)
        elif args.action == "status":
            result = data
        else:
            result = transition(
                data, args.task, args.action, args.owner, args.evidence, args.reason
            )
            save(args.ledger, data)
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, OSError) as e:
        p.exit(1, f"ledger error: {e}\n")


if __name__ == "__main__":
    main()
