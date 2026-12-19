# Replay one upstream baseline

Use **Upstream baseline** in Actions on the reviewed main branch. Select one recorded family. The job runs anonymously on Linux amd64, downloads the reviewed index and platform digest, then invokes tools.fetch, tools.baseline and tools.summarize. It never runs the image. A successful run shows report hashes, scanner exit codes, package and advisory group counts and KEV alias matches. These are upstream observations only. No G00 or stable release decision follows from them.

```sh
gh workflow run baseline.yml --ref main -f family=coder
gh run list --workflow baseline.yml --limit 5
gh run view "$RUN_ID" --log
```

The workflow has read-only contents access, a 55-minute job deadline and a single concurrency group. A newer pending dispatch may replace a queued dispatch. Run one at a time. No raw report, OCI layer, scanner log, environment variable or arbitrary upstream text belongs in public artifacts. The job leaves the files on its ephemeral runner with no upload. For private investigation use a separate clean Linux amd64 checkout on an isolated host with Python 3.10 or newer and /usr/bin/curl.

```sh
python3 -m tools.ci_scanners --family coder
```

The command requires an absent .private directory, creates it with restricted access and replaces the selected docs/baseline JSON inside this disposable checkout. Keep that checkout private. The generated file includes upstream metadata and requires review before publication. If a stage fails, identify the last stage in the log. Check registry limits, feed availability, tool hashes and runner disk capacity before retrying in a fresh checkout. Never reuse partial results. The separate `--crane-only` mode creates .private/bin/crane and exits without fetching feeds or images.

## Tool pin review

On 2026-12-19 UTC the Linux archives below were downloaded and hashed separately from [GitHub release asset metadata](https://docs.github.com/en/rest/releases/assets). All four SHA-256 values matched. The pins in tools/ci_scanners.py bind exact release URLs and archive bytes. This checks integrity against the reviewed metadata. Both originate at GitHub and do not independently authenticate the upstream publisher.

| Tool | Release metadata |
|---|---|
| crane | [v0.22.1](https://api.github.com/repos/google/go-containerregistry/releases/tags/v0.22.1) |
| Syft | [v1.57.2](https://api.github.com/repos/anchore/syft/releases/tags/v1.57.2) |
| Grype | [v0.122.1](https://api.github.com/repos/anchore/grype/releases/tags/v0.122.1) |
| Trivy | [v0.77.0](https://api.github.com/repos/aquasecurity/trivy/releases/tags/v0.77.0) |

To update a pin, review the release and signatures, compare the SHA-256 of the downloaded archive against the API asset digest, inspect its regular binary member and retest the report schema, feed locations and both installer modes. Keep scanner versions fixed across matched comparisons. Fresh [KEV](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json), Grype and Trivy snapshots can change the results between runs. Replaying a subject does not reproduce its historical feed contents or prove scanner coverage.
