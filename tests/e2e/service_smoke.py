"""Manual upstream test on a disposable hosted runner. Keep model outputs private."""

import argparse
import hashlib
import json
import math
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

SERVICES = {
    "infinity": (
        "ghcr.io/michaelfeil/infinity_v3",
        8080,
        [
            "sentence-transformers/all-MiniLM-L6-v2",
            "cross-encoder/ms-marco-MiniLM-L6-v2",
        ],
    ),
    "speaches": (
        "ghcr.io/speaches-ai/speaches",
        8000,
        ["Systran/faster-whisper-tiny.en"],
    ),
    "xinference": ("docker.io/xprobe/xinference", 9997, ["BAAI/bge-small-en-v1.5"]),
}
FIX = Path("tests/fixtures")
AUDIO = "78c20f03b5b272a65ec3b0e64fcf80bd68440044ebe802f2960521826de45cd3"


def require(condition):
    if not condition:
        raise ValueError("invalid evidence")


def run(*args, timeout=60, payload=None):
    return subprocess.run(
        args,
        env={
            "PATH": "/usr/bin:/bin:/usr/local/bin",
            "HOME": "/nonexistent",
            "DOCKER_CONFIG": "/nonexistent",
        },
        stdin=None if payload is not None else subprocess.DEVNULL,
        input=payload,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
        timeout=timeout,
    ).stdout


def fixtures(root, family):
    pins = json.loads((FIX / "models.json").read_text())
    root.mkdir()
    for i, repo in enumerate(SERVICES[family][2]):
        record = pins[repo]
        ref = record["revision"]
        require(re.fullmatch("[0-9a-f]{40}", ref))
        folder = root / str(i)
        if family == "speaches":
            cache = root / ("models--" + repo.replace("/", "--"))
            (cache / "refs").mkdir(parents=True)
            (cache / "refs/main").write_text(ref)
            folder = cache / "snapshots" / ref
            require(
                hashlib.sha256((FIX / "speech.wav").read_bytes()).hexdigest() == AUDIO
            )
            shutil.copyfile(FIX / "speech.wav", root / "speech.wav")
        for file, (size, sha) in record["files"].items():
            require(
                re.fullmatch(
                    r"(?:1_Pooling/)?[a-zA-Z0-9_]+[.](?:json|safetensors|txt|md)", file
                )
                or (family == "speaches" and file == "model.bin")
            )
            require(0 < size < 160000000)
            dest = folder / file
            dest.parent.mkdir(parents=True, exist_ok=True)
            run(
                "curl",
                "-q",
                "-fsSL",
                "--proto",
                "=https",
                "--max-redirs",
                "4",
                "--max-time",
                "90",
                "--retry",
                "2",
                "--max-filesize",
                # A redirect body can be larger than a small config file.
                str(max(size, 65536)),
                "-o",
                str(dest),
                f"https://huggingface.co/{repo}/resolve/{ref}/{file}",
                timeout=190,
            )
            require(
                dest.stat().st_size == size
                and hashlib.sha256(dest.read_bytes()).hexdigest() == sha
            )
    for p in [root, *root.rglob("*")]:
        p.chmod(0o755 if p.is_dir() else 0o444)


def model_api_ready(request, family):
    code, _ = request("/v1/models", timeout=2)
    if code in (401, 403):
        if family == "xinference":
            status, data = request("/v1/admin/setup/status", timeout=2)
            if (
                status == 200
                and isinstance(data, dict)
                and data.get("needs_setup") is True
                and data.get("initialized") is False
            ):
                print("Blocked by required first-run account setup", flush=True)
        raise PermissionError("model endpoint requires authorization")
    return code == 200


def bootstrap(request, log):
    code, status = request("/v1/admin/setup/status")
    require(
        code == 200
        and status.get("needs_setup") is True
        and status.get("initialized") is False
    )
    tokens = set(re.findall(rb"(?m)^  Setup token: ([A-Za-z0-9_.-]{12,256})\s*$", log))
    require(len(tokens) == 1)
    account = {"username": "fixtureadmin", "password": "Aa9!" + secrets.token_hex(20)}
    code, _ = request(
        "/v1/admin/setup", dict(account, setup_token=tokens.pop().decode("ascii"))
    )
    require(code in (200, 201))
    code, session = request("/token", account)
    require(code == 200)
    token = session["access_token"]
    require(re.fullmatch("[a-zA-Z0-9_.=-]{16,8192}", token))
    return token


def check_vectors(response):
    rows = response["data"]
    require(len(rows) == 2)
    vectors = [row["embedding"] for row in rows]
    require(vectors[0] != vectors[1])
    for v in vectors:
        require(
            len(v) == 384
            and all(type(x) in (int, float) and math.isfinite(x) for x in v)
            and any(v)
        )


