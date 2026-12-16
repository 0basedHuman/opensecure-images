"""Mocked orchestration tests only."""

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


def scenario(fault):
    restarts = 0
    marker = None

    def call(*a):
        nonlocal restarts, marker
        if a[:2] == ("docker", "version"):
            return "linux/arm64" if fault == "arch" else "linux/amd64"
        config = "sha256:" + "b" * 64
        if a[:2] == ("docker", "image"):
            return config + " linux/amd64 1000:1000"
        if a[:2] == ("docker", "container"):
            cid = "1" * 64 if fault == "stale" or not restarts else "2" * 64
            return (
                f"{cid} {IMAGE if fault != 'swap' else IMAGE[:-1] + 'c'} {config} true"
            )
        if a[:2] == ("docker", "exec"):
            return ""
        if a[:2] == ("coder", "restart"):
            restarts += 1
            return ""
        assert a[:3] == ("coder", "ssh", "--tty")
        script = a[-1]
        if fault == "ssh" or (restarts and fault == "home"):
            raise subprocess.CalledProcessError(1, "coder")
        if restarts:
            assert f'test -d "$HOME/{marker}/.git"' in script
        else:
            marker = re.search(r"\.osi-[a-f0-9]+", script).group()
        return "unexpected" if fault == "output" else script.split()[-1]

    probe(IMAGE, NAME, call)
    assert restarts == 1


@pytest.mark.parametrize("fault", ["arch", "stale", "swap", "ssh", "home", "output"])
def test_block(fault):
    with pytest.raises((ValueError, subprocess.CalledProcessError)):
        scenario(fault)


def test_orchestration():
    scenario(None)
