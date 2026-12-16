# 001 — Discovery and variant contracts

Use Python 3.10+, uv.lock and JSON Schema 2020-12. Read a strict JSON subset
of YAML to keep duplicate keys, implicit conversions and custom constructors
out of review. See the executable contract in src/images/catalog.py and the
fixture in tests/test_platform.py. Keep identifiers, engine choice, UID/GID,
test requirements, dependency checksums and an exclusive UTC EOL date in the
manifest. Keep source commit, dependency pins, OCI indexes, architecture
digests and intent/context hashes in the lock. Hash the complete context,
including file modes. Use a clean checkout with consistent umask. Symlinks
and special files are unsupported.

## Local use

From the repository root with uv available, run

```sh
uv sync --locked
uv run --locked pytest tests/test_platform.py
uv run --locked ruff check src/images tests/test_platform.py
export PYTHONPATH=src
uv run --locked python -m images validate
uv run --locked python -m images report
uv run --locked python -m images discover
uv run --locked python -m images plan
```

Each command accepts a trailing variant ID. Empty results mean zero variants.
Exit 1 indicates blocked execution and exit 2 indicates argument misuse.
A run UUID correlates JSON logs. Never use an empty successful validation as
a release decision.

After G00, add the reviewed manifest and context under images/ID. With crane
on PATH, run `python -m images resolve ID` in the uv environment. The proposal
at results.ID.proposal is the entire proposed lock. Review and save that
object to catalog/ID.lock.json. Verify all signatures, source correspondence,
licenses and actual checksums independently. Resolve and discover have no
write access requirement. Discovery omits unchanged proposals. A base,
toolchain, package pin or context change triggers review with the same
application version. No update PR is created automatically.

Stable releases use GitHub releases/latest and resolve the tag to a commit.
Only three decimal components with optional lowercase v and no leading
zeros, prerelease suffix or build metadata qualify under this profile.
Reject conflicting upstream stable labels and review other naming schemes.
Snapshots use HEAD and an explicit snapshot identifier. Registry reads bind
platform resolution to the index digest and check architecture and OS in the
config. A release and a registry tag observed together can still refer to
different code. Missing or deleted releases block resolution. Retractions,
advisories, provenance, dependency feeds, tag rewrites, version rollback and
upstream license changes need separate review. Use anonymous isolated
egress-restricted discovery jobs with pinned tools and workflow timeouts.

## Stage boundaries

* build ID --arch ARCH produces a digest. test, scan and rescan also require
  --digest SHA256. Register reviewed adapters by ID and operation in
  src/images/adapters.py only after qualification. No executable comes from
  manifest data. Every adapter must use Stage.reference for platform refs,
  verify inputs, apply resource limits and return arch, digest, passed and
  lock_hash (canonical JSON digest). The registry starts empty. Unavailable
  operations fail closed.
* compare ID --baseline DIR --directory DIR normalizes both bundles and
  computes package and finding differences. Match scanner databases,
  architectures, version, coverage and fixtures separately before interpreting
  deltas. Only use sanitized evidence directories.
* verify ID and promote ID accept --directory DIR --arch ARCH --digest SHA256
  --manifest-sha256 HEX. Supply the preflight manifest hash via a trusted
  channel. The manifest lock_sha256 uses the same canonical JSON digest as
  lock_hash with the sha256 prefix removed. Use images.catalog.digest
  on the parsed lock, independent of whitespace and object key order.
  Checksums of transported files still cover exact raw bytes. Both commands
  run the security preflight only. No publishing credentials, registry writes,
  aliases or approval mechanisms exist in this CLI.

## Read-only integration observations

On 2026-12-16 UTC, images.discovery.github returned commit
`c7cd0c472cdb9cee13d1c812f0e0ca2bd0015fbe` from
[Coder HEAD](https://api.github.com/repos/coder/images/commits/HEAD).
resolve_image on docker.io/codercom/example-minimal:latest returned index
`sha256:3aefa2d5994ab0a0b29cd373ccc173a99d94840880af2e6170dc1c10d17b6fc0`
and linux/amd64
`sha256:0ee3bc530e6f4c083a1749b513293be6bf7fb12af51a1470bf1e23d933d9a9b8`.
The [go-containerregistry release](https://api.github.com/repos/google/go-containerregistry/releases/latest)
resolved to v0.22.1 and commit `8a72a424fdecb4caa14f2d525e5d2503331442b5`.
These smoke checks do not qualify a candidate.
