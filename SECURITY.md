# Security policy

No supported digest exists until the verified release catalog lists it. Report suspected issues privately through [GitHub's private reporting form](https://github.com/0basedHuman/opensecure-images/security/advisories/new) if enabled. GitHub reported it disabled on December 27, 2026 UTC. If unavailable, request a private channel from the maintainer without disclosing technical details. Never send credentials, customer data or unredacted scanner logs.

Include the affected digest, architecture, upstream version, detection time, redacted evidence, impact and a safe regression check. For a leaked credential, revoke it with its issuer immediately. Notify the affected upstream privately for coordinated disclosure.

Security triages Critical and known exploited issues within a target of 24 hours after detection. Where a fix exists, packaging targets a rebuild within 48 hours of fix availability for these findings and seven days for High. These are internal objectives for best-effort community maintenance. They create no contractual support obligation or guaranteed response time. Missed targets never relax publication criteria. Record disclosure, detection, fix availability, rebuild and verified publication independently. Investigate lower severities by exposure, vendor guidance and exploitation probability. Unknown exposure does not clear a finding.

On credible compromise, Release freezes promotion, isolates runners and preserves private evidence. Security identifies affected digests and publishes a coordinated withdrawal and advisory when safe. Revoke compromised access, distrust the affected signer and time window, then independently review inputs, rebuild cleanly and repeat all gates with reviewed identities. Never delete history or roll back to a digest with unresolved blockers. Document unresolved exposure and mitigation if no fix exists.

See [policy and threat model](docs/security/policy.md).
