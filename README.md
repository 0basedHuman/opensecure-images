# OpenSecure Images

Free, community-maintained research and verification tooling for developer workspaces and CPU inference containers. **No images are released.** The [inventory](docs/inventory.html) covers six upstream Linux amd64 images. Its digests identify the inputs to an investigation. None are project builds or recommendations.

See the [December 19 rescan comparison](docs/rescans/2026-12-19/README.md) and [hosted upstream test results](docs/STATUS.md). The [opportunity matrix](docs/research/opportunity-matrix.md) and [review](docs/review.md) explain release blockers. Open the inventory locally or inspect the [JSON measurements](docs/baseline). There are no supported tags, signing identities or compatibility claims yet.

## Check the project locally

Use Python 3.10 or later, uv, actionlint and zizmor. With a reviewed checkout run

```sh
make bootstrap
make lint test validate
make discover plan report
```

The catalog stays empty until an upstream comparison, licensing review and opportunity decision support selection. Empty catalog results do not exercise any project image operation. The [upstream Coder smoke run](https://github.com/0basedHuman/opensecure-images/actions/runs/50471656524) exercised the original workspace under restricted Docker settings. It did not test the Coder agent or a downstream build. Read the [platform contract](docs/adr/001-platform.md) and [builder contract](docs/adr/002-build.md) before changing it. The [workspace example](examples/coder/README.md) requires a disposable external test environment.

## How evidence is handled

The [scan procedure](docs/research.md) resolves the platform manifest before inspection. Scan records include hashes of private reports, inventories, feed dates and failed attempts. They expire for release decisions. Separate [preflight checks](docs/security/policy.md) require digest-bound evidence. Critical, High, unknown severity and known exploited matches block without an override path. [Maintenance](docs/runbooks/maintenance.md) and validation have read-only workflows. Signing and publishing are disabled.

See [security reporting](SECURITY.md) and [contribution guidance](CONTRIBUTING.md). This working name implies no vendor endorsement.
## License and community support

Original OpenSecure Images project code is free and open source under the [Apache License, Version 2.0](LICENSE). SPDX identifier `Apache-2.0`. Third-party code, upstream images, packages, models, fixtures and external data retain their respective terms. This license grants no additional rights to those materials.

Maintenance and vulnerability response are best effort. The project offers no contractual support, uptime commitment or guaranteed remediation deadline. Subject to applicable law and the license, the software is provided as is, without warranties. We make no guarantee that an image is suitable for production or free of vulnerabilities.

## Evaluate before deployment

Start with the [historical upstream SBOMs](docs/sboms/README.md) and [security reports](docs/rescans/2026-12-19/README.md). These are research inputs. For any future release, independently verify the exact platform digest, signature, provenance, SBOM, scan date, unresolved advisories and test coverage. Evaluate the image in an isolated environment against your own security and operational requirements before deploying it. Check for withdrawals and updates throughout use.
