"""Probe an already provisioned disposable workspace. Restarts it exactly once."""

import argparse
import json
import os
import re
import subprocess
import time
import uuid
from xml.etree import ElementTree as ET

REPO = "ghcr.io/0basedhuman/opensecure-images/coder-workspace"


def run(*args, timeout=180):
    return subprocess.run(
        args,
        check=True,
        timeout=timeout,
        text=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ).stdout.strip()


def ready(execute, workspace, previous):
    # A successful restart command may precede the new agent connection.
    for attempt in range(12):
        if attempt:
            time.sleep(2)
        rows = json.loads(execute("coder", "list", "--output", "json", timeout=5))
        matches = [row for row in rows if row["name"] == workspace]
        if len(matches) != 1:
            raise ValueError("unknown or ambiguous workspace")
        row = matches[0]
        wid = str(uuid.UUID(row["id"]))
        build = row["latest_build"]
        bid = str(uuid.UUID(build["id"]))
        if previous and wid != previous[0]:
            raise ValueError("workspace replaced")
        if build["status"] in {"failed", "canceled", "deleted"}:
            raise ValueError("failed build")
        if build["status"] != "running" or (previous and bid == previous[1]):
            continue
        agents = [
            a for r in (build["resources"] or []) for a in (r.get("agents") or [])
        ]
        if len(agents) == 1 and agents[0]["status"] == "connected":
            return wid, bid
    raise ValueError("agent readiness deadline")


def bridge(execute, workspace):
    name = "control-" + workspace
    fields = "{{.Id}} {{.Driver}} {{.Scope}} {{.Internal}}"
    settings = execute("docker", "network", "inspect", "--format", fields, name)
    if not re.fullmatch(r"[a-f0-9]{64} bridge local true", settings):
        raise ValueError("workspace bridge must be internal")
    return name, settings.split()[0]


def security(execute, cid, wid, network):
    fields = [
        "HostConfig.Privileged",
        "HostConfig.CapDrop",
        "HostConfig.CapAdd",
        "HostConfig.SecurityOpt",
        "Mounts",
        "NetworkSettings.Networks",
        "HostConfig.PortBindings",
        "HostConfig.PublishAllPorts",
    ]
    template = "[" + ",".join("{{json ." + key + "}}" for key in fields) + "]"
    privileged, dropped, added, options, mounts, networks, ports, publish = json.loads(
        execute("docker", "container", "inspect", "--format", template, cid)
    )
    if (
        not isinstance(networks, dict)
        or set(networks) != {network[0]}
        or networks[network[0]]["NetworkID"] != network[1]
        or ports not in (None, {})
        or publish is not False
        or privileged is not False
        or dropped != ["ALL"]
        or added not in (None, [])
        or options
        not in (
            ["no-new-privileges:true"],
            ["no-new-privileges"],
            ["no-new-privileges=true"],
        )
    ):
        raise ValueError("unsafe container options")
    if not isinstance(mounts, list) or len(mounts) != 1:
        raise ValueError("unexpected mounts")
    home = mounts[0]
    if (
        home["Type"] != "volume"
        or home["Name"] != "qa-home-" + wid
        or home["Destination"] != "/home/coder"
        or home["RW"] is not True
        or home["Driver"] != "local"
    ):
        raise ValueError("wrong home volume")


def probe(image, workspace, execute=run):
    if not re.fullmatch(re.escape(REPO) + r"@sha256:[a-f0-9]{64}", image):
        raise ValueError("invalid reference")
    if not re.fullmatch(r"osi-qa-[a-z0-9]{8}", workspace):
        raise ValueError("invalid workspace name")
    if (
        execute("docker", "version", "--format", "{{.Server.Os}}/{{.Server.Arch}}")
        != "linux/amd64"
    ):
        raise ValueError("native amd64 required")
    config = execute(
        "docker",
        "image",
        "inspect",
        "--format",
        "{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}}",
        image,
    )
    if not re.fullmatch(r"sha256:[a-f0-9]{64} linux/amd64 1000:1000", config):
        raise ValueError("image metadata")
    network = bridge(execute, workspace)
    previous = None
    identity = None
    marker = ".osi-" + uuid.uuid4().hex
    for phase in ("initial", "restart"):
        if phase == "restart":
            execute("coder", "restart", "--yes", workspace)
        identity = ready(execute, workspace, identity)
        info = execute(
            "docker",
            "container",
            "inspect",
            "--format",
            "{{.Id}} {{.Config.Image}} {{.Image}} {{.State.Running}}",
            "qa-" + workspace,
        )
        cid, ref, actual, running = info.split()
        if (
            not re.fullmatch("[0-9a-f]{64}", cid)
            or cid == previous
            or ref != image
            or actual != config.split()[0]
            or running != "true"
        ):
            raise ValueError("container identity")
        if bridge(execute, workspace) != network:
            raise ValueError("workspace bridge replaced")
        security(execute, cid, identity[0], network)
        previous = cid
        nonce = uuid.uuid4().hex
        execute("docker", "exec", cid, "touch", "/tmp/" + nonce)
        persistence = (
            f'mkdir "$HOME/{marker}" && git init -q "$HOME/{marker}"'
            if phase == "initial"
            else f'test -d "$HOME/{marker}/.git"'
        )
        script = f"""set -eu
test -t 1
grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/self/status
grep -Eq '^CapEff:[[:space:]]+0+$' /proc/self/status
grep -Eq '^CapBnd:[[:space:]]+0+$' /proc/self/status
test "$(id -u):$(id -g)" = 1000:1000
test "$HOME" = /home/coder
test -f /tmp/{nonce}
rm /tmp/{nonce}
test ! -w /etc
test ! -e /var/run/docker.sock
if command -v sudo >/dev/null; then exit 1; fi
bash -c 'test -n "$BASH_VERSION"'
curl --version >/dev/null
test -s /etc/ssl/certs/ca-certificates.crt
{persistence} || exit 1
git -C "$HOME/{marker}" status --porcelain >/dev/null
echo {nonce}"""
        if execute("coder", "ssh", "--tty", workspace, "--", script) != nonce:
            raise ValueError("unconfirmed SSH probe")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("workspace")
    args = parser.parse_args()
    suite = ET.Element("testsuite", name="coder", tests="1")
    suite.set("arch", "amd64")
    if re.fullmatch(re.escape(REPO) + r"@sha256:[a-f0-9]{64}", args.image):
        suite.set("digest", args.image.split("@")[1])
    if os.environ.get("GITHUB_RUN_ID", "").isdigit():
        suite.set("run_id", os.environ["GITHUB_RUN_ID"])
    if os.environ.get("GITHUB_RUN_ATTEMPT", "").isdigit():
        suite.set("run_attempt", os.environ["GITHUB_RUN_ATTEMPT"])
    case = ET.SubElement(suite, "testcase", name="agent-restart")
    try:
        probe(args.image, args.workspace)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        subprocess.SubprocessError,
    ) as exc:
        suite.set("failures", "1")
        ET.SubElement(case, "failure", message=type(exc).__name__)
        print(json.dumps({"workspace_probe": "failed", "error": type(exc).__name__}))
        return 1
    else:
        suite.set("failures", "0")
        ET.SubElement(case, "system-out").text = args.image
        print(json.dumps({"workspace_probe": "passed", "image": args.image}))
        return 0
    finally:
        ET.ElementTree(suite).write("junit.xml", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