def probe(family, root):
    repo, port, _ = SERVICES[family]
    baseline = json.loads(Path(f"docs/baseline/{family}.json").read_text())
    digest = baseline["digest"]
    require(
        re.fullmatch("sha256:[0-9a-f]{64}", digest)
        and baseline["platform"] == "linux/amd64"
    )
    image = repo + "@" + digest
    print("Fetching checked fixtures for", family, flush=True)
    fixtures(root, family)
    print("Pulling", image, flush=True)
    run("docker", "pull", "--platform", "linux/amd64", image, timeout=360)
    (info,) = json.loads(run("docker", "image", "inspect", image))
    require(
        info["Id"] == baseline["config"]
        and info["Architecture"] == "amd64"
        and info["Os"] == "linux"
        and not info["Config"].get("Volumes")
    )
    cid = "probe-" + uuid.uuid4().hex
    args = []
    flags = [
        "HOME=/tmp",
        "HF_HUB_OFFLINE=1",
        "TRANSFORMERS_OFFLINE=1",
        "OMP_NUM_THREADS=2",
        "HF_HUB_DISABLE_TELEMETRY=1",
        "PIP_NO_INDEX=1",
        "UV_OFFLINE=1",
    ]
    if family == "infinity":
        args = [
            "--model-id",
            "/fixture/0",
            "--model-id",
            "/fixture/1",
            "--served-model-name",
            "embed",
            "--served-model-name",
            "rank",
            "--port",
            "8080",
            "--hostname",
            "127.0.0.1",
            "--dtype",
            "float32",
        ]
        flags += ["HUGGINGFACE_HUB_CACHE=/tmp/cache", "RAYON_NUM_THREADS=2"]
    elif family == "speaches":
        flags += [
            "HF_HUB_CACHE=/fixture",
            "ENABLE_UI=false",
            "WHISPER__INFERENCE_DEVICE=cpu",
            "WHISPER__COMPUTE_TYPE=int8",
            "WHISPER__TTL=0",
            "UVICORN_HOST=127.0.0.1",
        ]
    else:
        args = [
            "/bin/sh",
            "-ec",
            'umask 077; exec "$@" >/tmp/qa-startup.log 2>&1',
            "qa",
            "xinference-local",
            "--host",
            "127.0.0.1",
            "--port",
            "9997",
        ]
        flags += [
            "XINFERENCE_HOME=/tmp/xinference",
            "XINFERENCE_ENABLE_VIRTUAL_ENV=0",
            "XINFERENCE_DISABLE_METRICS=1",
        ]

    bearer = None

    def request(endpoint, data=None, extra=(), timeout=35):
        opts = (
            ["-H", "Content-Type: application/json", "-d", json.dumps(data)]
            if data is not None
            else []
        )
        payload = None
        if family == "xinference":
            lines = []
            if bearer:
                lines.append('header = "Authorization: Bearer ' + bearer + '"')
            if data is not None:
                lines.extend(
                    [
                        'header = "Content-Type: application/json"',
                        "data = " + json.dumps(json.dumps(data)),
                    ]
                )
            payload = ("\n".join(lines) + "\n").encode()
            opts = ["--config", "-"]
        result = run(
            "docker",
            "exec",
            "-i",
            cid,
            "curl",
            "-q",
            "-s",
            "--max-time",
            str(timeout),
            "--max-filesize",
            "1048576",
            "-w",
            "\n%{http_code}",
            *opts,
            *extra,
            f"http://127.0.0.1:{port}" + endpoint,
            timeout=timeout + 5,
            payload=payload,
        )
        body, code = result.rsplit(b"\n", 1)
        print(endpoint, int(code), flush=True)
        if int(code) >= 400:
            return int(code), None
        return int(code), json.loads(body) if body.strip() else None

    def ok(*a, **kw):
        code, result = request(*a, **kw)
        require(200 <= code < 300)
        return result

    try:
        print("Starting restricted service", flush=True)
        run(
            "docker",
            "run",
            "--detach",
            "--name",
            cid,
            "--pull=never",
            "--network=none",
            "--read-only",
            "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=768m,mode=1777",
            "--user",
            "1000:1000",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--memory=5g",
            "--memory-swap=5g",
            "--cpus=2",
            "--pids-limit=384",
            *(
                ["--log-driver=none"]
                if family == "xinference"
                else [
                    "--log-driver=json-file",
                    "--log-opt=max-size=1m",
                    "--log-opt=max-file=1",
                ]
            ),
            "--no-healthcheck",
            "--mount",
            f"type=bind,src={root},dst=/fixture,readonly",
            *[a for val in flags for a in ("-e", val)],
            image,
            *args,
        )
        for _ in range(60):
            if (
                run("docker", "inspect", "-f", "{{.State.Running}}", cid).strip()
                != b"true"
            ):
                raise ValueError("stopped")
            try:
                if family == "xinference":
                    code, _ = request("/v1/models", timeout=2)
                    if code == 401:
                        break
                    require(code in (502, 503))
                elif model_api_ready(request, family):
                    break
            except subprocess.CalledProcessError:
                pass
            time.sleep(2)
        else:
            raise TimeoutError()
        if family == "xinference":
            bearer = bootstrap(
                request,
                run(
                    "docker", "exec", cid, "head", "-c", "524288", "/tmp/qa-startup.log"
                ),
            )
            require(model_api_ready(request, family))
            print("Disposable authenticated session verified", flush=True)
        inputs = ["Clear blue sky", "Piano sonata"]
        if family == "infinity":
            check_vectors(ok("/v1/embeddings", {"model": "embed", "input": inputs}))
            ranking = ok(
                "/rerank",
                {
                    "model": "rank",
                    "query": "Capital of France",
                    "texts": ["Piano music", "Paris is the capital of France."],
                },
            )
            if isinstance(ranking, dict):
                ranking = ranking["results"]
            require(
                len(ranking) == 2
                and ranking[0]["index"] == 1
                and ranking[1]["index"] == 0
            )
            scores = [
                item.get("score", item.get("relevance_score")) for item in ranking
            ]
            require(all(math.isfinite(x) for x in scores) and scores[0] > scores[1])
            require(
                request("/v1/embeddings", {"model": "embed", "input": {"bad": 1}})[0]
                in (400, 422)
            )
        elif family == "speaches":
            opts = [
                "-F",
                "model=Systran/faster-whisper-tiny.en",
                "-F",
                "language=en",
                "-F",
                "vad_filter=false",
                "-F",
                "response_format=json",
                "-F",
            ]
            response = ok(
                "/v1/audio/transcriptions",
                extra=[*opts, "file=@/fixture/speech.wav"],
                timeout=90,
            )
            words = set(re.findall("[a-z]+", response["text"].lower()))
            require(
                len(words.intersection({"quick", "brown", "fox", "lazy", "dog"})) >= 3
            )
            require(
                request(
                    "/v1/audio/transcriptions",
                    extra=[*opts, "file=@/dev/null;filename=bad.wav"],
                )[0]
                in (400, 415, 422)
            )
        else:
            model = "qa-local"
            ok(
                "/v1/models",
                {
                    "model_uid": model,
                    "model_name": "bge-small-en-v1.5",
                    "model_type": "embedding",
                    "model_engine": "sentence_transformers",
                    "model_path": "/fixture/0",
                    "n_gpu": None,
                    "enable_virtual_env": False,
                    "trust_remote_code": False,
                },
                timeout=150,
            )

            def listed():
                return model in [item["id"] for item in ok("/v1/models")["data"]]

            require(listed())
            check_vectors(ok("/v1/embeddings", {"model": model, "input": inputs}))
            ok("/v1/models/" + model, extra=["-X", "DELETE"])
            require(not listed())
        print("Checking bounded shutdown", flush=True)
        run("docker", "stop", "--time", "20", cid)
        require(
            run(
                "docker",
                "inspect",
                "-f",
                "{{.State.OOMKilled}} {{.State.ExitCode}}",
                cid,
            ).strip()
            in (b"false 0", b"false 143")
        )
    finally:
        try:
            if sys.exc_info()[0] is not None:
                # Only constant labels can reach the CI log.
                out = subprocess.run(
                    ["docker", "exec", cid, "tail", "-100", "/tmp/qa-startup.log"]
                    if family == "xinference"
                    else ["docker", "logs", "--tail", "100", cid],
                    check=False,
                    timeout=15,
                    env={
                        "PATH": os.environ["PATH"],
                        "HOME": "/nonexistent",
                        "DOCKER_CONFIG": "/nonexistent",
                    },
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                ).stdout.lower()
                for label in (
                    "read-only file system",
                    "permission denied",
                    "not found",
                    "no such file",
                    "invalid value",
                    "unexpected argument",
                    "localentrynotfound",
                    "validation error",
                    "connection refused",
                    "traceback",
                    "unable to",
                    "moduleNotFoundError",
                    "panic",
                    "not supported",
                    "failed to load",
                    "invalid model",
                    "unexpected keyword",
                    "multiple values",
                    "no space",
                    "unsupported",
                    "not available",
                    "not registered",
                    "no available",
                    "model path",
                    "not exist",
                    "typeerror",
                    "valueerror",
                    "runtimeerror",
                    "cannot import",
                    "missing",
                    "offline mode",
                    "unrecognized arguments",
                    "not installed",
                    "no such option",
                ):
                    if label.lower().encode() in out:
                        print("diagnostic", label)
        finally:
            run("docker", "rm", "-fv", cid)
    print("Upstream-only behavioral checks and cleanup passed", family, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("family", choices=sorted(SERVICES))
    args = parser.parse_args()
    require(
        os.environ.get("GITHUB_REPOSITORY") == "0basedHuman/opensecure-images"
        and os.environ.get("GITHUB_REF") == "refs/heads/main"
        and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
        and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
        and platform.machine() == "x86_64"
    )
    try:
        with tempfile.TemporaryDirectory() as directory:
            probe(args.family, Path(directory) / "fixture")
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        trace = exc.__traceback__
        while trace.tb_next and trace.tb_next.tb_frame.f_code.co_filename == __file__:
            print("diagnostic line", trace.tb_lineno)
            trace = trace.tb_next
        print(
            "Blocked",
            type(exc).__name__,
            getattr(exc, "returncode", None),
            trace.tb_lineno,
        )
        sys.exit(1)
