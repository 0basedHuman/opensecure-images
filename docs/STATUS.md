# PARTIAL / BLOCKED

## Disposable image build, December 27 UTC

The [BuildKit rehearsal](../.github/workflows/build-fixture.yml) builds a static Go test executable on two fresh Linux amd64 runners. The executable uses no application packages beyond Go's standard library. The Dockerfile copies it and both license texts into an empty filesystem. The fixture uses UID and GID 65532, no capabilities, no new privileges, no network, a read-only root and bounded memory and processes. It requires a successful normal invocation and exit 64 for bad input. Syft checks the local Docker archive for Go standard library coverage and emits SPDX and CycloneDX. The scanner download requires network access on the host. The test uses the hosted Docker daemon and a version check on the installed Go compiler. It cannot attest to builder isolation or supply-chain provenance.

The [initial attempt](https://github.com/0basedHuman/opensecure-images/actions/runs/52047381493) passed runtime and inventory tests but produced two different image IDs. [Normalizing input timestamps](https://github.com/0basedHuman/opensecure-images/actions/runs/52047482746) matched the executable layer. The second layer still differed despite identical license bytes. Commit b6ab0a5 moved both license files to the existing root to avoid an implicit directory creation.

The [final run](https://github.com/0basedHuman/opensecure-images/actions/runs/52047595512) produced identical local image IDs on both runners, `sha256:8b02af54b01712a2b2a5850c2a723eca5fa3ba32559befc08c73462c04e5291b`. Both runtime checks passed on each runner. The separately generated SBOM files had different hashes. No byte-identical SBOM claim is made.

The fixture is excluded from the product catalog and removed after testing. It exercises Docker Buildx independently of the qualified product adapter. It supplies no product qualification, vulnerability remediation, distribution rights or release approval. A local Docker image ID cannot be used as a registry manifest digest.

## Community terms and public evidence, December 27 UTC

The maintainer authorized [Apache-2.0](../LICENSE) for original project code under their control and best-effort community maintenance. Third-party obligations remain open. [Six public package SBOMs](sboms/README.md) cover 3,672 historical upstream records. The coordinator verified source hashes, reproduced the exports and checked each against the CycloneDX 1.6 JSON schema. These files do not authorize image distribution or satisfy release attestation requirements.

## Public repository, 2026-12-19 UTC

The owner authenticated as 0basedHuman. The coordinator created [0basedHuman/opensecure-images](https://github.com/0basedHuman/opensecure-images) as a public empty repository and pushed [364c9c4](https://github.com/0basedHuman/opensecure-images/commit/364c9c44aeca28404d47fcd4fa4632c231cba5ab) to main. The bootstrap used a direct push without a PR. The branch API reported main unprotected, no repository rulesets were listed, the Actions default token was read-only and no protected environment was observed. No protections or billing settings were changed. Treat the missing release controls as blocking.

| Actual initial run | Verified job result |
|---|---|
| [Validate](https://github.com/0basedHuman/opensecure-images/actions/runs/50471428781) | Success, 114 tests and 75 subtests passed on Linux |
| [Discovery](https://github.com/0basedHuman/opensecure-images/actions/runs/50471441853) | Success, no catalog targets |
| [Rescan](https://github.com/0basedHuman/opensecure-images/actions/runs/50471444548) | Success, no supported digests |
| [Rebuild](https://github.com/0basedHuman/opensecure-images/actions/runs/50471447776) | Success, no catalog targets |

The three maintenance executions were manual dispatches. [Full discovery](https://github.com/0basedHuman/opensecure-images/actions/runs/50471798598) and [scheduled discovery](https://github.com/0basedHuman/opensecure-images/actions/runs/50515178521) subsequently succeeded with the new six-reference observer. [A second scheduled run](https://github.com/0basedHuman/opensecure-images/actions/runs/50541145906) also completed discovery with no eligible targets. On December 20, scheduled [discovery](https://github.com/0basedHuman/opensecure-images/actions/runs/50683355319), [rescan](https://github.com/0basedHuman/opensecure-images/actions/runs/50603258985) and [rebuild](https://github.com/0basedHuman/opensecure-images/actions/runs/50613369368) ran successfully with no catalog targets. No released digest was scanned or rebuilt. [Anonymous registry discovery](../research/registry-20261219.json) found the llama.cpp server tag had moved since December 16. Preserve the earlier platform digest for matched rescans. The five other monitored tags were unchanged during that observation.

No eligible project builds, released digests, trusted signatures, public attestations, GPU or FIPS variants. There is no verified adoption, latency or reliability estimate.

## Coder control plane, December 22 UTC

[Isolated Coder control plane](https://github.com/0basedHuman/opensecure-images/actions/runs/50973794983) passed on Linux amd64 at 25f1e2d. Coder v2.39.7 started against PostgreSQL 16.16 over a peer-authenticated local socket. Health and build version checks passed. Anonymous requests to the current user and workspace list endpoints each returned HTTP 401. All three containers stopped and cleanup passed. [Failure history and reproduction](../examples/coder/README.md#replaying-the-isolated-api-check) cover the startup, storage and termination fixes. No Coder login, agent connection, SSH or candidate was exercised.

The security worker reviewed the CLI and exposed an implicit network assumption. The template now requires a dedicated internal bridge and the probe checks its identity before and after restart. Terraform validation passed locally using the existing locked provider cache. Negative cases used fixtures. [Validation](https://github.com/0basedHuman/opensecure-images/actions/runs/50973796753) passed 170 tests and 75 subtests. Real authenticated testing still requires an isolated provisioner, authorized disposable identity, private credential and state handling, custom CA fixture and qualified image.

[Scheduled discovery](https://github.com/0basedHuman/opensecure-images/actions/runs/50936885570) reported no eligible catalog targets. The read-only governance audit at 42f794f still reported unprotected main, fewer than two writer accounts and no release environment. Licensing and independent review remain open.

## Upstream checks, December 19–20 UTC

[Matched rescans](rescans/2026-12-19/README.md) covered all six original upstream digests with common database and binary hashes. A separate [Linux Coder scan](https://github.com/0basedHuman/opensecure-images/actions/runs/50471800685) ran all three scanners, generated three SBOM formats and measured the same 150 inventory records, 239 advisory-package groups and zero KEV matches as the December 19 local replay. Raw reports remain private. Review scanner differences before inferring applicability.

| Hosted Linux amd64 test | Scope |
|---|---|
| [Coder](https://github.com/0basedHuman/opensecure-images/actions/runs/50471656524) | Passed default user, privilege limits, shell, locale, CA bundle, curl, local Git commit and cleanup. A [follow-up](https://github.com/0basedHuman/opensecure-images/actions/runs/50727851208) passed with Pebble masked and recovered Git state after container replacement. No agent or SSH. [Package obligations](research/coder-rights.md) are open. |
| [llama.cpp](https://github.com/0basedHuman/opensecure-images/actions/runs/50524872232) | Offline Qwen CPU completion returned 12 tokens. Malformed JSON returned 400. Shutdown passed. |
| [Docling Serve](https://github.com/0basedHuman/opensecure-images/actions/runs/50524900418) | Readiness, synthetic Markdown and PDF conversion, malformed document rejection and cleanup passed. No OCR or tables. |
| [Infinity](https://github.com/0basedHuman/opensecure-images/actions/runs/50560885770) | Two distinct finite 384-dimensional embeddings, reranking, invalid request rejection and shutdown passed. |
| [Speaches](https://github.com/0basedHuman/opensecure-images/actions/runs/50560970448) | Synthetic speech transcription, malformed audio rejection and bounded shutdown passed with immediate unload. |
| [Xinference](https://github.com/0basedHuman/opensecure-images/actions/runs/50561321430) | Blocked. Model list returned 401. Setup status returned 200 and confirmed an uninitialized service. No model launched. Authentication remains enabled. |

The first [Infinity](https://github.com/0basedHuman/opensecure-images/actions/runs/50560802521) and [Xinference](https://github.com/0basedHuman/opensecure-images/actions/runs/50560807312) downloads hit the redirect response size limit. Commit f61728b allowed bounded redirects while retaining exact final size and digest checks. See [service fixtures and shutdown retry](research/service-fixtures.md) and [KEV triage](research/kev-triage.md).

These runs establish upstream behavior only. G00 and every release gate remain blocked for project variants.

## Latest verification

[40e23c7](https://github.com/0basedHuman/opensecure-images/actions/runs/50561221872) passed 132 tests and 75 subtests after enforcing complete scanner outputs and supporting nanosecond timestamps. [57a6407](https://github.com/0basedHuman/opensecure-images/actions/runs/50561321656) passed 135 tests and 75 subtests, including negative tests for partial scanner output and denied API access. [8bb56b3](https://github.com/0basedHuman/opensecure-images/actions/runs/50561461796) passed 137 tests and 75 subtests after adding normalized report and KEV hash requirements. All 36 private report hashes and the CISA snapshot matched the six public December 19 summaries on local recheck. The validation workflow checks code and metadata independently of the manual service runs. No worker independently reviewed these recent coordinator changes.

## Foundation

Three native workers used isolated Git worktrees. The coordinator reviewed and merged submitted work. Worker usage limits interrupted later tasks. The coordinator inspected their clean branches and resumed implementation directly. Agent paths and transition history are in [the tracker](swarm-tasks.json). Two cross-reviews at a69946a and two at 2859128 informed fixes. See [review and full G00 plus A01–A14 table](review.md).

| Scope | Commits or evidence | Result |
|---|---|---|
| Research | 7385c89, [opportunities](../research/opportunities.json) | Six primary and four reserve investigations. No G00 pass. |
| Platform and packaging | a4a20f4, 9a9a5e0, 8518576, 2859128 | Strict catalog, lock reconciliation, reviewed opportunity and offline BuildKit adapter. Fixture tests only. |
| Security and QA | 0757ced, d60391f, 192b6ed, 0f1074e, ce13dc0 | Offline preflight, negative cases, Terraform workspace example and SSH probe. The Coder agent probe uses fixtures in the test suite. |
| Upstream collection | a69946a, [measurements](baseline), [inventory](inventory.html) | Six anonymous platform pulls, Syft native, CycloneDX and SPDX, Grype and Trivy. All 36 report hashes checked locally. Only historical evidence. |
| Workflows | f7e572c, a69946a, [schedule](runbooks/maintenance.md) | Validate and Maintenance are active on main. Trusted candidate, signing, promotion and evidence publication workflows remain unimplemented. |
| Transport | 8bfb848, 7482bd7, 2859128 | Local copy of upstream Coder bytes and fixture rejection, interruption, retry and rollback. Readback client tested with mocks only. |

## Verification at ce13dc0

In a clean Git archive, `uv sync --locked --offline --no-python-downloads` and `make lint test validate discover plan report` exited 0. Pytest reported **114 passed, 75 subtests passed**. Ruff, actionlint and offline zizmor auditor reported no findings. Gitleaks found no leaks in the initial history scan. All four local maintenance paths reported `no-targets`. Preflight using the historical baseline directory and a missing authenticated decision exited 1 with every gate blocked. No application smoke or E2E test is counted in these totals.

Local Docker reports Linux arm64, version 20.10.11. Scans used Linux amd64 OCI blobs without executing upstream code. The proposed Coder test requires native amd64, an isolated disposable control plane and verified candidate transport. No buildctl, Coder CLI or kind was detected. The local ignored .private directory holds about 28 GiB including OCI layouts, scanner databases, private reports and verification scratch data. The six original sets are under .private/raw/FAMILY. Preserve them privately. The additional December 19 measurements are in .private/dec19. No raw report belongs in public Git.

## Governance review, December 21 UTC

[Decision 003](adr/003-release-governance.md) selects Apache-2.0 for original code pending rights-holder approval and records the independent engineering challenge, repository settings and order of control activation. The security worker resumed after a quota interruption. All six families remain blocked. No human approval or license grant was issued.

The [read-only diagnostic](adr/003-release-governance.md#read-only-diagnostic) ran against 5c05d40 at 04:16 UTC on December 21. It exited 1 as expected. The public destination, unchanged head and read-only token defaults were observed. Main protection, required branch controls, a second writer and a release environment were absent. The protected configuration is covered by fixtures only.

The [Coder notice investigation](research/coder-rights.md#file-evidence-recovered-on-2026-12-21-utc) matched twelve package copyright records and nine Go archive hashes. Pebble source correspondence remains unresolved. No rights were granted or inferred.

## External decisions and recovery

* The maintainer and an independent licensing reviewer need to review the exact inputs, notices and source delivery in [the Coder assessment](research/coder-rights.md). Apache-2.0 covers original project code only. Supply evidence of an unmet workspace need or a significant improvement over accessible equivalents. Reassess each family independently.
* A repository administrator needs to provision protected review of main, require Verify code and catalog, designate an independent reviewer and review the protected release environment and signer identity. The coordinator did not change these settings. The release workflow and adapters still need implementation and negative tests before publication.
* For Xinference, authorize an isolated disposable account lifecycle and review credential handling before implementing the authenticated test. Never use GitHub or release credentials. After review, run `gh workflow run service-smoke.yml --ref main -f family=xinference` and verify launch, list, embeddings, unload and cleanup.
* GPU and validated crypto tracks stay disabled pending the resources, rights and review listed in [the acceptance table](review.md).

## Resume by evidence

1. Inspect `git status -sb`, `git worktree list`, `python3 tools/swarm_ledger.py status` and the confirmed remote before dispatch. Existing integrated worker branches are retained. GitHub Actions owns the configured schedules.
2. Requeue blocked tasks through the tracker only after recording a changed condition. Recheck origin, current branch policy and remote run conclusions before delivery. Do not represent an empty catalog as build coverage.
3. Resolve package and fixture rights, verified competitor gap and isolated runtime eligibility per [family findings](review.md). Repeat [scan collection](research.md) in a fresh directory with fresh feeds. Use signed or reviewed immutable source mapping. Coder remains first. No reviewed opportunity digest exists. Do not add a buildable catalog entry before qualification.
4. Finish isolated candidate transport, native application tests and production scanner adapters, CI tooling, trusted evidence, signing, publication and withdrawal. Register only reviewed adapters. Execute remote checks and verify public evidence before any stable alias. The [security policy](security/policy.md) and V4 acceptance criteria remain mandatory.
