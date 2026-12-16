import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from jsonschema import ValidationError

from images import discovery as d
from images.__main__ import main
from images.adapters import REGISTRY, dispatch
from images.catalog import load, read

ID = "fixture-cpu"
SHA = "sha256:" + "a" * 64
OTHER = "sha256:" + "b" * 64
PATH = Path("catalog/fixture-cpu.yaml")
LOCK = Path("catalog/fixture-cpu.lock.json")
RECIPE = Path("images/fixture-cpu/Containerfile")


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    PATH.parent.mkdir()
    RECIPE.parent.mkdir(parents=True)
    RECIPE.write_text("# fixture")
    data = {
        "id": ID,
        "family": "fixture",
        "variant": "cpu",
        "repo": "fixture/source",
        "selection": "stable-release",
        "base": "docker.io/library/debian:stable",
        "toolchain": "ghcr.io/fixture/tool:1",
        "upstream": "quay.io/fixture/app:server",
        "license": "MIT",
        "redistribution": "reviewed",
        "engine": "buildkit",
        "abi": "glibc",
        "architectures": ["amd64"],
        "dependencies": [],
        "runtime": {
            "entrypoint": "/bin/service",
            "user": "1000:1000",
            "ports": [8000],
            "writable": ["/tmp"],
            "environment": [],
            "capabilities": [],
        },
        "tests": {"required": ["real"], "optional": []},
        "fips": "disabled",
        "owners": ["owner"],
        "support": "latest",
        "eol": "2099-01-01",
        "schedule": "6h",
        "resources": {"cpu": 1, "memoryMiB": 1024, "timeoutSeconds": 60},
        "eligibility": "candidate",
    }
    PATH.write_text(json.dumps(data))
    monkeypatch.setattr(
        d,
        "github",
        lambda path: {
            "draft": False,
            "prerelease": False,
            "tag_name": "v1.0.0",
            "sha": "a" * 40,
        },
    )
    monkeypatch.setattr(
        d,
        "crane",
        lambda op, *args: (
            SHA if op == "digest" else '{"os":"linux","architecture":"amd64"}'
        ),
    )
    lock = d.resolve(load()[ID])
    LOCK.write_text(json.dumps(lock))
    return load()[ID]


def test_noop_and_dependency_only(setup, monkeypatch):
    assert d.reconcile(setup.lock, d.resolve(setup)) == []
    orig = d.crane
    monkeypatch.setattr(
        d,
        "crane",
        lambda op, ref, *args: (
            OTHER
            if op == "digest" and ref.startswith("docker.io")
            else orig(op, ref, *args)
        ),
    )
    assert d.reconcile(setup.lock, d.resolve(setup)) == ["base"]


@pytest.mark.parametrize(
    "patch",
    [
        {"architectures": ["mips"]},
        {"architectures": ["amd64", "amd64"]},
        {"repo": "x/../source"},
        {"base": "bad.example/name:1"},
        {"base": "docker.io/name:foo\n"},
        {"fips": "approved"},
        {"script": "arbitrary"},
        {"id": "wrong"},
        {"eol": "2001-01-01"},
    ],
)
def test_bad_manifest(setup, patch):
    PATH.write_text(json.dumps(setup.intent | patch))
    with pytest.raises((ValidationError, ValueError)):
        d.resolve(load()[ID])


def test_escape(setup):
    setup.intent["runtime"]["writable"] = ["/tmp/../etc"]
    PATH.write_text(json.dumps(setup.intent))
    with pytest.raises(ValidationError):
        load()


def test_duplicate(setup):
    PATH.write_text('{"id":1,"id":2}')
    with pytest.raises(ValueError, match="duplicate"):
        read(PATH)


def test_unsafe_tag(setup, monkeypatch):
    monkeypatch.setattr(
        d,
        "github",
        lambda path: {
            "draft": False,
            "prerelease": False,
            "tag_name": "v1 $(echo demo)",
        },
    )
    with pytest.raises(ValidationError):
        d.resolve(setup)


def test_drift_and_symlink(setup):
    setup.checked(d.context_hash(ID))
    RECIPE.write_text("changed")
    with pytest.raises(ValueError):
        setup.checked(d.context_hash(ID))
    RECIPE.with_suffix(".link").symlink_to(PATH.absolute())
    with pytest.raises(ValueError):
        d.context_hash(ID)


def test_mismatch(setup, monkeypatch):
    setup.intent["architectures"] = ["arm64"]
    with pytest.raises(ValueError, match="platform"):
        d.resolve(setup)


