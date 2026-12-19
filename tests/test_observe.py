import json
from pathlib import Path

import pytest

from tools import observe


def test_observe(monkeypatch):
    record = json.loads(Path("docs/baseline/coder.json").read_bytes())
    new = {"index": record["index"], "platforms": [{"digest": record["digest"]}]}
    monkeypatch.setattr(observe, "resolve_image", lambda *_: new)
    assert observe.check("coder", record)["status"] == "unchanged"
    new["index"] = "sha256:" + "1" * 64
    assert observe.check("coder", record)["changes"] == ["index"]
    new["platforms"][0]["digest"] = "sha256:" + "2" * 64
    assert observe.check("coder", record)["changes"] == ["index", "digest"]
    assert record == json.loads(Path("docs/baseline/coder.json").read_bytes())


@pytest.mark.parametrize(
    "ref",
    [
        "evil.io/test:latest",
        "codercom/example-minimal:bad;echo",
        "codercom/example-minimal:",
    ],
)
def test_bad_reference(ref):
    with pytest.raises(ValueError):
        observe.check("coder", {"reference": ref, "platform": "linux/amd64"})
