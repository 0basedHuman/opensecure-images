"""Fixture-only verification of isolation options and failure cleanup."""

import json
import subprocess
from types import SimpleNamespace

import pytest
from e2e import control


@pytest.mark.parametrize(
    "fault",
    ["none", "identity", "auth", "version", "oom", "cleanup", "start", "killed"],
)
def test_control(monkeypatch, tmp_path, fault):
    created = []
    removed = []
    volumes = []

    def run(argv, **kwargs):
        assert argv[:3] == ["docker", "--host", "unix:///var/run/docker.sock"]
        assert set(kwargs["env"]) == {"PATH", "HOME", "DOCKER_CONFIG"}
        assert kwargs["capture_output"] and kwargs["check"] and kwargs["timeout"] > 0
        cmd, *args = argv[3:]
        result = b""
        if cmd == "image":
            ref = args[-1]
            result = json.dumps(
                [
                    {
                        "Id": control.CONFIG[ref] if fault != "identity" else "changed",
                        "Os": "linux",
                        "Architecture": "amd64",
                        "Config": {
                            "Volumes": {"/var/lib/postgresql/data": {}}
                            if ref == control.PG
                            else None
                        },
                    }
                ]
            ).encode()
        elif cmd == "volume":
            if args[0] == "create":
                volumes.append(args[-1])
            else:
                assert args[0] == "rm"
                volumes.remove(args[-1])
        elif cmd == "create":
            created.append(args[1])
            assert {
                "--read-only",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges=true",
                "--log-driver=json-file",
            } <= set(args)
            if control.CLIENT in args:
                assert "--init" in args
                assert "--network=container:" + created[1] in args
            else:
                assert "--network=none" in args
            if control.CODER in args:
                assert "CODER_ACCESS_URL=http://127.0.0.1:3000" in args
                assert "CODER_TELEMETRY_ENABLE=false" in args
                assert "CODER_CACHE_DIRECTORY=/cache" in args
                assert (
                    "--tmpfs=/cache:rw,noexec,nodev,nosuid,size=1024m,uid=999,gid=999,mode=0700"
                    in args
                )
                assert "--memory=1536m" in args
                assert "--external-auth-github-default-provider-enable=false" in args
                assert not any(arg.startswith("CODER_EXTERNAL_AUTH_") for arg in args)
                assert args[args.index("--mount") + 1].endswith(",readonly")
        elif cmd == "inspect":
            result = json.dumps(
                {
                    "Running": True,
                    "OOMKilled": fault == "oom",
                    "ExitCode": 137 if fault == "killed" else 0,
                }
            ).encode()
        elif cmd == "start" and fault == "start" and args[0].endswith("-api"):
            raise subprocess.CalledProcessError(1, "docker")
        elif cmd == "exec" and "curl" in args:
            if args[-1].endswith("/buildinfo"):
                result = json.dumps(
                    {"version": "other" if fault == "version" else "v2.39.7+test"}
                ).encode()
            elif "-w" in args:
                result = b"200" if fault == "auth" else b"401"
        elif cmd == "rm":
            removed.append(args[-1])
            if fault == "cleanup" and len(removed) == 1:
                raise subprocess.CalledProcessError(1, "docker")
        return SimpleNamespace(stdout=result, stderr=b"")

    monkeypatch.setattr(subprocess, "run", run)
    if fault == "none":
        control.probe(str(tmp_path))
        assert len(created) == 3
    else:
        with pytest.raises((ValueError, subprocess.CalledProcessError)):
            control.probe(str(tmp_path))
    assert removed == created[::-1]
    assert not volumes
