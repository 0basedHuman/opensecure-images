"""Local OCI rehearsal only. No registry, signing authority or release credentials."""

import fcntl
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path


def check(ok):
    if not ok:
        raise ValueError("OCI integrity or transition violation")


def blob(root, descriptor):
    digest = descriptor["digest"]
    check(re.fullmatch("sha256:[a-f0-9]{64}", digest))
    path = root / "blobs/sha256" / digest[7:]
    check(path.resolve() == path.absolute() and path.is_file())
    check(path.stat().st_size == descriptor["size"])
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            hasher.update(chunk)
    check(hasher.hexdigest() == digest[7:])
    return path


def verify(root, digest, arch):
    check(not root.is_symlink())
    root = root.resolve()
    for filename in ("index.json", "oci-layout"):
        check((root / filename).is_file() and not (root / filename).is_symlink())
    index = json.loads((root / "index.json").read_bytes())
    (descriptor,) = index["manifests"]
    check(descriptor["digest"] == digest and index["schemaVersion"] == 2)
    if "platform" in descriptor:
        platform = descriptor["platform"]
        check(platform["os"] == "linux" and platform["architecture"] == arch)
    manifest = json.loads(blob(root, descriptor).read_bytes())
    config = json.loads(blob(root, manifest["config"]).read_bytes())
    check(config["os"] == "linux" and config["architecture"] == arch)
    check(manifest["schemaVersion"] == 2 and manifest["layers"])
    layers = [blob(root, layer) for layer in manifest["layers"]]
    return [blob(root, descriptor), blob(root, manifest["config"]), *layers]


def rehearse(source, store, version, digest, arch, previous, sequence, readback):
    """Serialize a simulated alias change after independently supplied readback."""
    check(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,100}", version))
    store.mkdir(exist_ok=True)
    with (store / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        journal = store / "journal.json"
        history = json.loads(journal.read_bytes()) if journal.exists() else []
        current = history[-1] if history else None
        event = {"version": version, "digest": digest, "sequence": sequence}
        dest = store / ("version-" + version)
        if event == current:
            verify(dest, digest, arch)
            return "unchanged"
        check(previous == current and sequence == len(history) + 1)
        if not dest.exists():
            with tempfile.TemporaryDirectory(dir=store) as tmp:
                layout = Path(tmp) / "layout"
                (layout / "blobs/sha256").mkdir(parents=True)
                for path in verify(source, digest, arch):
                    shutil.copyfile(path, layout / "blobs/sha256" / path.name)
                for file in ("index.json", "oci-layout"):
                    shutil.copyfile(source / file, layout / file)
                verify(layout, digest, arch)
                layout.rename(dest)
        verify(dest, digest, arch)
        check(readback(dest, digest) is True)
        verify(dest, digest, arch)
        with tempfile.NamedTemporaryFile(dir=store, mode="w", delete=False) as out:
            json.dump([*history, event], out)
        Path(out.name).replace(journal)
        return "updated"
