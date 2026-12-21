import base64
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from tools.coder_notices import DIGEST, SYFT, module, render, sha


def test_historical_scope():
    baseline = json.loads(Path("docs/baseline/coder.json").read_text())
    result = json.loads(Path("docs/research/coder-notices.json").read_text())
    assert baseline["digest"] == result["digest"] == "sha256:" + DIGEST
    assert baseline["sha256"]["sbom.syft.json"] == result["syft_sha256"] == SYFT
    rows = result["records"]
    assert len({p["name"] for p in rows}) == len(rows) == 22
    assert sum("root_documents" in p for p in rows) == 9
    assert [p["name"] for p in rows if "status" in p] == ["github.com/canonical/pebble"]
    for row in rows:
        if "path" in row:
            hits = result["layer_occurrences"][row["path"]]
            assert hits and {i["sha256"] for i in hits} == {row["sha256"]}


def test_module_binding(tmp_path):
    key = "example.org/app@v1.0.0/LICENSE"
    archive = tmp_path / "module.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(key, b"sample")
    line = sha(b"sample") + "  " + key + "\n"
    h1 = "h1:" + base64.b64encode(hashlib.sha256(line.encode()).digest()).decode()
    assert module(archive, "example.org/app", "v1.0.0", h1) == {
        "LICENSE": sha(b"sample")
    }
    with pytest.raises(ValueError):
        module(archive, "example.org/app", "v1.0.1", h1)
    with zipfile.ZipFile(archive, "a") as z:
        z.writestr("example.org/app@v1.0.0/main.go", b"added")
    with pytest.raises(ValueError):
        module(archive, "example.org/app", "v1.0.0", h1)


def test_reject_changed_inventory(tmp_path):
    (tmp_path / "sbom.syft.json").write_bytes(b"{}")
    with pytest.raises(ValueError):
        render(tmp_path, tmp_path)
