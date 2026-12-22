"""Upstream health and authentication boundary only. No login or external listeners."""

import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

PG = "docker.io/library/postgres@sha256:da65aeb3d0418e47f1939a325595e6d33d2679bba09a8b52dbca501ce9f705f6"
CODER = "ghcr.io/coder/coder@sha256:4ed9228e5659f333856285c94f8dcfc6206dee25b7d2b7da0c245c7fbfddf6e2"
CLIENT = "docker.io/codercom/example-minimal@sha256:0ee3bc530e6f4c083a1749b513293be6bf7fb12af51a1470bf1e23d933d9a9b8"
CONFIG = {
    PG: "sha256:2124713147eba71a96bc8d4ba2614cb30f5ff42da4326afaaaff0f53cfdd5164",
    CODER: "sha256:5d659eacb8d2f6f42706879fd8d1ea0638410d45bddfee161d5f71c788432da7",
    CLIENT: "sha256:9e721be57df7e19adbd8536f9dd94cfda35aa5c5cc90bb90b8fb9a14f232b34c",
}
SOCKET = "/var/run/postgresql"
URL = "http://127.0.0.1:3000"
FLAGS = [
    "--pull=never",
    "--platform=linux/amd64",
    "--read-only",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges=true",
    "--no-healthcheck",
    "--log-driver=json-file",
    "--log-opt=max-size=1m",
    "--log-opt=max-file=1",
    "--pids-limit=256",
    "--memory=1536m",
    "--memory-swap=1536m",
    "--cpus=2",
    "--tmpfs=/tmp:rw,noexec,nodev,nosuid,size=256m,mode=1777",
]

# Only the disposable database container can see this writable data directory.
START = """
test "$(id -u)" = 999
initdb -D "$PGDATA" --auth-local=peer --auth-host=scram-sha-256
exec postgres -D "$PGDATA" -c listen_addresses= -c unix_socket_directories=/var/run/postgresql
"""
# Narrow peer access before attaching the API. No password, trust rule or TCP listener.
SETUP = """
psql -X -v ON_ERROR_STOP=1 -d postgres -c 'CREATE ROLE coder LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE'
createdb -O coder coder
echo 'local coder coder peer map=fixture' > "$PGDATA/pg_hba.conf"
echo 'fixture postgres coder' > "$PGDATA/pg_ident.conf"
pg_ctl -D "$PGDATA" reload
sleep 1
psql -X -v ON_ERROR_STOP=1 -U coder -d coder -c 'SELECT 1'
if psql -X -U postgres -d postgres -c 'SELECT 1'; then exit 1; fi
"""


def require(ok):
    if not ok:
        raise ValueError("control check failed")


