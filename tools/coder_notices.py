"""Trace incomplete historical Coder records. No execution or extraction of image files."""

import base64
import hashlib
import json
import re
import tarfile
import zipfile
from pathlib import Path

DIGEST = "0ee3bc530e6f4c083a1749b513293be6bf7fb12af51a1470bf1e23d933d9a9b8"
SYFT = "132bf89bbecdbe7fe14a622dfe57a34a8eb64a869e8fa672eaa2c0116430305c"
DOCS = {"LICENSE", "LICENSE.libyaml", "NOTICE", "PATENTS", "COPYING"}


def require(ok):
    if not ok:
        raise ValueError("notice evidence mismatch")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def module(path, name, version, expected):
    prefix = f"{name}@{version}/"
    result = {}
    summary = hashlib.sha256()
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(
            len(names) == len(set(names))
            and sum(i.file_size for i in z.infolist()) <= 100_000_000
        )
        for key in sorted(names):
            require(
                key.startswith(prefix)
                and "\n" not in key
                and ".." not in key.split("/")
            )
            digest = sha(z.read(key))
            summary.update(f"{digest}  {key}\n".encode())
            relative = key[len(prefix) :]
            if relative in DOCS:
                result[relative] = digest
    require(
        "LICENSE" in result
        and "h1:" + base64.b64encode(summary.digest()).decode() == expected
    )
    return result


def layer_files(raw, paths):
    blobs = raw / "oci/blobs/sha256"
    manifest = (blobs / DIGEST).read_bytes()
    require(sha(manifest) == DIGEST)
    seen = {}
    for layer in json.loads(manifest)["layers"]:
        digest = layer["digest"]
        require(re.fullmatch("sha256:[0-9a-f]{64}", digest))
        with (blobs / digest[7:]).open("rb") as stream:
            h = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1048576), b""):
                h.update(chunk)
            require(h.hexdigest() == digest[7:])
            stream.seek(0)
            with tarfile.open(fileobj=stream, mode="r|*") as archive:
                for item in archive:
                    path = "/" + item.name.removeprefix("./")
                    if path in paths:
                        require(item.isfile() and item.size <= 16_000_000)
                        seen.setdefault(path, []).append(
                            {
                                "layer": digest,
                                "sha256": sha(archive.extractfile(item).read()),
                            }
                        )
    require(set(seen) == paths)
    return seen


def render(raw, cache):
    sbom = (raw / "sbom.syft.json").read_bytes()
    require(sha(sbom) == SYFT)
    records = []
    paths = {"/usr/bin/pebble"}
    for pkg in json.loads(sbom)["artifacts"]:
        licenses = pkg["licenses"]
        name, version = pkg["name"], pkg["version"]
        if licenses and not all(x["value"].startswith("sha256:") for x in licenses):
            continue
        record = {"name": name, "version": version}
        records.append(record)
        meta = pkg["metadata"]
        if pkg["type"] == "deb":
            (notice,) = licenses
            path = notice["locations"][0]["path"]
            paths.add(path)
            record.update(
                source=meta["source"] or name, path=path, sha256=notice["value"][7:]
            )
            continue
        require(
            pkg["type"] == "go-module"
            and pkg["locations"][0]["path"] == "/usr/bin/pebble"
        )
        if name == "github.com/canonical/pebble":
            (revision,) = [
                i["value"]
                for i in meta["goBuildSettings"]
                if i["key"] == "vcs.revision"
            ]
            record.update(revision=revision, status="source unresolved")
            continue
        escaped = re.sub("[A-Z]", lambda m: "!" + m.group().lower(), name)
        key = f"{escaped}/@v/{version}.zip"
        record.update(
            url="https://proxy.golang.org/" + key,
            h1=meta["h1Digest"],
            root_documents=module(cache / key, name, version, meta["h1Digest"]),
        )
    files = layer_files(raw, paths)
    for record in records:
        if "path" in record:
            require(
                all(hit["sha256"] == record["sha256"] for hit in files[record["path"]])
            )
    require(len(records) == 22)
    return {
        "scope": "Historical upstream file observations only. Redistribution blocked.",
        "digest": "sha256:" + DIGEST,
        "syft_sha256": SYFT,
        "layer_occurrences": files,
        "records": records,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            render(
                Path(".private/raw/coder"),
                Path(".private/notices/modules/cache/download"),
            ),
            indent=2,
            sort_keys=True,
        )
    )
