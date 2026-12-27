# Historical upstream SBOMs

These six [CycloneDX 1.6](https://cyclonedx.org/docs/1.6/json/) inventories describe upstream Linux amd64 containers scanned on December 19, 2026 UTC. They are unsigned historical observations. No OpenSecure image has been released. Use the platform digest in each document to identify the measured input. Tags may have moved.

| Package SBOM | Records | Source and findings | SBOM SHA-256 |
|---|---:|---|---|
| [coder](2026-12-19/coder.cdx.json) | 150 | [Scan](../rescans/2026-12-19/coder.json) | `14952558af69201b88eb9522662ac4ad2cf33484ad1dbbb99d4c9f30e5bdb18c` |
| [llama-cpp](2026-12-19/llama-cpp.cdx.json) | 388 | [Scan](../rescans/2026-12-19/llama-cpp.json) | `39b615a96d4eccedb8617e724a6552635473157a7c55ccd8fd91404d6ea7ecd4` |
| [docling-serve](2026-12-19/docling-serve.cdx.json) | 463 | [Scan](../rescans/2026-12-19/docling-serve.json) | `9bb765cec770fe036aae41daa7dc4f2576b56acfbc0e3360fd35d882de26eaab` |
| [infinity](2026-12-19/infinity.cdx.json) | 117 | [Scan](../rescans/2026-12-19/infinity.json) | `68a239fb0300505a463ecc59e06d5e8500c97e6af9ac69f8cc296da1bf2af100` |
| [speaches](2026-12-19/speaches.cdx.json) | 778 | [Scan](../rescans/2026-12-19/speaches.json) | `349a1a147baba5bbfc74f9f8b6a2dad8eeeeee32c0046c65584499388c3b08ad` |
| [xinference](2026-12-19/xinference.cdx.json) | 1776 | [Scan](../rescans/2026-12-19/xinference.json) | `2ac134813a730de047991230e2ad49dffde2c9826213dee01c4bbd3c1f07df62` |

The [exporter](../../tools/public_sbom.py) verifies each private Syft report against the published scan hash. It preserves every package occurrence, including duplicates, with name, version and Syft type. The broad CycloneDX categories use application for binary records, machine-learning-model for model records and library for other packages. They do not describe actual linkage. Local paths, raw logs, file inventories, dependency edges, package URLs and unreviewed license assertions are omitted. These projections cannot establish full coverage, redistribution rights or vulnerability applicability.

Verify the downloaded file with `sha256sum FILE` and compare the result to this table. The hashes help detect changes but do not establish publisher identity. See the [matched scan comparison](../rescans/2026-12-19/README.md) and [open findings](../research/kev-triage.md). Future project releases require independent signed evidence for each digest.
