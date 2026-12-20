# Interim release review

**PARTIAL / BLOCKED** as of 2026-12-20 UTC. Publication is unsafe. All measurements describe upstream inputs. See [hosted validation and upstream runs](STATUS.md). No project candidate digest, signed release review or formal audit exists. No maintainer exception or permission to make a compliance claim is inferred.

## Per-family acceptance

B means blocked, including every unrun gate. The linked JSON identifies the exact upstream input and scanner outputs. A01 through A14 all require a qualified project candidate. See [gate definitions](../OpenSecure-Images-Codex-Master-Prompt-v4.md#12-acceptance-matrix-and-release-state-machine).

| Profile and baseline | G00 | A01 | A02 | A03 | A04 | A05 | A06 | A07 | A08 | A09 | A10 | A11 | A12 | A13 | A14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [coder minimal](baseline/coder.json) | B | B | B | B | B | B | B | B | B | B | B | B | B | B | B |
| [llama-cpp CPU](baseline/llama-cpp.json) | B | B | B | B | B | B | B | B | B | B | B | B | B | B | B |
| [docling-serve CPU](baseline/docling-serve.json) | B | B | B | B | B | B | B | B | B | B | B | B | B | B | B |
| [infinity CPU](baseline/infinity.json) | B | B | B | B | B | B | B | B | B | B | B | B | B | B | B |
| [speaches CPU](baseline/speaches.json) | B | B | B | B | B | B | B | B | B | B | B | B | B | B | B |
| [xinference CPU](baseline/xinference.json) | B | B | B | B | B | B | B | B | B | B | B | B | B | B | B |

All six require signed source correspondence or compensating controls, package and source obligations review, a verified gap against comparable alternatives, fresh matched scans, functional baselines on isolated hardware and quantified maintenance cost. [Survey evidence](research/opportunity-matrix.md) records unresolved competitors and four unqualified reserves. No default user in the OCI config establishes only an unset user, without proving effective service privileges.

| Family | Measured evidence and next qualification action |
|---|---|
| Coder | In the last layer ending 4a252, static inspection found NOPASSWD in etc/sudoers.d/nopasswd. Syft lists sudo 1.9.17p2-1ubuntu3.2. Establish rights and parity for a profile without sudo, including the real agent, terminal, CA and persistent home. |
| llama.cpp | Unset image user. Resolve a supported server revision, compare to AWS and review GGUF redistribution and document CPU requirements beyond the hosted test. |
| Infinity | Unset image user. Tie the CPU build to the peeled 3.0.1 tag and preserve the observed embedding and rerank results in a candidate comparison. |
| Docling Serve | Config user 1001. Assess the scanner discrepancy including Java, RPM and wheel coverage. Extend the passing PDF and Markdown probes to tables and OCR. |
| Speaches | Config user ubuntu. Confirm ongoing support for 0.8.3, triage KEV matches and establish audio and model licensing for offline ASR. |
| Xinference | Unset image user. Resolve first-run authentication and review KEV and dependency coverage, then demonstrate fixed-engine launch, request and unload without network installation. |

## Evidence reliability

The initial six scans used one Trivy DB and one Grype DB. The Grype build timestamp was 2026-12-15 06:25:18 UTC. The 24-hour limit expired on December 16 at 06:25:18 UTC. The [provider feed](https://grype.anchore.io/databases/v6/latest.json) still listed this build at the recheck. Use a new feed for decisions. Trivy's Java database was added after Docling's first scan failed. Xinference initially hit Trivy cache contention. Early Grype attempts failed during feed initialization. Successful retries are recorded with prior failed status entries. A [new scan on December 19](rescans/2026-12-19/README.md) used updated feeds. Both sets are upstream measurements. The first six historical summaries predate the new no-reuse checks. Their report hashes were checked against local files. A Coder collector replay with tool and feed hashes reproduced 150 Syft records and 175 advisory/package groups using the expired feed for testing only.

[Initial KEV triage](research/kev-triage.md) identified six package and advisory pairs across nine groups, including four groups on Speaches and five on Xinference. Multiple groups can cover one advisory. Static analysis cannot establish exploitability. No remediation or zero-finding claim is supported. Coder's additional Trivy secret and license run reported no secret entries and 1,165 license entries. Deleted layers, private keys and actual redistribution need separate review. The raw report stays private.

## Findings and retests

Native workers reviewed other authors' scopes at a69946a by reading Git objects. Root reviewed the changes and reran integrated tests. No review here replaces protected human approval.

| Severity and owner | Observation | Corrective evidence and residual risk |
|---|---|---|
| High, Platform | A release candidate could carry a stable upstream flag. Lock hashes differed by serialization. | 8518576 and 2859128 validate stable tags at resolution and lock use and compare canonical hashes. Non-semver selection requires a separately reviewed snapshot. |
| High, Packaging | G00 could be implied by a manifest flag. | 2859128 requires a separately reviewed decision hash, exact upstream platform and lock, all evidence keys and a current survey. Evidence authenticity and equivalence still require independent review. No live buildctl execution. |
| High, Security | Scanner statuses could survive changed inputs. Fresh manifest dates could conceal stale Grype metadata. | 7482bd7 rejects prior reports and fingerprints feeds and tools. 192b6ed verifies embedded Grype dates and validity. No fresh release scan exists. |
| High, QA | A08 trusted booleans. Effective privileges and workspace identity could drift. | 192b6ed and 0f1074e verify runtime and JUnit hashes, run identity, readiness, dropped capabilities and persistent mount identity in fixtures. Real provisioning, custom CA, staging import, kind, teardown and protected evidence production remain open. |
| High, Release | Index platform conflict and interrupted copies. | 7482bd7 and tests/test_transport.py reject substitution and exercise partial readback, replay and rollback. Only a local rehearsal. Registry copy, evidence upload, revocation and reconciliation remain untested. |
| Blocking, SRE | The public remote is verified. Main is unprotected and lacks required checks, a protected signer and consumer pull evidence. | Workflows have read-only permissions. The anonymous client in tools/consumer.py uses a proposed workflow identity. Verify OIDC, independent build provenance, attestations, public artifacts and schedule history before advertising anything. |
| Blocking, AI and GPU | Selected CPU fixtures are pinned. No approved accelerator runner exists. | Require licensed pinned fixtures and native CPU inference. For GPU require an approved ephemeral runner, redistribution review, driver and ABI evidence, numerical computation and real model outputs. No GPU dispatch enabled. |
| Blocking, Compliance | No approved license for project distribution, no complete package review or validated crypto boundary. | Keep GPU and FIPS variants disabled. Resolve source obligations and review exact module, certificate, operating environment and application crypto paths with an expert before claims. |

## Preliminary package and crypto inventory

The local Syft license arrays were empty for 10 Coder, 10 llama.cpp, 0 Infinity, 36 Docling, 47 Speaches and 1,100 Xinference package records. Even a populated field requires manual license and redistribution review. The results are a partial inventory of names, without proof of dynamic linkage, providers or approved operation.

| Profile | Observed package leads |
|---|---|
| Coder | OpenSSL, libssl3t64, libcurl4t64, GnuTLS and a Go standard library in /usr/bin/pebble. The externally bootstrapped Coder agent needs separate review. |
| llama.cpp | OpenSSL, libssl3t64, libcurl4t64, GnuTLS, Go standard library and Python |
| Infinity | OpenSSL, libssl3 and libcurl4. Inspect embedded Rust libraries separately. |
| Docling | cryptography and certifi. Inspect native extensions and RPM linkage. |
| Speaches | OpenSSL, libssl3t64, GnuTLS, libcurl4t64, cryptography and certifi |
| Xinference | OpenSSL, libssl3, libcurl4, openssh-client, rustls, cryptography and certifi |

No process-level, GPU, FIPS, NIST, CIS, Iron Bank or SLSA conformance is asserted. [Runtime contract](../examples/coder/README.md), [threat model](security/policy.md) and [maintenance limits](runbooks/maintenance.md) describe the remaining boundaries.

## Follow-up at 2859128

Two read-only worker reviews flagged incomplete scanner isolation, unchecked G00 supporting objects, rerun ambiguity, inconsistent JUnit names, missing runner tooling and incomplete public evidence verification. The coordinator added pre/post OCI blob checks, a reduced scanner environment, supporting file hashes, matching run attempts and a shared junit.xml name. A separate clean runner with reviewed scanner configuration remains necessary. The release workflow, protected signer, public evidence checks, registered image operations and runner tooling are still absent. No author or worker supplied formal approval.
