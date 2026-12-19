# Upstream rescan for 2026-12-19 UTC

These results cover the original six Linux amd64 manifests. The table compares advisory and package groups with the December 16 baseline using the same scanner versions. No image was rebuilt. Changes can reflect feed revisions or normalization differences. Each group with a KEV alias needs separate applicability review. No fix or release is asserted.

| Upstream | Syft records | Groups | Change | KEV groups | Change |
|---|---:|---:|---:|---:|---:|
| [coder](coder.json) | 150 | 239 | +64 | 0 | +0 |
| [llama-cpp](llama-cpp.json) | 388 | 3356 | +528 | 0 | +0 |
| [docling-serve](docling-serve.json) | 463 | 805 | +15 | 0 | +0 |
| [infinity](infinity.json) | 117 | 606 | +2 | 0 | +0 |
| [speaches](speaches.json) | 778 | 5159 | +593 | 4 | +0 |
| [xinference](xinference.json) | 1776 | 5679 | +207 | 5 | +0 |

Scanner binaries, database bytes and the KEV snapshot matched across all six runs. Trivy vulnerability and Grype feed timestamps were within 24 hours at scan time. These are historical observations only. The Java feed has a separate update cadence. See [the review](../../review.md) for gaps.