def probe(directory):
    def docker(*args, timeout=30):
        result = subprocess.run(
            ["docker", "--host", "unix:///var/run/docker.sock", *args],
            env={
                "PATH": os.environ["PATH"],
                "HOME": directory,
                "DOCKER_CONFIG": directory,
            },
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=True,
            timeout=timeout,
        )
        if args[0] == "logs":
            return result.stdout + result.stderr
        return result.stdout.strip()

    def state(name):
        return json.loads(docker("inspect", "--format", "{{json .State}}", name))

    def wait(name, cmd):
        for _ in range(60):
            require(state(name)["Running"] is True)
            try:
                return docker(*cmd, timeout=6)
            except subprocess.CalledProcessError:
                time.sleep(1)
        raise TimeoutError()

    require(
        json.loads(Path("docs/baseline/coder.json").read_text())["digest"]
        == CLIENT.split("@")[1]
    )
    for ref, config in CONFIG.items():
        print("Checking", ref, flush=True)
        docker("pull", "--platform=linux/amd64", ref, timeout=150)
        (info,) = json.loads(docker("image", "inspect", ref))
        require(
            info["Id"] == config
            and info["Os"] == "linux"
            and info["Architecture"] == "amd64"
        )
        require(
            set(info["Config"].get("Volumes") or {})
            == ({"/var/lib/postgresql/data"} if ref == PG else set())
        )

    name = "osi-" + uuid.uuid4().hex
    db, api, client, volume = [name + s for s in ("-db", "-api", "-client", "-socket")]
    mount = f"type=volume,src={volume},dst={SOCKET}"
    created = []

    def start(target, *args):
        docker("create", "--name", target, *FLAGS, *args)
        created.append(target)
        docker("start", target)

    docker("volume", "create", "--driver", "local", volume)
    try:
        print("Starting local-only database", flush=True)
        start(
            db,
            "--network=none",
            "--user=999:999",
            "--mount",
            mount,
            "--tmpfs=/var/lib/postgresql/data:rw,noexec,nosuid,nodev,size=512m,uid=999,gid=999,mode=0700",
            "--entrypoint=/bin/sh",
            PG,
            "-ec",
            START,
        )
        wait(db, ["exec", db, "pg_isready", "-U", "postgres"])
        print("Restricting database role and verifying peer authentication", flush=True)
        docker("exec", db, "sh", "-ec", SETUP)
        print("Starting isolated API", flush=True)
        start(
            api,
            "--network=none",
            "--user=999:999",
            "--mount",
            mount + ",readonly",
            "-e",
            "HOME=/tmp",
            "-e",
            "CODER_CACHE_DIRECTORY=/tmp/cache",
            "-e",
            "CODER_PG_CONNECTION_URL=postgres://coder@/coder?host=/var/run/postgresql&sslmode=disable",
            "-e",
            "CODER_ACCESS_URL=" + URL,
            "-e",
            "CODER_HTTP_ADDRESS=127.0.0.1:3000",
            "-e",
            "CODER_PROVISIONER_DAEMONS=0",
            "-e",
            "CODER_TELEMETRY_ENABLE=false",
            "-e",
            "CODER_UPDATE_CHECK=false",
            "-e",
            "CODER_OAUTH2_GITHUB_DEFAULT_PROVIDER_ENABLE=false",
            "--entrypoint=/opt/coder",
            CODER,
            "server",
            "--derp-server-stun-addresses=disable",
            # The legacy CODER_EXTERNAL_AUTH_ parser expects a numeric provider index.
            "--external-auth-github-default-provider-enable=false",
        )
        start(
            client,
            "--network=container:" + api,
            "--user=1000:1000",
            "--entrypoint=/bin/sleep",
            CLIENT,
            "180",
        )
        curl = [
            "exec",
            client,
            "curl",
            "-q",
            "-s",
            "--max-time",
            "3",
            "--max-filesize",
            "65536",
        ]
        wait(api, [*curl, "-f", URL + "/healthz"])
        print("Health passed", flush=True)
        info = json.loads(docker(*curl, "-f", URL + "/api/v2/buildinfo"))
        require(info["version"].split("+")[0] == "v2.39.7")
        print("Verified server version", flush=True)
        for endpoint in ["/api/v2/users/me", "/api/v2/workspaces"]:
            require(
                docker(*curl, "-o", "/dev/null", "-w", "%{http_code}", URL + endpoint)
                == b"401"
            )
            print(endpoint, "anonymous request denied", flush=True)
        for target in (client, api, db):
            docker("stop", "-t", "20", target)
            result = state(target)
            require(not result["OOMKilled"] and result["ExitCode"] in (0, 143))
    except Exception:
        for target in created:
            try:
                result = state(target)
                if type(result.get("ExitCode")) is int:
                    print(
                        "Exit code",
                        target.rsplit("-", 1)[-1],
                        result["ExitCode"],
                        "OOM",
                        result.get("OOMKilled") is True,
                    )
                log = docker("logs", "--tail", "80", target).lower()
            except subprocess.CalledProcessError as exc:
                log = exc.stderr or b""
            except (OSError, subprocess.TimeoutExpired):
                continue
            # Never emit raw output, user data, connection strings or credentials.
            for message in (
                "parse number",
                "directory is not",
                "owner",
                "directory permissions",
                "cache dir",
                "not writable",
                "noexec",
                "filesystem",
                "bootstrap",
                "bind",
                "port",
                "site",
                "create directory",
                "write",
                "cannot",
                "runtime",
                "user:",
                "uid",
                "executable",
                "not supported",
                "process",
                "not running",
                "sync",
                "failed to start",
                "connect to postgres",
                "unable to connect",
                "database",
                "ping",
                "get postgres",
                "create pubsub",
                "cluster host",
                "create coder api",
                "write config",
                "deployment id",
                "create derp",
                "external auth",
                "cache directory",
                "create cache",
                "cache-dir",
                "failed",
                "error",
                "github oauth",
                "github default",
                "create aibridged",
                "oidc",
                "no route",
                "network is unreachable",
                "listen",
                "ephemeral",
                "logs will stream",
                "unable",
                "directory",
                "no space",
                "access url",
                "tunnel",
                "hostname",
                "no address",
                "not a directory",
                "global-config",
                "sqlstate",
                "address",
                "x509",
                "auth",
                "unknown",
                "not exist",
                "forbidden",
                "not allowed",
                "feature",
                "localhost",
                "keygen",
                "empty",
                "required",
                "password",
                "exit status",
                "built-in",
                "permission denied",
                "read-only file system",
                "no such file",
                "unknown flag",
                "unknown user",
                "unknown command",
                "invalid",
                "failed to connect",
                "migration",
                "migrate",
                "extension",
                "superuser",
                "authentication failed",
                "connection refused",
                "no pg_hba.conf",
                "not permitted",
                "config",
                "postgres",
                "cache",
                "license",
                "panic",
                "terraform",
                "must be",
                "no such host",
                "stun",
                "unsupported",
                "not found",
                "provisioner",
                "missing",
            ):
                if message.encode() in log:
                    print("Diagnostic", target.rsplit("-", 1)[-1], message)
        raise
    finally:
        failed = False
        for target in reversed(created):
            try:
                docker("rm", "-fv", target)
            except subprocess.SubprocessError:
                failed = True
        docker("volume", "rm", volume)
        require(not failed)
    print("Upstream API and database checks and cleanup passed")


if __name__ == "__main__":
    require(
        os.getenv("RUNNER_ENVIRONMENT") == "github-hosted"
        and platform.machine() == "x86_64"
        and os.getenv("GITHUB_REPOSITORY") == "0basedHuman/opensecure-images"
        and os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch"
        and os.getenv("GITHUB_REF") == "refs/heads/main"
    )
    try:
        with tempfile.TemporaryDirectory() as directory:
            probe(directory)
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        trace = error.__traceback__
        while trace and trace.tb_frame.f_code.co_filename == __file__:
            print("Failed check at line", trace.tb_lineno)
            trace = trace.tb_next
        print("Blocked", type(error).__name__, getattr(error, "returncode", None))
        sys.exit(1)
