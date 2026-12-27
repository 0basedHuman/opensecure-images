# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

import pytest

from tools.public_sbom import DEST, REPOS, field, render, summary


def test_license():
    assert (
        hashlib.sha256(Path("LICENSE").read_bytes()).hexdigest()
        == "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
    )


@pytest.mark.parametrize("family", REPOS)
def test_inventory(family):
    with pytest.raises(ValueError, match="hash mismatch"):
        render(family, b"{}")
    source = summary(family)
    doc = json.loads((DEST / (family + ".cdx.json")).read_bytes())
    assert doc["bomFormat"] == "CycloneDX" and doc["specVersion"] == "1.6"
    subject = doc["metadata"]["component"]
    assert subject["name"] == source["reference"]
    assert (
        subject["version"]
        == source["digest"]
        == "sha256:" + subject["hashes"][0]["content"]
    )
    assert (
        doc["metadata"]["properties"][-1]["value"] == source["sha256"]["sbom.syft.json"]
    )
    rows = doc["components"]
    assert len(rows) == len({r["bom-ref"] for r in rows}) == source["package_records"]
    for row in rows:
        assert set(row) == {"bom-ref", "name", "type", "version", "properties"}
        assert field(row["name"]) and field(row["version"])
        (prop,) = row["properties"]
        assert prop["name"] == "syft:package:type" and field(prop["value"])


@pytest.mark.parametrize(
    "value", ["/Users/example", "../private", "https://host", "name\nextra", "", None]
)
def test_reject_unsafe_fields(value):
    with pytest.raises(ValueError):
        field(value)
