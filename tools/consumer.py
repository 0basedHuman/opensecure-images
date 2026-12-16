"""Anonymous pre-alias readback for a single platform. Cannot authorize promotion."""

import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from policies.release import FAMILIES
from tools.transport import verify

PREFIX = "ghcr.io/0basedhuman/opensecure-images/"
ISSUER = "https://token.actions.githubusercontent.com"
# Proposed identity. A protected workflow must be reviewed before first use.
IDENTITY = "https://github.com/0basedHuman/opensecure-images/.github/workflows/promote.yml@refs/heads/main"


def readback(family, digest, arch):
    if (
        family not in FAMILIES
        or not re.fullmatch("sha256:[a-f0-9]{64}", digest)
        or arch not in ("amd64", "arm64")
    ):
        raise ValueError("unexpected subject")
    subject = PREFIX + family + "@" + digest
    with tempfile.TemporaryDirectory() as directory:
        env = {
            "PATH": os.environ["PATH"],
            "HOME": directory,
            "DOCKER_CONFIG": directory,
        }

        def run(args):
            return subprocess.run(
                args,
                cwd=directory,
                env=env,
                timeout=600,
                check=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            ).stdout

        run(
            [
                "cosign",
                "verify",
                "--certificate-identity",
                IDENTITY,
                "--certificate-oidc-issuer",
                ISSUER,
                "--check-claims=true",
                subject,
            ]
        )
        run(["crane", "pull", "--format", "oci", subject, "image"])
        verify(Path(directory) / "image", digest, arch)
    return {
        "subject": subject,
        "architecture": arch,
        "issuer": ISSUER,
        "identity": IDENTITY,
        "signature_and_anonymous_pull": True,
        "publication_authorized": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=sorted(FAMILIES))
    parser.add_argument("digest")
    parser.add_argument("arch", choices=["amd64", "arm64"])
    try:
        print(json.dumps(readback(**vars(parser.parse_args()))))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        parser.exit(1, "anonymous verification blocked\n")
