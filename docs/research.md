# Opportunity evidence

Surveyed December 16, 2026 UTC. See the [gap matrix](research/opportunity-matrix.md), [candidate decisions and pinned recipe URLs](../research/opportunities.json) and [upstream API observations](../research/upstream.json). The public source snapshots describe inputs for review only. No image has qualified through this survey.

## Repeating discovery

In a fresh disposable directory run the following with the project path in REPO. Keep the previous snapshot for comparison.

```sh
cp "$REPO/research/survey.py" .
python3 survey.py
python3 -m json.tool upstream.json >/dev/null
diff -u "$REPO/research/upstream.json" upstream.json
```

For each repository this reads GitHub's public repository metadata plus the first ten releases, issues including pull requests (then excludes PRs) and published security advisories. It records push activity, license hints and release triples of tag, publication time and prerelease flag. An empty sample never establishes absence. Review errors, freshness, source license text and all relevant vendor advisories before relying on results. Git ls-remote resolves a sample non-preview tag or HEAD and peels annotated tags. This sample measures activity only. An image may come from another branch, a different subproject or a different commit. Reconcile OCI labels and verified provenance before using a release. For example Infinity's sampled 0.0.80 tag is unrelated to the selected native v3 line. The registry lists cpu-3.0.1 and refs/tags/v3.0.1 peels to d9073968443369d57cdb378db2e0ff957c5ec027. Confirm support and correspondence independently.

## Repeating baseline collection

Use a clean runner with pinned crane, Syft, Trivy and Grype. Allowlist the reference and check available disk before downloading. The example targets one platform. Compare with the coordinator's docs/baseline/<family>.json records (coder for coder-workspace). Any changed digest invalidates that comparison. Stop on command failure and quarantine partial outputs.

```sh
set -eu
umask 077
mkdir baseline && cd baseline
repo=index.docker.io/codercom/example-minimal
index=$(crane digest "$repo:ubuntu-resolute-20261214")
platform=$(crane digest --platform linux/amd64 "$repo@$index")
printf '%s\n' "$index" "$platform" > digests.txt
crane manifest "$repo@$platform" > manifest.json
crane config "$repo@$platform" > config.json
crane pull "$repo@$platform" layout --format=oci
syft oci-dir:layout -o syft-json=sbom.syft.json -o spdx-json=sbom.spdx.json -o cyclonedx-json=sbom.cdx.json
grype db update
trivy image --download-db-only
grype db status -o json >grype-db.json
trivy version --format json >trivy-db.json
GRYPE_DB_AUTO_UPDATE=false grype oci-dir:layout -o json >grype.json
trivy image --input layout --skip-db-update --scanners vuln --format json >trivy.json
```

Validate OCI content hashes, scanner versions, feed hashes and dates, package coverage, application dependencies and advisory aliases. Repeat on the candidate with frozen identical feeds including Java where applicable. Run separate private all-layer secret and license checks. Never publish unredacted logs. This recipe alone cannot pass security policy. Execute both functional contracts only in isolated runners with matching licensed fixtures and no credentials.

## Design references

[Hummingbird](https://hummingbird-project.io/docs/background/containers/image-pipeline/) connects dependency updates, generated image definitions, integration testing and advisories. Keep the input graph and evidence per platform. [Wolfi's public tree](https://github.com/wolfi-dev/os/blob/main/CONTRIBUTING.md) is a read-only sync. Changes require internal handling by Chainguard engineers on a best-effort basis. Prefer actionable reproductions or contributions to [apko](https://github.com/chainguard-dev/apko) and [Melange](https://github.com/chainguard-dev/melange) under their individual rules. [Iron Bank](https://docs-ironbank.dso.mil/hardening/manifest/) illustrates input tracking, with [justifications](https://docs-ironbank.dso.mil/hardening/justifications/) separate from runtime testing. No certification or vendor approval is implied.

## Replay of a recorded platform

Use a fresh checkout for each replay and enough temporary disk for scanner databases and expanded layers. The December observation used Crane 0.22.1, Syft 1.57.2, Trivy 0.77.0 and Grype 0.122.1 on macOS arm64. Verify the tools independently. The following fetches the recorded Linux amd64 platform without starting its entrypoint. Keep private outputs out of Git.

```sh
set -eu
umask 077
mkdir -p .private/anonymous
export DOCKER_CONFIG="$PWD/.private/anonymous"
export GRYPE_DB_CACHE_DIR="$PWD/.private/grype"
export TRIVY_CACHE_DIR="$PWD/.private/trivy"
grype db update
grype db status
trivy image --download-db-only
trivy image --download-java-db-only
curl -fsS --max-time 60 https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json -o .private/kev.json
python3 -m tools.fetch coder
python3 -m tools.baseline coder
python3 -m tools.summarize coder
```

Use the same family argument for all three commands. Process families serially to avoid cache contention. Refreshing summaries changes the working copy. Keep older evidence intact and review all generated fields before committing. The initial six measurements predate scanner binary and feed hashing in the collector. They contain report hashes and observed feed metadata. The native SBOM supplied Grype, while Trivy scanned the layout. Counts are observations, including unfixed and unknown findings. Differences in package URLs, Go version prefixes, advisory aliases, package backports and ecosystem coverage require manual resolution. Never infer vulnerability applicability from these counts. Review embedded and static dependencies independently. The [CISA KEV feed](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) snapshot provides prioritization only.
