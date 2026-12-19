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
