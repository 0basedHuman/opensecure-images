# Upstream KEV triage, 2026-12-20 UTC

This is a manual comparison of the December 19 scanner outputs against the recorded CISA snapshot. All rows remain open. The versions in the last column are scanner observations at collection time. Verify vendor advisories and package availability against the selected build inputs before using any version. No exploitability decision, exception or fix has been issued.

| Upstream evidence | Alias | Package and installed version | Scanner-reported fix |
|---|---|---|---|
| [Speaches](../rescans/2026-12-19/speaches.json) | CVE-2026-111497 | Ubuntu libbrotli1 1.1.0-2build2 | 1.1.0-2ubuntu0.1 |
| Speaches | CVE-2026-111497 | PyPI Brotli 1.1.0 | 1.2.1 |
| Speaches | CVE-2026-48710 | PyPI starlette 0.41.3 | 1.0.1 |
| [Xinference](../rescans/2026-12-19/xinference.json) | CVE-2026-111497 | Debian libbrotli1 1.0.9-2+b6 | 1.0.9-2+deb12u1 |
| Xinference | CVE-2026-111497 | PyPI Brotli 1.0.9 | 1.2.1 |
| Xinference | CVE-2026-123158 | Debian openssh-client 1:9.2p1-2+deb12u3 | Neither scanner supplied a fix |

The [original counts](../rescans/2026-12-19/README.md) remain four and five groups. To reproduce the comparison, intersect each normalized finding's observation aliases with the snapshot's cveID values. Review the original package URLs, ecosystem, versions and source locations together. Both services had separate Brotli and brotli groups with identical Python package URLs. The Debian SSH client epoch appeared in a qualifier in Trivy and in the version in Grype. The six rows combine these representations for review only. The OS and Python libraries remain separate.

For qualified inputs, Packaging should resolve both Brotli dependencies independently, inspect bundled copies and test the loaded libraries. Test the full web framework dependency set for Starlette compatibility before changing the lock. Check whether the SSH client can be omitted from the fixed offline runtime without losing required functionality. Security must confirm vendor status, verify matching package identities, rescan each rebuilt digest, check for lost coverage and repeat the service tests. A blocked or missing test keeps the release blocked.
