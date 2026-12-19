# Recovery and restart

## Verify the existing destination

The public repository was created on December 19, 2026. Use the existing origin. If a future lookup returns 404, verify identity and repository access before taking any action. Do not recreate the repository or change visibility. Confirm current targets with the checks below.

```sh
git status --short --branch
git remote -v
git worktree list
python3 tools/swarm_ledger.py status
gh api user --jq .login
gh repo view 0basedHuman/opensecure-images --json nameWithOwner,visibility,defaultBranchRef,viewerPermission
```

Confirm the authenticated account, origin, default branch, branch rules and protected environments. Reconcile remote changes before pushing. Use a PR if required. Inspect run conclusions, required jobs and failed logs. Never bypass review. See [maintenance](maintenance.md) for scheduled and manual paths.

## Failed delivery

* **Dependency or scanner outage**. Retain inputs and the last successful signed release. Mark old observations stale. Resolve feeds in a fresh directory and rerun full matching scans before considering promotion. A missing fix goes to triage.
* **Registry outage or partial upload**. Freeze aliases. Inspect immutable tags, subject digest, referrers, checksums and journal. Resume only identical content. Reconcile anonymous readback before moving any alias. Stop on a collision.
* **Bad release**. Flag the digest withdrawn, notify consumers and remove it from recommendations. Use a fresh, independently reviewed decision to restore only a still-eligible former digest. Preserve signed history. Without a safe fallback suspend the alias through the authorized registry owner.
* **Signer or CI compromise**. Revoke affected grants, isolate runners, preserve private logs and reject affected identity and time windows. Review workflow sources, dependencies and all releases since the last trusted state. Rebuild cleanly, reverify consumers and obtain independent approval before resuming.
* **GPU or compliance**. Keep dispatch disabled until exact hardware, cost, licenses, cryptographic boundaries, operating environment and independent expert approvals are recorded. No separate expenditure or credential creation is authorized.
