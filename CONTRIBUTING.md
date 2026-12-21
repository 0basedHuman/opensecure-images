# Contributing

Start with a reproducible test, observed failure and exact platform. Include upstream links, digest and rights evidence for new inputs. Keep runtime and scanner logs private until reviewed for sensitive data. Never attach credentials, private models, Terraform state or unredacted scans. See [SECURITY.md](SECURITY.md) for vulnerability handling.

Run `make bootstrap lint test validate` from a clean checkout. Use a focused branch. Keep generated measurements separate from fixtures. Changes to builders, workflows, locks, licensing, evidence checks and exceptions need independent review. A protected human approval cannot be supplied by an agent. No project license grant or contribution agreement is presumed. Resolve terms before accepting external code.

Useful first contributions include a fixture for conflicting OCI descriptors, comparisons of official offline fixture licenses and a reproducible Coder custom CA test in a disposable environment. See [upstream leads](docs/upstream-contributions.md).

See the [release governance decision](docs/adr/003-release-governance.md) for the proposed license scope, required human approvals and protected release controls.
