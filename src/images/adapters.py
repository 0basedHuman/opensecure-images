"""Code-owned adapter registry. The catalog cannot select arbitrary executables."""

from dataclasses import dataclass
from typing import Protocol

from .catalog import DIGEST, Schema, Variant, digest


@dataclass(frozen=True)
class Stage:
    operation: str
    arch: str
    lock_hash: str
    variant: Variant
    subject: str | None

    def reference(self, key: str):
        image = self.variant.lock[key]
        repo = image["reference"].rsplit(":", 1)[0]
        sha = next(p["digest"] for p in image["platforms"] if p["arch"] == self.arch)
        return repo + "@" + sha


class Adapter(Protocol):
    def __call__(self, stage: Stage) -> dict: ...


REGISTRY: dict[tuple[str, str], Adapter] = {}


def dispatch(operation, v, context, arch, subject):
    lock = v.checked(context)
    if (
        arch not in v.intent["architectures"]
        or v.intent["eligibility"] != "candidate"
        or v.intent["redistribution"] != "reviewed"
    ):
        raise ValueError("ineligible")
    if operation != "build":
        Schema(DIGEST).validate(subject)
    elif subject is not None:
        raise ValueError("build produces subject")
    adapter = REGISTRY.get((lock["id"], operation))
    if adapter is None:
        raise RuntimeError("no qualified adapter")
    stage = Stage(operation, arch, digest(lock), v, subject)
    result = adapter(stage)
    Schema(DIGEST).validate(result["digest"])
    if (
        result["arch"] != arch
        or result["lock_hash"] != stage.lock_hash
        or (subject and subject != result["digest"])
        or result["passed"] is not True
    ):
        raise ValueError("stage failure or substitution")
    return result
