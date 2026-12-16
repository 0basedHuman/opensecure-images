"""Build a single-platform OCI directory from an independently reviewed lock."""

import hashlib
import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from tools.transport import verify

from .adapters import Stage
from .catalog import DIGEST, LOCK, MANIFEST, Schema, digest, many, read, record, string
from .discovery import context_hash
from .opportunity import qualify

# Each step is an explicitly reviewed shell command. No Dockerfile instructions,
# multiline escapes, generated shell substitutions or remote frontend directives.
STEP = string(r"[a-zA-Z0-9/][ -~]*[a-zA-Z0-9/._'\-]")
RECIPE = Schema(record(build=many(STEP), runtime=many(STEP)))


def stage_packages(cache, context, dependencies):
    """Read only hash-addressed files. Stage the same bytes that were hashed."""
    if cache.is_symlink() or not cache.is_dir():
        raise ValueError("invalid input directory")
    context.mkdir()
    total = 0
    for dep in dependencies:
        Schema(DIGEST).validate(dep["checksum"])
        sha = dep["checksum"][7:]
        src = cache / sha
        if not src.is_file() or src.is_symlink():
            raise ValueError("invalid input")
        h = hashlib.sha256()
        with src.open("rb") as stream, (context / sha).open("xb") as out:
            for chunk in iter(lambda: stream.read(1048576), b""):
                total += len(chunk)
                if total > 4 * 1024**3:
                    raise ValueError("dependency budget exceeded")
                h.update(chunk)
                out.write(chunk)
        if h.hexdigest() != sha:
            raise ValueError("checksum mismatch")
        os.utime(context / sha, (0, 0))


def render(stage, recipe):
    RECIPE.validate(recipe)
    if any("<<" in step for steps in recipe.values() for step in steps):
        raise ValueError("heredocs unsupported")
    runtime = stage.variant.intent["runtime"]
    source = stage.variant.lock["source"]
    lines = [
        "FROM " + stage.reference("toolchain") + " AS builder",
        "COPY . /inputs/",
        "RUN --network=none mkdir -p /out",
    ]
    lines.extend("RUN --network=none " + cmd for cmd in recipe["build"])
    lines.extend(["FROM " + stage.reference("base"), "COPY --from=builder /out/ /"])
    lines.extend("RUN --network=none " + cmd for cmd in recipe["runtime"])
    lines.extend(
        [
            "LABEL org.opencontainers.image.source=https://github.com/0basedHuman/opensecure-images",
            "LABEL io.opensecure.upstream.revision=" + source,
            "USER " + runtime["user"],
            "ENTRYPOINT " + json.dumps([runtime["entrypoint"]]),
        ]
    )
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class BuildKit:
    """Register in reviewed project code only, never construct from upstream text."""

    reviewed_lock: str
    cache: Path
    output: Path
    socket: Path
    epoch: int
    reviewed_opportunity: str

    def __call__(self, stage: Stage):
        variant = stage.variant
        data = variant.intent
        MANIFEST.validate(data)
        LOCK.validate(variant.lock)
        key = data["id"]
        lock = variant.checked(context_hash(key))
        if (
            stage.operation != "build"
            or stage.subject is not None
            or lock["id"] != key
            or data["engine"] != "buildkit"
            or stage.arch not in data["architectures"]
            or data["eligibility"] != "candidate"
            or data["redistribution"] != "reviewed"
            or digest(lock) != self.reviewed_lock
            or stage.lock_hash != self.reviewed_lock
            or type(self.epoch) is not int
            or self.epoch < 0
        ):
            raise ValueError("unreviewed or ineligible inputs")
        qualify(stage, self.reviewed_opportunity)
        recipe = read(Path("images") / key / "build.json")
        dockerfile = render(stage, recipe)
        if context_hash(key) != lock["context"]:
            raise ValueError("recipe drift")
        if not self.socket.is_absolute() or not self.socket.is_socket():
            raise ValueError("missing builder socket")
        self.output.mkdir(mode=0o700)
        with tempfile.TemporaryDirectory(dir=self.output) as temporary:
            root = Path(temporary).resolve()
            if "," in str(root):
                raise ValueError("unsafe exporter path")
            inputs = root / "inputs"
            stage_packages(self.cache, inputs, lock["dependencies"])
            frontend = root / "frontend"
            frontend.mkdir()
            (frontend / "Dockerfile").write_text(dockerfile)
            meta = root / "metadata.json"
            layout = root / "oci"
            args = [
                "buildctl",
                "--addr",
                "unix://" + str(self.socket),
                "build",
                "--no-cache",
                "--frontend",
                "dockerfile.v0",
                "--local",
                "context=" + str(inputs),
                "--local",
                "dockerfile=" + str(frontend),
                "--opt",
                "platform=linux/" + stage.arch,
                "--opt",
                "build-arg:SOURCE_DATE_EPOCH=" + str(self.epoch),
                "--metadata-file",
                str(meta),
                "--output",
                f"type=oci,tar=false,rewrite-timestamp=true,dest={layout}",
            ]
            subprocess.run(
                args,
                env={
                    "PATH": os.environ["PATH"],
                    "HOME": str(root),
                    "DOCKER_CONFIG": str(root / "empty"),
                },
                check=True,
                timeout=data["resources"]["timeoutSeconds"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
            )
            sha = read(meta)["containerimage.digest"]
            Schema(DIGEST).validate(sha)
            files = verify(layout, sha, stage.arch)
            config = read(files[1])["config"]
            if config["User"] != data["runtime"]["user"] or config["Entrypoint"] != [
                data["runtime"]["entrypoint"]
            ]:
                raise ValueError("runtime contract mismatch")
            layout.rename(self.output / "oci")
        return {
            "passed": True,
            "arch": stage.arch,
            "digest": sha,
            "lock_hash": stage.lock_hash,
            "epoch": self.epoch,
        }
