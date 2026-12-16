"""Bounded public metadata survey. No source execution or automatic selection."""
import datetime
import json
import re
import subprocess
from pathlib import Path

REPOS = {
    "coder-workspace": "coder/images",
    "llama-cpp": "ggml-org/llama.cpp",
    "infinity": "michaelfeil/infinity",
    "docling-serve": "docling-project/docling-serve",
    "speaches": "speaches-ai/speaches",
    "xinference": "xorbitsai/inference",
    "ollama": "ollama/ollama",
    "litellm": "BerriAI/litellm",
    "tei": "huggingface/text-embeddings-inference",
    "vllm": "vllm-project/vllm",
}


def fetch(url):
    response = subprocess.run(
        ["curl", "-q", "-fsS", "--max-time", "15", "--max-filesize", "10000000", url],
        capture_output=True, check=True, timeout=20
    )
    return json.loads(response.stdout)


def inspect(repo):
    base = "https://api.github.com/repos/" + repo
    remote = "https://github.com/" + repo
    item = {"url": remote, "errors": []}
    for endpoint in ["", "/releases?per_page=10", "/issues?per_page=10", "/security-advisories?per_page=10"]:
        try:
            data = fetch(base + endpoint)
            if not endpoint:
                item["pushed_at"] = data["pushed_at"]
                item["license_hint"] = (data["license"] or {}).get("spdx_id")
                item["archived"] = data["archived"]
            elif endpoint.startswith("/releases"):
                item["releases"] = [
                    [r["tag_name"], r["published_at"], r["prerelease"]] for r in data
                ]
            elif endpoint.startswith("/issues"):
                item["issue_sample"] = [i["html_url"] for i in data if "pull_request" not in i]
            else:
                item["public_advisory_sample"] = [a["html_url"] for a in data]
        except (subprocess.SubprocessError, ValueError, KeyError, TypeError):
            item["errors"].append(base + endpoint)
    tag = next((r[0] for r in item.get("releases", []) if not r[2] and
                not re.search(r"rc|alpha|beta|dev", r[0], re.IGNORECASE)), None)
    ref = "refs/tags/" + tag if tag and re.fullmatch("[a-zA-Z0-9._+-]+", tag) else "HEAD"
    item["survey_ref"] = ref
    try:
        rows = subprocess.check_output(["git", "ls-remote", remote, ref, ref + "^{}"],
                                       text=True, timeout=25).splitlines()
        item["survey_commit"] = rows[-1].split()[0]
    except (subprocess.SubprocessError, IndexError):
        item["errors"].append(remote + " " + ref)
    return item


if __name__ == "__main__":
    output = {"observed": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    for family, repository in REPOS.items():
        output[family] = inspect(repository)
    path = Path(__file__).with_name("upstream.json")
    with path.open("x") as handle:
        json.dump(output, handle, indent=2)
        handle.write("\n")
