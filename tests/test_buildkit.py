import hashlib
import json
from pathlib import Path

import pytest
from jsonschema import ValidationError
from test_platform import setup as platform_fixture

from images import buildkit as b
from images import discovery
from images.catalog import load

# Share the offline platform fixture only.
setup = platform_fixture


def checksum(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


@pytest.fixture
def job(setup, monkeypatch):
    root = Path.cwd()
    key = setup.intent["id"]
    recipe = root / "images" / key / "build.json"
    recipe.write_text(
        json.dumps({"build": ["cp /inputs/* /out/"], "runtime": ["test -d /etc"]})
    )
    cache = root / "cache"
    cache.mkdir()
    sha = checksum(b"package")
    (cache / sha[7:]).write_bytes(b"package")
    setup.intent["dependencies"] = [
        {
            "name": "test",
            "version": "1",
            "url": "https://deb.debian.org/pkg",
            "checksum": sha,
        }
    ]
    (root / "catalog" / (key + ".yaml")).write_text(json.dumps(setup.intent))
    lock = discovery.resolve(load()[key])
    (root / "catalog" / (key + ".lock.json")).write_text(json.dumps(lock))
    v = load()[key]
    stage = b.Stage("build", "amd64", b.digest(lock), v, None)
    socket = root / "builder.sock"
    monkeypatch.setattr(Path, "is_socket", lambda path: path == socket)
    return b.BuildKit(stage.lock_hash, cache, root / "result", socket, 1), stage


def fake_build(args, **kwargs):
    assert kwargs["check"] and kwargs["timeout"] == 60
    assert "TOKEN" not in kwargs["env"]
    assert "--no-cache" in args and "platform=linux/amd64" in args
    meta = Path(args[args.index("--metadata-file") + 1])
    dockerfile = (meta.parent / "frontend" / "Dockerfile").read_text()
    assert dockerfile.count("@sha256:") == 2
    assert all(
        line.startswith("RUN --network=none ")
        for line in dockerfile.splitlines()
        if line.startswith("RUN")
    )
    assert (
        meta.parent / "inputs" / checksum(b"package")[7:]
    ).read_bytes() == b"package"
    root = meta.parent / "oci"
    blobs = root / "blobs" / "sha256"
    blobs.mkdir(parents=True)

    def save(obj):
        data = json.dumps(obj).encode()
        digest = checksum(data)
        (blobs / digest[7:]).write_bytes(data)
        return {"digest": digest, "size": len(data)}

    cfg = save(
        {
            "os": "linux",
            "architecture": "amd64",
            "config": {"User": "1000:1000", "Entrypoint": ["/bin/service"]},
        }
    )
    image = save({"schemaVersion": 2, "config": cfg, "layers": [save("fixture")]})
    (root / "index.json").write_text(
        json.dumps({"schemaVersion": 2, "manifests": [image]})
    )
    (root / "oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')
    meta.write_text(json.dumps({"containerimage.digest": image["digest"]}))
    return meta


def test_builder_contract(job, monkeypatch):
    builder, stage = job
    monkeypatch.setattr(b.subprocess, "run", fake_build)
    result = builder(stage)
    assert result["passed"]
    b.verify(builder.output / "oci", result["digest"], "amd64")
    with pytest.raises(FileExistsError):
        builder(stage)


def test_substitution(job, monkeypatch):
    builder, stage = job

    def substituted(*args, **kwargs):
        fake_build(*args, **kwargs).write_text(
            json.dumps({"containerimage.digest": checksum(b"replacement")})
        )

    monkeypatch.setattr(b.subprocess, "run", substituted)
    with pytest.raises(ValueError):
        builder(stage)
    assert not (builder.output / "oci").exists()


@pytest.mark.parametrize("mutation", ["checksum", "link", "drift", "review"])
def test_invalid_input(job, mutation, monkeypatch):
    builder, stage = job
    monkeypatch.setattr(
        b.subprocess, "run", lambda *args, **kwargs: pytest.fail("builder invoked")
    )
    package = next(builder.cache.iterdir())
    if mutation == "checksum":
        package.write_bytes(b"changed")
    if mutation == "link":
        package.unlink()
        package.symlink_to("/dev/null")
    if mutation == "review":
        stage.variant.lock["source"] = "b" * 40
    if mutation == "drift":
        Path("images/fixture-cpu/build.json").write_text("{}")
    with pytest.raises(ValueError):
        builder(stage)


@pytest.mark.parametrize(
    "cmd",
    [
        "echo hi\nFROM other",
        "echo hi\\",
        "--mount=type=secret cat",
        "echo hi\rADD remote",
    ],
)
def test_recipe_injection(job, cmd):
    with pytest.raises(ValidationError):
        b.render(job[1], {"build": [cmd], "runtime": ["true"]})


def test_heredoc(job):
    with pytest.raises(ValueError):
        b.render(job[1], {"build": ["cat <<EOF"], "runtime": ["true"]})


def test_missing_builder(job, monkeypatch):
    monkeypatch.setattr(Path, "is_socket", lambda _: False)
    with pytest.raises(ValueError, match="missing builder"):
        job[0](job[1])
