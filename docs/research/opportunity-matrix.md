# CPU opportunity matrix

December 16, 2026 UTC. All ten decisions remain blocked. [Exact source recipes and candidate references](../../research/opportunities.json) accompany the [activity, license, issue and advisory sample](../../research/upstream.json). The six initial candidates are in investigation order. Cost and impact ranks remain unknown until matched tests measure operating burden and useful improvement.

Searches covered project names and service roles across [Chainguard](https://images.chainguard.dev/directory), [DHI](https://hub.docker.com/hardened-images/catalog/), [Iron Bank](https://repo1.dso.mil/dsop) and [Hummingbird](https://hummingbird-project.io/). U means coverage or equivalence unresolved, including search misses. Entries identify leads only. Never infer public access, absence, CVE count, exact versions, supported architectures or parity from search results.

| Target | Source observation and question for testing | Chainguard | DHI | Iron Bank | Hummingbird |
|---|---|---|---|---|---|
| Coder minimal | Ubuntu recipe sets UID 1000, Bash, UTF-8 and passwordless sudo. Can we remove privilege escalation without breaking agent bootstrap and persistent home? | [code-server](https://images.chainguard.dev/directory/image/code-server/specifications) differs | U | [control plane](https://coder.com/docs/install/server/rpm) differs | U |
| llama.cpp CPU server | Already has a narrow server target. Compare offline GGUF loading and provenance to AWS before considering duplication. | U | U | [specialized service](https://repo1.dso.mil/dsop/frontiertechnology/ai-sidekick/llm-server) | U |
| Infinity v3 CPU | Debian slim HTTP entrypoint. Verify offline reranking support alongside existing embedding checks. | U | U | U | U |
| Docling Serve CPU | Containerfile uses UID 1001. Can conversion work without network, arbitrary URLs or mutable model downloads? | U | U | U | U |
| Speaches CPU | Already runs as ubuntu. Measure dependency closure and transcription parity with local data. | U | U | U | U |
| Xinference CPU | Miniconda and web build. Validate a fixed engine with network and dynamic installs disabled. | U | U | U | U |
| Ollama reserve | Ubuntu image. Distinct model-management requirement unproven. | [trial](https://images.chainguard.dev/directory/image/ollama/specifications) | [catalog](https://hub.docker.com/hardened-images/catalog/dhi/ollama) | U | U |
| LiteLLM reserve | Proxy uses 65532:65532. Resolve licensing scope and determine a distinct proxy need first. | [catalog](https://images.chainguard.dev/directory/image/litellm/overview) | [guide](https://hub.docker.com/hardened-images/catalog/dhi/litellm/guides) | U | U |
| Text Embeddings Inference reserve | Separate HTTP and gRPC targets. Verify required backend and access gap. | U | U | [Parabol](https://repo1.dso.mil/dsop/parabol/text-embeddings-inference) | U |
| vLLM reserve | Includes a non-root server target. No specific unmet variant established. | [catalog](https://images.chainguard.dev/directory/image/vllm-openai/overview) | [guide](https://hub.docker.com/hardened-images/catalog/dhi/vllm-openai/guides) | [project](https://repo1.dso.mil/dsop/opensource/aiml/vllm/vllm) | U |

[Docker's Community guide](https://docs.docker.com/dhi/get-started/) calls for Docker account login. A trial invitation or source listing does not establish redistribution rights. Competitor prices, terms, current package inventories, architecture-specific CVE reporting, actual functional results and update cadence require per-SKU verification. No commercial images were copied. Defer standalone [CUDA](https://hub.docker.com/hardened-images/catalog/dhi/nvidia-cuda/guides) and [SGLang](https://images.chainguard.dev/directory/image/sglang/overview) under the same distinct-gap rule.

## Decision evidence

- [Coder workspace guidance](https://coder.com/docs/templates/managing-templates/image-management/) explicitly recommends custom images. This supports a documented use case (need 2), without establishing demand for this specific profile. [Agent bootstrap](https://github.com/coder/envbuilder/blob/main/docs/usage-with-coder.md) needs a downloader and template-provided initialization. Preserve CA trust, curl, Git, shell, locale and user home. Test template SSH via the real agent and restart persistence. The separate [universal image issue](https://github.com/coder/images/issues/335) concerns a different base. [Recipe license](https://github.com/coder/images/blob/c7cd0c472cdb9cee13d1c812f0e0ca2bd0015fbe/LICENSE.md) is MIT. Package source obligations remain open.
- [AWS](https://github.com/aws/deep-learning-containers/blob/main/docs/llama-cpp/index.md) documents public ECR x86 and Graviton ARM64 CPU variants for EC2 and SageMaker. Compare exact [upstream](https://github.com/ggml-org/llama.cpp/blob/master/docs/docker.md) revisions. All ten sampled llama.cpp releases were marked prerelease. A moving server tag alone cannot establish supported stable status.
- [Infinity v3.0.0](https://github.com/michaelfeil/infinity/releases/tag/v3.0.0) documents amd64 CPU Candle and NVIDIA LibTorch builds with readiness and MiniLM tests. Recheck v3.0.1 for model compatibility before selecting fixtures.
- [Docling](https://github.com/docling-project/docling-serve/tree/v1.43.0) documents CPU images for amd64 and arm64. [Speaches](https://github.com/speaches-ai/speaches/releases) has v0.9.0 release candidates. Confirm support for 0.8.3 before comparing its CPU tag.
- [Xinference advisory GHSA-x2rj-828p-hx9m](https://github.com/advisories/GHSA-x2rj-828p-hx9m) lists affected versions through 2.5.0 and patch 2.7.0. Do not attach that historical finding to v5.0.0 without evidence. Assess the exact installed packages and all current advisories separately.

## Scoring and refresh

For each dimension use null for unknown, 0 for proven disqualification, 1 for an indirect signal, 2 for documented relevance, 3 for direct primary evidence, 4 for reproduced evidence and 5 for independent confirmation. Record sources with each assessment. A score cannot substitute for the six mandatory determinations. Keep reserves deferred until a specific version, access or functionality gap is demonstrated. Refresh on release, upstream change or stale survey before selection. See the [baseline runbook](../research.md) for collection. No package counts, mitigation claims, endorsements or legal conclusions follow from this matrix.

## Runtime observations

December 19–20, 2026 UTC. The [hosted results](../STATUS.md) concern the original upstream manifests only. The improvement score of 4 records a reproduced opportunity, without claiming a downstream fix. No score overrides a blocking requirement.

* Coder's upstream layer contains passwordless sudo configuration. The restricted workspace test still passed basic Git and shell tasks with privileges dropped. Verify the complete agent lifecycle and package rights before selecting a replacement.
* The llama.cpp and Infinity image configs specify no user. Their actual CPU operations passed under explicit non-root IDs with capabilities dropped. This supports investigating non-root defaults. An orchestrator can already apply these settings, so demand for separate distribution remains unproven.
* Docling converted the synthetic fixtures offline with a restricted filesystem. Preserve this behavior. A distinct improvement requires additional evidence.
* Speaches returned a valid transcription but initially failed bounded shutdown. Compare configured and default idle behavior. A configuration or upstream change may be sufficient.
* Verify the Xinference binary identity before assuming the release tag identifies a stable package. The observed Python package metadata includes a development suffix. Prioritize a reproducible fixed engine.

[The original six manifests were rescanned together](../rescans/2026-12-19/README.md). A change in advisory counts is not a security improvement. The Coder package review is [recorded separately](coder-rights.md). No alternative received a positive qualification decision.
