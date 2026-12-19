"""Manually dispatched upstream-only probe. Never print raw model or container output."""

import hashlib
import json
import os
import platform
import re
import subprocess
import tempfile
import time
from pathlib import Path

CHECKSUM = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
URL = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf"
DIGEST = "sha256:4c7b1ebd19b5c6c39eed1e2205e51fb02553345e7e9d852bb9ebbebf3afead3e"
IMAGE = "ghcr.io/ggml-org/llama.cpp@" + DIGEST


def require(ok):
    if not ok:
        raise ValueError("probe invariant failed")


def probe(root):
    require(platform.machine() == "x86_64" and platform.system() == "Linux")
    for key, value in {
        "GITHUB_REPOSITORY": "0basedHuman/opensecure-images",
        "GITHUB_REF": "refs/heads/main",
        "RUNNER_ENVIRONMENT": "github-hosted",
        "GITHUB_EVENT_NAME": "workflow_dispatch",
    }.items():
        require(os.environ.get(key) == value)

    def run(*argv, timeout=30):
        return subprocess.run(
            argv,
            env={
                "PATH": "/usr/bin:/bin:/usr/local/bin",
                "HOME": str(root),
                "DOCKER_CONFIG": str(root),
            },
            timeout=timeout,
            check=True,
            stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
        ).stdout.strip()

    def docker(*args, timeout=30):
        return run("docker", *args, timeout=timeout)

    record = json.loads(Path("docs/baseline/llama-cpp.json").read_text())
    require(record["digest"] == DIGEST)
    model = root / "model.gguf"
    print("Downloading pinned fixture", flush=True)
    run(
        "curl",
        "-q",
        "--silent",
        "--fail",
        "--location",
        "--proto",
        "=https",
        "--max-redirs",
        "4",
        "--max-time",
        "240",
        "--max-filesize",
        "491400032",
        "-o",
        str(model),
        URL,
        timeout=250,
    )
    require(model.stat().st_size == 491400032)
    with model.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    require(h.hexdigest() == CHECKSUM)
    model.chmod(0o444)
    print("Verifying upstream platform", flush=True)
    docker("pull", "--platform", "linux/amd64", IMAGE, timeout=150)
    (image,) = json.loads(docker("image", "inspect", IMAGE))
    require(
        image["Id"] == record["config"]
        and image["Os"] == "linux"
        and image["Architecture"] == "amd64"
        and not image["Config"].get("Volumes")
    )
    cid = docker(
        "create",
        "--pull=never",
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges=true",
        "--user",
        "65532:65532",
        "--pids-limit",
        "128",
        "--memory",
        "2g",
        "--memory-swap",
        "2g",
        "--cpus",
        "2",
        "--ulimit",
        "core=0:0",
        "--no-healthcheck",
        "--log-driver",
        "none",
        "--tmpfs",
        "/tmp:rw,nosuid,nodev,noexec,size=64m",
        "--mount",
        f"type=bind,src={model},dst=/model.gguf,readonly",
        "--entrypoint",
        "/app/llama-server",
        IMAGE,
        "-m",
        "/model.gguf",
        "--host",
        "127.0.0.1",
        "--port",
        "8080",
        "-ngl",
        "0",
        "-t",
        "2",
        "-c",
        "512",
        "-np",
        "1",
    ).decode()
    require(re.fullmatch("[a-f0-9]{64}", cid))
    try:
        docker("start", cid)
        print("Waiting for offline model readiness", flush=True)

        def request(route, *options):
            return docker(
                "exec",
                cid,
                "/usr/bin/curl",
                "-q",
                "--silent",
                "--max-time",
                "25",
                "--max-filesize",
                "65536",
                *options,
                "http://127.0.0.1:8080/" + route,
            )

        for _ in range(45):
            try:
                if json.loads(request("health", "--fail"))["status"] == "ok":
                    break
            except subprocess.CalledProcessError:
                require(docker("inspect", "-f", "{{.State.Running}}", cid) == b"true")
            time.sleep(1)
        else:
            raise ValueError("readiness timeout")
        print("Testing completion", flush=True)
        args = ["-H", "Content-Type: application/json", "-d"]
        response = json.loads(
            request(
                "completion",
                "--fail",
                *args,
                json.dumps(
                    {
                        "prompt": "The capital of France is",
                        "n_predict": 12,
                        "temperature": 0,
                        "stream": False,
                    }
                ),
            )
        )
        require(
            isinstance(response["content"], str)
            and response["content"].strip()
            and 0 < response["tokens_predicted"] <= 12
        )
        print("Testing rejection of malformed JSON", flush=True)
        status = request(
            "completion", "-o", "/dev/null", "-w", "%{http_code}", *args, "{"
        )
        require(status in (b"400", b"422"))
        print("Stopping server", flush=True)
        docker("stop", "--time", "15", cid)
        require(
            docker("inspect", "-f", "{{.State.ExitCode}} {{.State.OOMKilled}}", cid)
            == b"0 false"
        )
    finally:
        docker("rm", "-fv", cid)
    print(
        json.dumps(
            {
                "upstream": IMAGE,
                "fixture_sha256": CHECKSUM,
                "cpu_completion": True,
                "tokens": response["tokens_predicted"],
                "shutdown": True,
                "malformed_status": int(status),
            }
        )
    )


if __name__ == "__main__":
    try:
        with tempfile.TemporaryDirectory() as tmp:
            probe(Path(tmp))
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"Blocked, command exit {error.returncode}") from None
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        subprocess.TimeoutExpired,
    ) as error:
        raise SystemExit(f"Blocked, {type(error).__name__}") from None
