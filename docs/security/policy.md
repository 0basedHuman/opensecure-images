# Policy v1 and trust boundaries

This is a local secondary check. No online signing or release authority exists in this module. A successful fixture can be manufactured by anyone. A protected verifier must independently validate the exact workflow identity, OIDC issuer, commit, lock hash, target platform, evidence hashes and fresh signed decision before supplying inputs. Never derive the trusted hash from an untrusted download. Keep raw reports private, including normalized package paths and advisory data. Use isolated, size-limited, read-only evidence directories.

```sh
python3 -m policies.normalize "$PRIVATE_DIR" > "$PRIVATE_DIR/inventory.json"
python3 -m policies.release "$PRIVATE_DIR" --digest "$PLATFORM_DIGEST" --arch "$ARCH" --manifest-sha256 "$VERIFIED_HEX"
```

The second command emits JSON to stdout and a summary to stderr. Exit 0 means the required evidence passed offline evaluation. Exit 1 blocks. Any other exit or missing output blocks. Run again with a freshly authenticated manifest and `--post-copy` to require A11 before moving aliases. A protected publisher must compare pre-copy and post-copy subjects, gate hashes and immutable inputs, and serialize alias updates. Neither command grants publication permission.

## Evidence contract

The fixture generator in `tests/test_security.py` illustrates the contract. Only isolated trusted verifiers may issue the following inputs. All file hashes use lowercase SHA-256 hex. Times use ISO 8601 with timezone. Supply one directory per platform digest.

* `preflight.json` schema 1 contains repository, family, variant, lock_sha256, digest, arch, created, empty exceptions array, checks and scans. Checks map gate ID to hash of `<gate>.json`. Include G00 and A01 through A14, omitting A11 before copy only.
* Each decision includes gate, family, variant, lock_sha256, digest, arch and checks. Require every exact key defined in `policies/release.py` with boolean true. A08 adds real_model for CPU services or agent_connected, ssh, terminal, persistence and shell for Coder. Archive the underlying logs and signed evidence separately. The evaluator trusts these upstream decisions and cannot validate an actual model run, signature, competitor survey or license grant by itself.
* Scans map sbom.syft.json, trivy.json, grype.json and kev.json to sha256, version, exit, completed and database (except Syft). Record feed snapshot times from verified metadata. For KEV use the last successful authoritative refresh, even on unchanged content. Require success, a fresh decision, fresh scans and fresh feeds within 24 hours. Record EPSS snapshot and vendor review under A05. Enable Trivy package listing. The Syft manifest digest, native Linux architecture, scanner versions and config IDs across all three reports must match. Preserve originals. Reject filtered scans and missing ecosystem coverage in the upstream verifier.
* Normalization groups package URLs (excluding the optional Debian upstream qualifier while preserving the original URLs), name, version and one unambiguous CVE. Without a package URL keep scanner observations separate. Review unresolved aliases, backports, static binaries, vendored libraries and wheel contents manually. Never sum independent scanner totals. A fix requires vendor evidence, installed package or patch proof, regression evidence where safe and a matched rescan.
* Known exploited vulnerabilities, High, Critical, unknown severity and unmapped advisories block. Any detected secret or ignored Grype match blocks. No exceptions or VEX suppression are enabled. A future exception requires separate policy review, exact family, variant, digest, package, version, CVE, scope, justification, advisory, issue, evidence, controls, owner, independent approver, creation, expiry and recheck condition. Preserve digest-bound VEX rationale separately for affected, fixed, not affected and under investigation.

## Runtime and scanner evidence

A08.json must include the positive decimal strings `run_id` and `run_attempt` of the trusted runtime job's GitHub Actions run and `runtime_sha256` of the exact bytes of runtime-report.json. That report must repeat the run ID and attempt and the authenticated digest, arch, lock_sha256, family and variant. Record a fresh ISO 8601 `completed` timestamp, boolean `passed` and `cleanup` after verified teardown and `junit_sha256` of junit.xml. A failed teardown blocks the candidate.

Use one UTF-8 testsuite up to 1 MiB with no declarations or DTD. Suite attributes include run_id, run_attempt, digest, arch, tests and failures. The test count must equal the positive number of distinct named testcase children. Require zero failures, errors, disabled or skipped tests. Include `agent-restart` for Coder or `real-model` for inference. Only optional system-out children are accepted. Keep raw logs private. The standalone probe output alone is insufficient. An isolated verifier must confirm the authenticated run, identity, measured results and cleanup before issuing A08.

Grype must report boolean true in descriptor.db.status.valid. Copy descriptor.db.status.built verbatim into the manifest database field. Missing, mismatched, future or stale timestamps block preflight, even if the last download was recent.

## Threat model

Required operating controls below remain unverified until exercised and reviewed.

| Boundary and threat | Required control and detection | Residual risk | Owner |
|---|---|---|---|
| Upstream to lock, compromised packages and dependency confusion | Allowlist sources, check signatures, pin hashes and inspect diffs | Compromised trusted maintainer | Packaging |
| Contributor to runner, shell injection and credential theft | Unprivileged ephemeral PR runner, read-only token, no secrets, structured arguments, workflow lint | Runner isolation defects | CI |
| Actions and caches to builder, poisoned binaries | Review full commit pins and checksums, separate caches by trust, rebuild cleanly and compare | Compromised action origin | Platform |
| Model or document to runtime, remote execution or exhaustion | Offline pinned fixtures, restricted non-root runtime, bounded CPU, memory and deadlines, denied-write tests | Parser and kernel defects | QA |
| Source and image layers to reports, secret exposure | Inspect history and every layer, restrict raw access, review redactions | Scanner blind spots | Security |
| Scanner feeds to decision, stale data and stripped metadata | Enforce freshness, compare builder inventory, fail on errors or lost coverage | Disclosure lag | Security |
| Candidate to signer, tampering or replay | Bind exact digest, lock, workflow and run, restrict OIDC, verify provenance independently | Signer compromise | Release |
| Registry to consumer, substitution and partial publication | Serialize promotion, reject stale revisions, verify anonymous readback and journal aliases | Registry outage | Release |
| Reports to catalog, injected markup or misleading claims | Schema validate, escape output, reject stale evidence and unsupported claims | Misclassified input | Docs |

Reference formats and controls consulted December 16 UTC, 2026 include [Grype JSON](https://oss.anchore.com/docs/guides/vulnerability/json/), [Trivy image options](https://trivy.dev/docs/latest/references/configuration/cli/trivy_image/) and [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use).

## Consumer readback

The proposed identity is the designated repository's promote.yml at refs/heads/main with GitHub Actions OIDC. No signer or release workflow is active. The [Sigstore verification guide](https://docs.sigstore.dev/cosign/verifying/verify/) describes the exact identity and issuer checks. With a reviewed platform digest, pinned Cosign and Crane binaries, a clean ephemeral home, no ambient credentials and a bounded disk quota, run `python3 -m tools.consumer FAMILY DIGEST ARCH`. This checks the signature then downloads and hashes the complete platform layout. An index requires separate verification. The tool never publishes or modifies aliases. Successful output is insufficient for A11 without independent public evidence retrieval and attestation verification.
