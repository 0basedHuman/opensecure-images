"""Read-only update proposal. No upstream text reaches a shell."""

import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib import error, request

from .catalog import DIGEST, LOCK, TAG, Schema, Variant, digest, unique


def context_hash(key):
    root = Path("images") / key
    if root.parent.is_symlink() or root.is_symlink() or not root.is_dir():
        raise ValueError("missing context")
    files = {}
    for file in sorted(root.rglob("*")):
        if file.is_symlink():
            raise ValueError("context link")
        if file.is_dir():
            continue
        if not file.is_file():
            raise ValueError("special file")
        h = hashlib.sha256()
        with file.open("rb") as f:
            for part in iter(lambda: f.read(65536), b""):
                h.update(part)
        files[file.relative_to(root).as_posix()] = [file.stat().st_mode, h.hexdigest()]
    if not files:
        raise ValueError("empty context")
    return digest(files)


def retry(fn, *args):
    for i in range(3):
        try:
            return fn(*args)
        except (error.URLError, TimeoutError, subprocess.SubprocessError) as exc:
            if isinstance(exc, error.HTTPError) and exc.code < 500 and exc.code != 429:
                raise
            if i == 2:
                raise
            time.sleep(2**i)


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def github(path):
    with request.build_opener(NoRedirect).open(
        "https://api.github.com/repos/" + path, timeout=15
    ) as r:
        data = r.read(1048577)
        if len(data) > 1048576:
            raise ValueError("payload too large")
        return json.loads(data, object_pairs_hook=unique)


def crane(*args):
    with TemporaryDirectory() as home:
        return subprocess.run(
            ["crane", *args],
            env={"PATH": os.environ["PATH"], "HOME": home, "DOCKER_CONFIG": home},
            capture_output=True,
            check=True,
            text=True,
            timeout=45,
        ).stdout.strip()


def resolve_image(ref, arches):
    index = retry(crane, "digest", ref)
    Schema(DIGEST).validate(index)
    repo = ref.rsplit(":", 1)[0]
    platforms = []
    for arch in sorted(arches):
        sha = retry(crane, "digest", repo + "@" + index, "--platform", "linux/" + arch)
        Schema(DIGEST).validate(sha)
        config = json.loads(
            retry(crane, "config", repo + "@" + sha), object_pairs_hook=unique
        )
        if config["os"] != "linux" or config["architecture"] != arch:
            raise ValueError("wrong image platform")
        platforms.append({"arch": arch, "digest": sha})
    return {"reference": ref, "index": index, "platforms": platforms}


def require_stable(tag):
    Schema(TAG).validate(tag)
    if not re.fullmatch(r"v?(?:0|[1-9][0-9]*)(?:[.](?:0|[1-9][0-9]*)){2}", tag):
        raise ValueError("unsupported stable version")


def resolve(v: Variant):
    v.current()
    data = v.intent
    repo = data["repo"]
    if data["selection"] == "stable-release":
        release = retry(github, repo + "/releases/latest")
        if release["draft"] is not False or release["prerelease"] is not False:
            raise ValueError("nonstable release")
        tag = release["tag_name"]
        require_stable(tag)
        sha = retry(github, repo + "/commits/refs/tags/" + tag)["sha"]
    else:
        sha = retry(github, repo + "/commits/HEAD")["sha"]
        tag = "snapshot-" + sha
    lock = {
        "id": data["id"],
        "intent": digest(data),
        "dependencies": data["dependencies"],
        "context": context_hash(data["id"]),
        "source": sha,
        "version": tag,
    }
    for key in ("base", "toolchain", "upstream"):
        lock[key] = resolve_image(data[key], data["architectures"])
    LOCK.validate(lock)
    return lock


def reconcile(old, new):
    LOCK.validate(new)
    if not old:
        return ["initial"]
    LOCK.validate(old)
    if old["id"] != new["id"]:
        raise ValueError("different variants")
    return sorted(key for key in new if old[key] != new[key])
