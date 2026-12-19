import hashlib
import io
import json
import subprocess
import tarfile
from unittest.mock import patch

import pytest

from tools import ci_scanners as ci


def archive(name="crane", kind=tarfile.REGTYPE):
    file = io.BytesIO()
    with tarfile.open(fileobj=file, mode="w:gz") as tar:
        entry = tarfile.TarInfo(name)
        entry.type = kind
        entry.size = 3
        tar.addfile(entry, io.BytesIO(b"abc"))
    return file, hashlib.sha256(file.getvalue()).hexdigest()


def test_extraction(tmp_path):
    target = tmp_path / "crane"
    file, digest = archive()
    with pytest.raises(ValueError):
        ci.install(file, target, "0" * 64)
    for source, pin in (archive("../crane"), archive(kind=tarfile.SYMTYPE)):
        with pytest.raises(ValueError):
            ci.install(source, target, pin)
    assert not target.exists()
    ci.install(file, target, digest)
    assert target.read_bytes() == b"abc"
    assert target.stat().st_mode & 0o777 == 0o500
    with pytest.raises(FileExistsError):
        ci.install(file, target, digest)


@pytest.mark.parametrize("family", ["coder", None])
def test_stages(family, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_TOKEN", "never-forward")
    monkeypatch.setattr(ci.platform, "system", lambda: "Linux")
    monkeypatch.setattr(ci.platform, "machine", lambda: "x86_64")
    with (
        patch.object(ci, "install") as install,
        patch.object(ci.subprocess, "run") as run,
        patch.object(ci, "summary", return_value={}) as summary,
    ):
        ci.execute(family)
        assert install.call_count == (4 if family else 1)
        assert summary.called is bool(family)
        for call in run.call_args_list:
            assert "GITHUB_TOKEN" not in call.kwargs["env"]
            assert call.kwargs["stderr"] == subprocess.DEVNULL
            assert call.kwargs["check"]
            if call.args[0][0] != "/usr/bin/curl":
                assert call.kwargs["stdout"] == subprocess.DEVNULL
        if family:
            assert [c.args[0][2] for c in run.call_args_list[-3:]] == [
                "tools.fetch",
                "tools.baseline",
                "tools.summarize",
            ]
        else:
            assert run.call_count == 1
        with pytest.raises(FileExistsError):
            ci.execute(family)


def test_allowlist():
    with pytest.raises(ValueError):
        ci.execute("../coder")


def test_output_filter(tmp_path, monkeypatch):
    data = json.loads(ci.Path("docs/baseline/coder.json").read_text())
    data["user"] = "DO-NOT-PRINT"
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "docs/baseline/coder.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(data))
    assert "DO-NOT-PRINT" not in json.dumps(ci.summary("coder"))
    data["steps"]["syft"]["exit"] = 1
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        ci.summary("coder")
