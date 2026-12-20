# Upstream CPU fixture contract

The [manual workflow](../../.github/workflows/service-smoke.yml) exercises recorded upstream manifests only. The runner downloads individual files from immutable model commits into a temporary directory and checks the sizes and SHA-256 digests in [models.json](../../tests/fixtures/models.json). LFS digests came from the publisher's model API. For smaller Git objects the coordinator verified blob IDs before computing SHA-256. These pins establish content identity. They do not prove independent provenance or settle redistribution rights.

The models stay off Git and out of project images. The service gets a single read-only fixture mount, no network except loopback, a non-root UID, a read-only filesystem, dropped capabilities, no new privileges, a scratch tmpfs, two CPUs, 5 GiB of memory and a process limit. The probe uses the bundled curl client. Raw model responses, container logs and model files are excluded from public artifacts.

| Service | Fixture and source terms reported by the model repository | Required behavior |
|---|---|---|
| Infinity v3 | [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) and [MS MARCO cross encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a), Apache-2.0 metadata | Two distinct finite 384-dimensional vectors, relevant document first, invalid input rejected |
| Speaches | [Systran Tiny English](https://huggingface.co/Systran/faster-whisper-tiny.en/tree/0d3d19a32d3338f10357c0889762bd8d64bbdeba), MIT metadata. The model.bin file uses the CTranslate2 runtime format. | Real transcription, at least three of five target words, malformed input rejected |
| Xinference | [BGE small English](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a), MIT metadata | Launch a local embedding model, list, serve two inputs, unload, confirm it disappeared |

Speech input is synthetic, generated with eSpeak NG 1.52.0. The probe verifies the file against its pinned hash. Generation command follows.

```sh
espeak-ng -v en-us -s 135 -w tests/fixtures/speech.wav 'The quick brown fox jumps over the lazy dog. The quick brown fox jumps over the lazy dog.'
```

No broad claims about arbitrary checkpoints, authentication, GPU, TTS or dynamic environments follow from the tests. See [execution status](../STATUS.md) for actual outcomes.

The [initial ASR run](https://github.com/0basedHuman/opensecure-images/actions/runs/50560804698) transcribed successfully and rejected invalid input with 415, then failed the shutdown check at the 20-second limit. The [upstream model manager](https://github.com/speaches-ai/speaches/blob/c78b77d5ce56f8c1042f6bc11209697cca2b2445/src/speaches/model_manager.py) starts an idle timer for a positive TTL. The single-request profile sets WHISPER__TTL=0 for immediate model unload while preserving the shutdown deadline. This does not test persistent model reuse.

The [Xinference retry](https://github.com/0basedHuman/opensecure-images/actions/runs/50560887975) reached the API and received HTTP 401. The [pinned authentication guide](https://github.com/xorbitsai/inference/blob/a48bd176469e9fa945629309a1a813064a21ebb3/doc/source/user_guide/auth_system.rst) describes a required first-run administrator setup. The probe can query setup status without credentials. It cannot create accounts, read bootstrap credentials, disable authentication or count a denied request as model readiness. Resume with a reviewed disposable identity provisioner and least-privilege test client isolated from build and release credentials.
