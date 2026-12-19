# Docling upstream smoke test

This manual job tests the [v1.43.0 upstream CPU baseline](../baseline/docling-serve.json)
on an ephemeral Ubuntu amd64 runner. Launch it on reviewed main only.

```sh
gh workflow run docling-smoke.yml --repo 0basedHuman/opensecure-images --ref main
```

The [probe](../../tests/e2e/docling_smoke.py) checks the platform digest and
config ID against fixed pins before starting the default service. The runner
pulls the public image anonymously. The [upstream recipe](https://github.com/docling-project/docling-serve/blob/3f20a08e030e5ba8884988fcb5e0f6ff29f80818/Containerfile)
includes models in its build. No separate models are fetched. The service
receives no job environment, credentials, host volumes or published ports.
It runs as 1001:1001 with no external network, read-only root, dropped
capabilities, no new privileges and temporary scratch space. Limits are
2 CPUs, 5 GiB RAM, 256 processes and 512 MiB scratch.

## Synthetic inputs

The project generates all three inputs in memory. No external documents,
font files, links or personal data are used. These fixtures accompany the
probe under the same terms as the project code.

| Case | Bytes | SHA-256 |
|---|---:|---|
| Markdown text | 49 | `452382da7b39caa35fc9580545a70ad8aebef66508fa783b9866050235f42747` |
| Single-page PDF | 592 | `357eed45b2abf0dac71b529af6555258d5ed2b59456be4b57940f95038701bd0` |
| Invalid PDF | 17 | `35217a88798d9dfa15e6c69b3d3eb5db544484f14beaeec7592e398b8ef7785e` |

A Python client runs inside the service container using docker exec and
checks /health on loopback. It submits one file per synchronous
[conversion request](https://github.com/docling-project/docling-serve/blob/3f20a08e030e5ba8884988fcb5e0f6ff29f80818/docs/usage.md)
to /v1/convert/file. Markdown is the text input because the pinned API
lists md and omits txt. Each valid file must return success and its distinct
phrase in document.md_content. The malformed PDF must return HTTP 400,
415 or 422, or an explicit conversion failure in a 200 response.
A timeout, server error or missing conversion fails the job. OCR and
table extraction are disabled.

Only fixed status labels, pinned identifiers and fixture hashes reach
the workflow log. Inspect every check including cleanup. A failed or
unexecuted case gives no coverage. This smoke test does not measure OCR,
bare txt support, model provenance, shutdown behavior, resource peaks,
Kubernetes compatibility, candidate parity or release eligibility. Live
results require an actual run. Mocked HTTP checks only exercise the probe.
