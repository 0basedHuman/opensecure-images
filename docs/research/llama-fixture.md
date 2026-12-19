# Offline upstream llama.cpp smoke

The [Qwen GGUF repository](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) lists Apache-2.0. On December 19 UTC the [model metadata](https://huggingface.co/api/models/Qwen/Qwen2.5-0.5B-Instruct-GGUF?blobs=true) identified the Q4_K_M artifact as 491400032 bytes. The manual Linux amd64 probe pins the repository revision, exact file and LFS SHA-256. It downloads only the GGUF data into a temporary runner directory. No model, generated text, untrusted code or runtime logs are uploaded. The model is outside all project images.

The job exercises the December 16 upstream server manifest, even if a newer tag exists. The service has no external network and receives only a read-only model file. The probe checks readiness, bounded text generation, invalid JSON and shutdown. It does not assess answer quality or demonstrate downstream compatibility.
