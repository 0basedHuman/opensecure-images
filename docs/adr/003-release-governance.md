# 003. Release governance and licensing

Decision on 2026-12-21 UTC by the coordinator. **Hold all six families at G00.** Continue upstream testing and evidence collection. Keep signing, package writes and stable aliases disabled. No exception is proposed.

## License selection

Select [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) for original project code, subject to rights-holder authorization. Its explicit contributor patent grant and preservation of attribution fit reusable infrastructure. This decision record grants no license. Before applying a LICENSE file, verify authorship and authority over existing contributions, separate third-party material and capture the rights holder's approval in a reviewed change. Preserve required notices. Do not label entire containers, third-party recipes, data or model fixtures Apache-2.0.

For Coder, review the [package inventory and delivery requirements](../research/coder-rights.md) first. The upstream recipe has MIT terms. Of 150 historical package records, 22 lack usable license identifiers. Review all 150 when assessing the upstream baseline. For a proposed build, bind the full input list to source revisions, package licenses, notices, applicable source delivery and trademark terms. Exclude unverified inputs or keep the build blocked. Reconcile every shipped file and package against the final SBOM and test anonymous source retrieval before A03 can pass.

## Independent review

At 433f554 the security worker inspected the Coder assessment, release review and CODEOWNERS with git show. The retry after a quota interruption confirmed missing package rights evidence and incomplete ownership coverage for research, documentation and tests. The coordinator verified these findings and extended review routing to all paths. This engineering review carries no approval authority.

A qualified human independent of the author must review each G00 decision on the exact proposed inputs. Record the reviewer, UTC time, reviewed commit, platform digest, competition and demand evidence, significant improvement, maintenance cost, contribution path and rights assessment. Attach the review URL and supporting evidence hashes. Record unresolved issues as blocking. Refresh stale evidence and invalidate approval on material changes. A maintainer with appropriate rights must separately resolve licensing questions. Repeat for each [family](../review.md). A passing upstream probe cannot establish downstream parity.

## GitHub rollout in order

Read-only API checks on 2026-12-21 UTC found public main at 433f554 unprotected, zero repository rulesets, zero environments and one account with push access. The default Actions token was read-only with PR review approval disabled. Keep those token defaults. No repository settings were changed.

1. The owner designates a trusted independent human who can review the software and grants only the access needed for a qualifying review. Include an eligible independent code owner alongside the maintainer in CODEOWNERS. Verify review routing on a harmless PR before enforcing it. With only the author eligible, required review could strand changes.
2. With explicit owner authorization, [protect main](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches). Require a PR, at least one independent code owner approval, dismissal of stale approvals, approval of the latest push by someone else, resolved conversations and an up-to-date Verify code and catalog check from GitHub Actions. Apply restrictions to administrators. Allow no bypass actors, force pushes or deletion. Test that an unapproved change, a failed check and a new push after approval all prevent merging.
3. Before referencing it in any job, configure a [release environment](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) restricted to the exact main branch with no tag rules. Require an independent reviewer, prevent self-review and disallow administrator bypass. Verify these controls with a harmless job without write privileges. GitHub accepts one of the listed environment reviewers. Preserve the separate documented licensing and qualification decisions.
4. Keep untrusted builds separate from the release job. Bind the approved source, test results, SBOM, scanner evidence and provenance to the exact digest. Limit OIDC and package write access to the protected trusted job. Verify the signer and workflow identity, anonymous pull, attestations and evidence before moving any stable alias. Reject missing or changed controls. Exercise failed verification and rollback with a disposable target before publication.

Recheck effective settings and approvals on every release attempt. Archive sanitized results alongside the decision. This record does not activate a signer or meet any of the [release gates](../review.md).

## Read-only diagnostic

Run `python3 -m tools.governance` from a reviewed checkout using an existing authenticated GitHub CLI session with permission to inspect the settings. Only GET requests go to the fixed repository on github.com. The output includes the observed commit and UTC time. It omits identities, API payloads and error bodies. Compare the commit against the intended revision.

Exit 1 means a setting is missing, unverifiable or changed during inspection. Exit 0 means the inspected fields matched and manual review remains required. The tool always reports `release_authorized=false`. The diagnostic checks classic branch protection, the GitHub Actions app ID observed on Verify code and catalog, read-only token defaults and selected [environment](https://docs.github.com/en/rest/deployments/environments) and [branch policy](https://docs.github.com/en/rest/deployments/branch-policies) fields. Missing fields, including administrator bypass visibility, require investigation. Ruleset-only configurations require separate assessment. The collaborator and environment lists examine the first 100 entries, so larger repositories may require additional verification.

Two accounts with push access cannot establish independence, ownership coverage or human approval. Confirm reviewer identities, effective permission boundaries, actual enforcement, final commit and all release evidence separately. Repeat the diagnostic after configuration changes. Do not add privileged credentials to validation jobs.
