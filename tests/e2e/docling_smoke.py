"""Manual upstream-only smoke. No host access, exported port or service logs."""

import hashlib
import json
import os
import platform
import subprocess
import tempfile
import uuid
from pathlib import Path

DIGEST = "sha256:ae7f6a2846b5206652ec18c3a922865c7225a3b2ba50c9940870f9e9ae27abfc"
CONFIG = "sha256:9b18e628ef69814209ac54537d8f0b919155cb9ae646eded9cadd67227ac3abf"
IMAGE = "quay.io/docling-project/docling-serve-cpu@" + DIGEST
ARCH = "linux/amd64"


def pdf():
    stream = b"BT /F1 18 Tf 72 700 Td (Cobalt meadow 731) Tj ET\n"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream",
    ]
    data = b"%PDF-1.4\n"
    xref = b"xref\n0 6\n0000000000 65535 f \n"
    for i, obj in enumerate(objects, 1):
        xref += b"%010d 00000 n \n" % len(data)
        data += b"%d 0 obj\n" % i + obj + b"\nendobj\n"
    return (
        data
        + xref
        + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % len(data)
    )


FIXTURES = {
    "text": b"# Violet orchard 418\n\nA synthetic text document.\n",
    "pdf": pdf(),
    "malformed": b"%PDF-1.4\ninvalid\n",
}
# This program runs inside the upstream container. Only exit codes cross the boundary.
CLIENT = r"""
import http.client,json,os,sys,time
case=sys.argv[1]
if os.getuid()!=1001 or os.access("/etc",os.W_OK):
    sys.exit(10)
if case=="ready":
    for _ in range(60):
        try:
            client=http.client.HTTPConnection("127.0.0.1",5001,timeout=1)
            client.request("GET","/health")
            if client.getresponse().status==200:
                sys.exit(0)
        except (OSError,http.client.HTTPException):
            pass
        finally:
            client.close()
        time.sleep(1)
    sys.exit(11)
doc=sys.stdin.buffer.read(4097)
if not 0<len(doc)<=4096:
    sys.exit(12)
kind,mime=("md","text/markdown") if case=="text" else ("pdf","application/pdf")
body=b""
for field,value in [("from_formats",kind),("to_formats","md"),("do_ocr","false"),("do_table_structure","false")]:
    body+=f'--osi123\r\nContent-Disposition: form-data; name="{field}"\r\n\r\n{value}\r\n'.encode()
body+=f'--osi123\r\nContent-Disposition: form-data; name="files"; filename="fixture.{kind}"\r\nContent-Type: {mime}\r\n\r\n'.encode()
body+=doc+b"\r\n--osi123--\r\n"
client=http.client.HTTPConnection("127.0.0.1",5001,timeout=100)
client.request("POST","/v1/convert/file",body,{"Content-Type":"multipart/form-data; boundary=osi123"})
response=client.getresponse()
if case=="malformed" and response.status in (400,415,422):
    sys.exit(0)
if response.status!=200:
    sys.exit(13)
raw=response.read(1048577)
if len(raw)>1048576:
    sys.exit(14)
result=json.loads(raw)
if case=="malformed":
    sys.exit(0 if result.get("status")=="failure" else 15)
if result.get("status")!="success":
    sys.exit(16)
content=result["document"]["md_content"]
expected="Violet orchard 418" if case=="text" else "Cobalt meadow 731"
if expected not in " ".join(content.split()):
    sys.exit(17)
"""


def smoke(home, report):
    def docker(*args, timeout=20, data=b"", capture=False):
        return subprocess.run(
            ["docker", *args],
            input=data,
            timeout=timeout,
            check=True,
            stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={"PATH": os.environ["PATH"], "HOME": home, "DOCKER_CONFIG": home},
        ).stdout

    row = json.loads(Path("docs/baseline/docling-serve.json").read_text())
    if (row["digest"], row["config"], row["platform"], row["user"]) != (
        DIGEST,
        CONFIG,
        ARCH,
        "1001",
    ) or platform.machine() != "x86_64":
        raise ValueError("pin mismatch")
    if (
        docker(
            "version", "--format", "{{.Server.Os}}/{{.Server.Arch}}", capture=True
        ).strip()
        != ARCH.encode()
    ):
        raise ValueError("wrong daemon")
    docker("pull", "--platform", ARCH, IMAGE, timeout=300)
    info = docker(
        "image",
        "inspect",
        "--format",
        "{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}} {{if .Config.Volumes}}1{{else}}0{{end}}",
        IMAGE,
        capture=True,
    )
    if info.strip() != f"{CONFIG} {ARCH} 1001 0".encode():
        raise ValueError("image mismatch")
    name = "docling-smoke-" + uuid.uuid4().hex
    try:
        docker(
            "run",
            "--detach",
            "--name",
            name,
            "--pull=never",
            "--network=none",
            "--read-only",
            "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=512m,mode=1777",
            "--user=1001:1001",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--memory=5g",
            "--memory-swap=5g",
            "--cpus=2",
            "--pids-limit=256",
            "--log-driver=none",
            IMAGE,
            timeout=45,
        )
        for case, data in [("ready", b""), *FIXTURES.items()]:
            report[case] = "failed"
            try:
                docker(
                    "exec",
                    "-i",
                    name,
                    "python",
                    "-I",
                    "-c",
                    CLIENT,
                    case,
                    data=data,
                    timeout=135,
                )
            except subprocess.CalledProcessError as exc:
                report[case] = {
                    10: "permissions",
                    11: "not_ready",
                    12: "input_size",
                    13: "http_error",
                    14: "output_size",
                    15: "missing_rejection",
                    16: "conversion_failed",
                    17: "missing_text",
                }.get(exc.returncode, "execution_failed")
                if case == "ready":
                    return
            else:
                report[case] = "passed"
    finally:
        report["cleanup"] = "failed"
        docker("rm", "-f", "-v", name, timeout=30)
        report["cleanup"] = "passed"


def main():
    report = dict.fromkeys(["ready", *FIXTURES, "cleanup"], "not_run")
    error = None
    try:
        with tempfile.TemporaryDirectory() as home:
            smoke(home, report)
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        TypeError,
    ) as exc:
        error = type(exc).__name__
    print(
        json.dumps(
            {
                "upstream": IMAGE,
                "platform": ARCH,
                "error": error,
                "checks": report,
                "fixture_sha256": {
                    k: hashlib.sha256(v).hexdigest() for k, v in FIXTURES.items()
                },
            }
        )
    )
    return int(error is not None or any(value != "passed" for value in report.values()))


if __name__ == "__main__":
    raise SystemExit(main())
