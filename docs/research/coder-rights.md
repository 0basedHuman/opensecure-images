# Coder minimal workspace redistribution review

**Blocked for G00 rights and A03.** Engineering review on 2026-12-19 UTC.
The recipe license is identifiable. No candidate package closure, legal approval
or evidence of fulfilled source obligations exists.

## Recipe and baseline

The [repository survey](../../research/upstream.json) returned NOASSERTION.
Inspection of [LICENSE.md at c7cd0c4](https://github.com/coder/images/blob/c7cd0c472cdb9cee13d1c812f0e0ca2bd0015fbe/LICENSE.md)
confirms MIT terms for the repository, with an addendum addressing separate
package licenses. If adapting substantial portions of the
[minimal recipe](https://github.com/coder/images/blob/c7cd0c472cdb9cee13d1c812f0e0ca2bd0015fbe/images/minimal/ubuntu.Dockerfile),
retain its full license and notice including Copyright (c) 2020 Coder
Technologies Inc. Keep agent binaries and tokens out of the candidate.
Review agent terms separately if distributing the agent or caching it for others.

The [upstream measurement](../baseline/coder.json) covers Ubuntu 26.04,
linux/amd64, platform digest
`sha256:0ee3bc530e6f4c083a1749b513293be6bf7fb12af51a1470bf1e23d933d9a9b8`.
The December 16 snapshot is historical and excludes any proposed rebuild.
Recipe-to-binary provenance remains unconfirmed.

| Syft package rows | Empty license list | Only sha256-prefixed values | Other license metadata | Total |
|---|---:|---:|---:|---:|
| deb | 0 | 12 | 127 | 139 |
| go-module | 10 | 0 | 1 | 11 |
| Total | 10 | 12 | 128 | 150 |

Count each private normalized package record once by type and license array.
The 22 empty or hash-only records lack usable identifiers in this projection.
The other 128 still require review. Package copyright files can cover several
components with different terms. A label alone cannot determine which files
or exceptions apply. Counts of records with a license starting with GPL (112)
and LGPL (62) overlap.

* Empty Go records include Canonical Pebble, go-flags and x-go, GehirnInc
  crypt, Gorilla WebSocket, x/sys, x/term, tomb.v2, yaml.v2 and yaml.v3.
  Map each to the containing binary, source revision, vendored notices and
  bundled assets. The standard library alone supplied a Go license label.
* Hash-only deb records cover gcc-16-base, libgcc-s1, libstdc++6, libcrypt1,
  libgcrypt20, libgnutls30t64, libgssapi-krb5-2, libk5crypto3, libkrb5-3,
  libkrb5support0, libtasn1-6 and ubuntu-keyring. Recover the texts from
  the exact binary packages and compare with the corresponding sources.

## Candidate requirements

1. Packaging should resolve a fresh, signed base and dependency closure for
   Bash, Git, curl, CA trust, UTF-8 and archive utilities. Exclude sudo and
   avoid importing the example image. Document the base decision before
   construction. For Ubuntu, review [Canonical's IP policy](https://canonical.com/legal/intellectual-property-policy)
   for modified distributions, marks and rebuild conditions alongside each
   component's independent license. Resolve branding and any necessary
   permissions with the rights reviewer. A different base needs its own review.
2. Preserve package ownership and [package copyright files](https://www.debian.org/doc/debian-policy/ch-docs.html#copyright-information),
   including referenced common licenses. Inventory every layer, statically
   linked component and copied file. Bind version, architecture, source
   hashes, notices, exceptions and review decisions to the candidate digest.
3. For applicable [GPLv2 §3](https://spdx.org/licenses/GPL-2.0-only.html)
   and [GPLv3 §6](https://spdx.org/licenses/GPL-3.0-only.html) components,
   prepare complete matching source, distro patches and required build and
   installation scripts. Plan equivalent download access alongside binaries
   with explicit directions and retention. Check the chosen delivery route
   per license before publication. Test anonymous retrieval and hashes.
   For [LGPLv2.1 §6](https://spdx.org/licenses/LGPL-2.1-only.html) review
   replacement or relinking rights and required notices and materials.
4. Release review must resolve missing identifiers, trademark, export
   and patent questions, verify notices and source delivery, and archive
   the license inventory and evidence. Keep redistribution pending until
   independent approval covers the exact artifact.

## File evidence recovered on 2026-12-21 UTC

The [notice manifest](coder-notices.json) traces the 22 incomplete license records in the original Syft report. The [offline verifier](../../tools/coder_notices.py) pins both the Syft report and upstream manifest, checks each compressed layer digest, reads regular files without extraction and compares every observed copyright file occurrence to its Syft hash. All 12 Debian package records matched. They map to ten paths and seven distinct file hashes. Three GCC packages share one path and four Kerberos paths have identical bytes. These observations concern the archived layers. They do not establish final filesystem visibility or legal sufficiency.

All ten Go records point to /usr/bin/pebble. Nine dependency archives from the [Go module proxy](https://proxy.golang.org/) matched the embedded h1 values when recomputed from the complete file lists and contents. Fourteen root license, notice and patent documents were hashed. Review the GPL version 3 text in canonical/x-go, both YAML modules' libyaml terms, and the PATENTS files in x/sys and x/term. Check actual included files and any exceptions before drawing conclusions. This review did not establish complete notice coverage.

The main module has no embedded h1. Its [reported source revision](https://github.com/canonical/pebble/commit/f036f355de3580c85ce04b30d4cf284e928b8afb) returned HTTP 422 from the GitHub commit API and the exact pseudo-version returned HTTP 404 from the proxy. These observations do not establish why it was unavailable. Require authenticated source correspondence from the supplier before considering reuse. Prefer leaving Pebble out of a new minimal input set if a tested workspace lifecycle can operate without it. Keep the review open even if a different release is accessible.

### Reproduction

Use the original private OCI layout and Syft report in .private/raw/coder. Populate .private/notices/modules/cache/download with the nine exact proxy ZIP URLs in the manifest, preserving the path after the host. The collection used Go 1.25.4 with local toolchain selection and a private module cache. The x/sys and x/term requests reported a Go 1.26 minimum after caching their archives. Only the archive hashes and files were used. No build or source execution was attempted. Compare a new rendering from the repository root.

```sh
python3 -m tools.coder_notices > .private/notices/replay.json
cmp docs/research/coder-notices.json .private/notices/replay.json
```

The pinned evidence is for this upstream digest only. Acquire and check new evidence for each candidate. A matching hash establishes file identity. A03 remains blocked.

## Workspace behavior with Pebble masked

On December 21 UTC the [first run](https://github.com/0basedHuman/opensecure-images/actions/runs/50727754758) passed the original case and failed the masked case. A local reproduction showed that Bash type -P could resolve an empty, non-executable file. Commit fb4c5ed checks executable access in every PATH directory and places the test repository in a dedicated directory under the home.

The [hosted retry](https://github.com/0basedHuman/opensecure-images/actions/runs/50727851208) passed four phases on the original amd64 digest. The [probe](../../tests/e2e/upstream.sh) verified the Bash default command and original Pebble hash. It repeated the offline workspace checks with an empty read-only file mounted over /usr/bin/pebble. It then created a Git commit on a fresh Docker home volume and verified the committed file and clean tree after removing the container and attaching that volume to a replacement. Both volume phases masked Pebble. Containers had no network or capabilities. The runner removed the containers and test volume.

Exclude Pebble from the proposed minimal input list unless agent testing demonstrates a dependency. Masking leaves the original bytes in the upstream layer and does not resolve source obligations. Use independently reviewed inputs for any future construction. Login profiles, agent bootstrap, control plane, SSH and custom CA trust remain untested in this run. Repeat against a qualified candidate before accepting parity.
