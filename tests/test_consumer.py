import subprocess
from unittest.mock import patch

import pytest

from tools.consumer import IDENTITY, ISSUER, readback

SHA = "sha256:" + "4" * 64


@patch("tools.consumer.subprocess.run")
def test_reject_unsigned(run):
    run.side_effect = subprocess.CalledProcessError(1, "cosign")
    with pytest.raises(subprocess.CalledProcessError):
        readback("coder-workspace", SHA, "amd64")
    run.assert_called_once()
    cmd = run.call_args.args[0]
    assert cmd[cmd.index("--certificate-identity") + 1] == IDENTITY
    assert cmd[cmd.index("--certificate-oidc-issuer") + 1] == ISSUER
    assert set(run.call_args.kwargs["env"]) == {"HOME", "PATH", "DOCKER_CONFIG"}


@pytest.mark.parametrize(
    "family,digest",
    [("other", SHA), ("infinity", "latest"), ("coder-workspace", "sha256:bad")],
)
def test_reject_untrusted(family, digest):
    with pytest.raises(ValueError):
        readback(family, digest, "amd64")


@patch("tools.consumer.subprocess.run")
def test_no_layout(run):
    with pytest.raises((OSError, ValueError)):
        readback("llama-cpp", SHA, "arm64")
    assert run.call_count == 2
