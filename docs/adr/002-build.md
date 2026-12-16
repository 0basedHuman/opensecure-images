# 002 — BuildKit for offline package assembly

Use this adapter for reviewed, shell-capable Linux bases and toolchains with
compatible ABI. The initial profile requires a shell in both build stages.
For a shell-free final stage or signed APK assembly, review an alternative
profile first. No family has been registered by this change.

## Inputs and trust boundaries

After G00, review the exact per-platform images, source commit, package
versions, signatures, rights and provenance. Fetch package bytes in a
separate isolated job and verify them against independently authenticated
upstream checksums. Place only approved artifacts under a private cache
directory, named by lowercase SHA-256 hex. The adapter checks each file
again while copying into a fresh context with a 4 GiB aggregate cap.
Missing, substituted or symlinked files fail. Hash verification alone
cannot establish publisher identity.

In images/ID/build.json supply two arrays of reviewed single-line shell
commands named build and runtime. Each must be nonempty. Never translate
upstream text directly into commands. The builder stage receives package
bytes in /inputs by hash. Assemble the runtime tree under /out. The final
stage copies this tree over the base and runs the runtime steps. Preserve
the package database, licenses, notices, certificates and ownership.
Validate ABI, ELF dependencies and scanner coverage independently.
The generated Dockerfile fixes both FROM digests, disables RUN networking,
and sets the catalog entrypoint and numeric user.

## Execution

Register BuildKit in images.adapters.REGISTRY for the reviewed variant
and build operation. Supply a separately approved canonical lock digest
(images.catalog.digest), cache directory, new output directory, absolute
Unix socket of an isolated rootless BuildKit daemon and reviewed source
epoch. Never derive approval from a caller's proposed lock. Pin the client
and daemon before enabling an adapter. Run on an ephemeral credential-free
runner with CPU, memory, disk, egress and job limits. The client applies
the catalog timeout. Destroy the runner on cancellation. Registry pulls
by the daemon require separate network controls.

Use PYTHONPATH=src uv run --locked python -m images build ID --arch ARCH.
The [OCI exporter](https://docs.docker.com/build/exporters/oci-docker/)
writes a layout under the new output directory. The adapter checks the
manifest digest, referenced blobs, platform, user and entrypoint before
moving the verified layout to oci/. Use a fresh destination on retry.
No registry write, signing or release decision occurs. Continue with
independent SBOM, scan, functional, policy and reproduction gates.

Run uv run --locked pytest tests/test_buildkit.py for the fixture suite.
The socket and buildctl are simulated. Live builder compatibility,
package installation, isolation, runtime and reproducibility remain
unverified until an eligible family runs on an authorized builder.

## Prebuild decision

The builder requires a second independently authenticated canonical digest for
`research/<variant-id>-<architecture>.json`. The record binds variant ID,
architecture, lock digest, exact upstream platform reference, an explicit
no-equivalent determination and the survey timestamp. The default survey
freshness limit is 30 days, chosen for this implementation. Refresh sooner
on material upstream changes. Review the underlying nine evidence objects
listed in `src/images/opportunity.py` before approving the digest. The code
checks identifiers and digest syntax. It cannot establish legal rights,
verify underlying evidence or authorize itself. No production decision or
approved digest has been supplied. See the fixture in tests/test_buildkit.py.

Each evidence hash resolves to a sanitized supporting document at
`research/evidence/<lowercase-sha256-hex>` up to 16 MiB. The verifier reads
and checks its bytes. Store a reviewed redacted index when primary records
must remain private. The external reviewer must check the index against
the original records.
