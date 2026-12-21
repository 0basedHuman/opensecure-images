"""Mocked orchestration tests only."""

import json
import re
import subprocess

import pytest
from e2e.workspace import REPO, probe

IMAGE = REPO + "@sha256:" + "a" * 64
NAME = "osi-qa-1234abcd"


@pytest.mark.parametrize(
    "ref,name",
    [
        (REPO + ":latest", NAME),
        (IMAGE + ";true", NAME),
        (IMAGE.replace(REPO, "other"), NAME),
        (IMAGE, "prod"),
        (IMAGE, "-h"),
    ],
)
def test_reject_before_invocation(ref, name):
    with pytest.raises(ValueError):
        probe(ref, name, lambda *a: pytest.fail("unexpected execution"))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr("e2e.workspace.time.sleep", lambda _: None)


def scenario(fault):
    restarts = 0
    marker = None

    wid = "12345678-1234-4234-8234-123456789012"
    polls = []

    def call(*a, **kwargs):
        nonlocal restarts, marker
        if a[:2] == ("coder", "list"):
            assert kwargs == {"timeout": 5}
            polls.append(restarts)
            assert len(polls) <= 13
            offline = restarts and (
                fault == "offline" or (fault == "delay" and polls.count(1) < 3)
            )
            build = {
                "id": ("a" if not restarts or fault == "samebuild" else "b") * 32,
                "status": "running",
                "resources": [
                    {"agents": [{"status": "connecting" if offline else "connected"}]}
                ],
            }
            return json.dumps([{"name": NAME, "id": wid, "latest_build": build}])

        if a[:2] == ("docker", "version"):
            return "linux/arm64" if fault == "arch" else "linux/amd64"
        config = "sha256:" + "b" * 64
        if a[:2] == ("docker", "image"):
            return config + " linux/amd64 1000:1000"
        if a[:2] == ("docker", "network"):
            assert a[-1] == "control-" + NAME
            nid = "f" if restarts and fault == "bridge-swap" else "e"
            return nid * 64 + (
                " bridge local false" if fault == "egress" else " bridge local true"
            )
        if a[:2] == ("docker", "container"):
            cid = "1" * 64 if fault == "stale" or not restarts else "2" * 64
            if a[-1] == cid:
                mount = {
                    "Name": "qa-home-" + wid,
                    "Driver": "local",
                    "RW": True,
                    "Type": "volume",
                    "Destination": "/home/coder",
                }
                if restarts and fault == "replacement":
                    mount["Name"] += "-other"
                if fault == "bind":
                    mount["Type"] = "bind"
                return json.dumps(
                    [
                        fault == "privileged",
                        [] if fault == "capdrop" else ["ALL"],
                        ["SYS_ADMIN"] if fault == "capadd" else None,
                        [] if fault == "nnp" else ["no-new-privileges:true"],
                        [] if fault == "missing" else [mount],
                        {
                            "control-" + NAME: {
                                "NetworkID": ("d" if fault == "wrong-net" else "e") * 64
                            },
                            **({"other": {}} if fault == "extra-net" else {}),
                        },
                        {"22/tcp": []} if fault == "published" else {},
                        fault == "publish-all",
                    ]
                )
            return (
                f"{cid} {IMAGE if fault != 'swap' else IMAGE[:-1] + 'c'} {config} true"
            )
        if a[:2] == ("docker", "exec"):
            return ""
        if a[:2] == ("coder", "restart"):
            restarts += 1
            return ""
        assert a[:3] == ("coder", "ssh", "--tty")
        assert not (restarts and fault in ("offline", "samebuild"))
        script = a[-1]
        assert all(key in script for key in ("NoNewPrivs:", "CapEff:", "CapBnd:"))
        if fault == "ssh" or (restarts and fault == "home"):
            raise subprocess.CalledProcessError(1, "coder")
        if restarts:
            assert f'test -d "$HOME/{marker}/.git"' in script
        else:
            marker = re.search(r"\.osi-[a-f0-9]+", script).group()
        return "unexpected" if fault == "output" else script.split()[-1]

    probe(IMAGE, NAME, call)
    assert restarts == 1
    if fault == "delay":
        assert polls.count(1) == 3


@pytest.mark.parametrize(
    "fault",
    [
        "arch",
        "stale",
        "swap",
        "ssh",
        "home",
        "output",
        "privileged",
        "capdrop",
        "capadd",
        "nnp",
        "replacement",
        "missing",
        "bind",
        "offline",
        "samebuild",
        "egress",
        "bridge-swap",
        "wrong-net",
        "extra-net",
        "published",
        "publish-all",
    ],
)
def test_block(fault):
    with pytest.raises((ValueError, subprocess.CalledProcessError)):
        scenario(fault)


def test_orchestration():
    scenario(None)
    scenario("delay")


def test_junit_identity(monkeypatch, tmp_path):
    from xml.etree import ElementTree as ET

    from e2e import workspace

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    monkeypatch.setattr("sys.argv", ["probe", IMAGE, NAME])
    monkeypatch.setattr(workspace, "probe", lambda *_: None)
    assert workspace.main() == 0
    suite = ET.parse("junit.xml").getroot()
    assert suite.get("run_attempt") == "2"
    assert suite.get("run_id") == "123"
    assert suite.get("digest") == IMAGE.split("@")[1]
    assert suite.get("arch") == "amd64"
