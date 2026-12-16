# Recovery and restart

## Authorized repository bootstrap

The connector returned 404 while authenticated as 0basedHuman. A 404 can also mean insufficient access. The connector has no repository creation action. The local GitHub CLI needs interactive authentication by the account owner. Use the normal browser flow without sharing a token.

```sh
gh auth login --web --hostname github.com
```

The coordinator resumes with the following checks.

```sh
git status --short --branch
git remote -v
git worktree list
python3 tools/swarm_ledger.py status
gh api user --jq .login
gh repo view 0basedHuman/opensecure-images --json nameWithOwner,visibility,defaultBranchRef,viewerPermission
```

Require the designated owner. If absence is confirmed with the owner's access, create exactly once using `gh repo create 0basedHuman/opensecure-images --public`. Re-read repository metadata. Inspect existing branches, content and rules, Actions permissions, billing restrictions and GHCR visibility. If ownership or permissions remain ambiguous, keep delivery blocked. Never change existing visibility or protections. For a verified new, empty destination with direct pushes allowed, set origin to https://github.com/0basedHuman/opensecure-images.git and use `git push -u origin main`. For an existing protected destination, reconcile history and use a branch and required PR checks. Do not bypass review. Record remote HEAD, workflow checks and runs in STATUS. See [maintenance](maintenance.md) for manual exercise of scheduled paths.

## Failed delivery

* **Dependency or scanner outage**. Retain inputs and the last successful signed release. Mark old observations stale. Resolve feeds in a fresh directory and rerun full matching scans before considering promotion. A missing fix goes to triage.
* **Registry outage or partial upload**. Freeze aliases. Inspect immutable tags, subject digest, referrers, checksums and journal. Resume only identical content. Reconcile anonymous readback before moving any alias. Stop on a collision.
* **Bad release**. Flag the digest withdrawn, notify consumers and remove it from recommendations. Use a fresh, independently reviewed decision to restore only a still-eligible former digest. Preserve signed history. Without a safe fallback suspend the alias through the authorized registry owner.
* **Signer or CI compromise**. Revoke affected grants, isolate runners, preserve private logs and reject affected identity and time windows. Review workflow sources, dependencies and all releases since the last trusted state. Rebuild cleanly, reverify consumers and obtain independent approval before resuming.
* **GPU or compliance**. Keep dispatch disabled until exact hardware, cost, licenses, cryptographic boundaries, operating environment and independent expert approvals are recorded. No separate expenditure or credential creation is authorized.