def test_retry(monkeypatch):
    monkeypatch.setattr(d.time, "sleep", lambda _: None)
    fn = Mock(side_effect=[TimeoutError(), TimeoutError(), 42])
    assert d.retry(fn) == 42
    fn = Mock(side_effect=TimeoutError())
    with pytest.raises(TimeoutError):
        d.retry(fn)
    assert fn.call_count == 3


def test_stage(setup, monkeypatch):
    def adapter(s):
        assert s.reference("base") == "docker.io/library/debian@" + SHA
        return {"digest": SHA, "arch": s.arch, "lock_hash": s.lock_hash, "passed": True}

    ctx = d.context_hash(ID)
    with pytest.raises(RuntimeError):
        dispatch("build", setup, ctx, "amd64", None)
    monkeypatch.setitem(REGISTRY, (ID, "test"), adapter)
    assert dispatch("test", setup, ctx, "amd64", SHA)["passed"]
    with pytest.raises(ValueError):
        dispatch("test", setup, ctx, "amd64", OTHER)


def test_cli(setup, monkeypatch, capsys):
    for cmd in ("validate", "report", "plan", "discover", "resolve"):
        monkeypatch.setattr(sys, "argv", ["images", cmd, ID])
        assert main() == 0
        assert ID in json.loads(capsys.readouterr().out)["results"]
    for cmd in ("test", "build", "promote", "scan", "rescan", "compare", "verify"):
        monkeypatch.setattr(sys, "argv", ["images", cmd, ID])
        assert main() == 1


def test_package_update(setup):
    setup.intent["dependencies"] = [
        {
            "name": "test",
            "version": "1",
            "url": "https://deb.debian.org/pkg",
            "checksum": SHA,
        }
    ]
    PATH.write_text(json.dumps(setup.intent))
    updated = load()[ID]
    with pytest.raises(ValueError):
        updated.checked(d.context_hash(ID))
    assert d.reconcile(setup.lock, d.resolve(updated)) == ["dependencies", "intent"]


def test_snapshot_consistency(setup):
    setup.intent["selection"] = "snapshot"
    PATH.write_text(json.dumps(setup.intent))
    LOCK.write_text(json.dumps(d.resolve(load()[ID])))
    updated = load()[ID]
    updated.checked(d.context_hash(ID))
    updated.lock["version"] = "snapshot-fake"
    with pytest.raises(ValueError):
        updated.checked(d.context_hash(ID))


def test_bad_arch_lock(setup):
    setup.lock["toolchain"]["platforms"][0]["arch"] = "arm64"
    with pytest.raises(ValueError):
        setup.checked(d.context_hash(ID))


def test_binding(setup):
    from images.__main__ import bind

    file = Path("preflight.json")
    file.write_text(
        json.dumps(
            {
                "family": "fixture",
                "variant": "cpu",
                "lock_sha256": d.digest(setup.lock).removeprefix("sha256:"),
            }
        )
    )
    bind(setup, Path("."))
    LOCK.write_text(json.dumps(setup.lock, indent=2, sort_keys=True))
    bind(setup, Path("."))
    LOCK.write_text(json.dumps(setup.lock | {"source": "b" * 40}))
    with pytest.raises(ValueError):
        bind(setup, Path("."))


def test_delta():
    from images.__main__ import delta

    row = {"name": "p", "version": "1", "purl": "pkg:deb/p@1", "type": "deb"}
    a = {"packages": [row], "findings": []}
    b = {"packages": [], "findings": []}
    assert delta(a, b)["packages"] == {"only_baseline": [row], "only_candidate": []}


@pytest.mark.parametrize(
    "tag", ["v0.9.0-rc.3", "0.9.0a1", "v01.2.3", "v3.0.0-beta", "nightly"]
)
def test_conflicting_stable_label(setup, monkeypatch, tag):
    release = Mock(return_value={"draft": False, "prerelease": False, "tag_name": tag})
    monkeypatch.setattr(d, "github", release)
    with pytest.raises(ValueError, match="unsupported stable"):
        d.resolve(setup)
    release.assert_called_once()


def test_prerelease_lock(setup, monkeypatch):
    LOCK.write_text(json.dumps(setup.lock | {"version": "v0.9.0-rc.3"}))
    monkeypatch.setattr(sys, "argv", ["images", "validate"])
    assert main() == 1


def test_wrong_manifest_lock(setup):
    from images.__main__ import bind

    Path("preflight.json").write_text(
        json.dumps({"family": "fixture", "variant": "cpu", "lock_sha256": "c" * 64})
    )
    with pytest.raises(ValueError):
        bind(setup, Path("."))
