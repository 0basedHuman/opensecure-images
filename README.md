# OpenSecure Images — bootstrap kit

This is the initial agent execution kit, not a working secure-image distribution. It contains the complete V4 implementation specification, root and worker contracts, an initial dependency graph, and a coordinator-only task ledger helper. No images or GitHub workflows are claimed operational.

Start a Codex session in this directory (or copy these files into the verified project checkout) and give it the instruction in `START-CODEX.md`. The user authorized creation of the new public repository `0basedHuman/opensecure-images` and ordinary in-scope implementation/CI/release actions. Authenticate through your normal approved mechanism; never put tokens in this repository. The coding environment must actually support GitHub writes and agent execution. If a required capability is absent, continue independent work and record the blocker.

Run `python -m unittest discover -s tests -v` to test the bootstrap ledger. `python tools/swarm_ledger.py ready` displays dispatchable tasks. The master agent, not workers, owns state writes. The helper is not an LLM runtime or a release policy engine. Completion evidence is checked for presence only; the master and independent QA must verify its truth and all release gates.
