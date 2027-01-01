#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# cat5. A kernel from a commit of Drzet/linux, for every kernel after margay5. build-combined.sh is the old way: a base and
# a list of patches. It stays, the recipes up to margay5 hold it. Settings and everything after the source are the same.
# The recipe's options.sh gives KCOMMIT, KTREE, EXTRA_CONFIG, and in EXTRA_PATCHES only work that is not in the branch yet.
# Source it in a subshell before this.
set -euo pipefail
halt() { echo "STOP: $*" >&2; exit 1; }
[[ ${KCOMMIT:-} =~ ^[0-9a-f]{40}$ && ${KTREE:-} =~ ^[0-9a-f]{40}$ ]] || halt "the recipe names no commit and tree"
K=~/oneli/linux-ncm; mkdir -p ~/oneli
if [ ! -d $K/.git ]; then git init -q $K; git -C $K remote add origin https://github.com/Drzet/linux; fi
git -C $K cat-file -e "$KCOMMIT^{tree}" 2>/dev/null || git -C $K fetch -q --depth 1 origin "$KCOMMIT" || halt "Drzet/linux does not give commit $KCOMMIT"
[ "$(git -C $K rev-parse "$KCOMMIT^{tree}")" = "$KTREE" ] || halt "commit ${KCOMMIT:0:12} does not hold the source of the recipe"
echo "source: commit $KCOMMIT, tree $KTREE"
# Files that an earlier kernel's patches left in a copied folder
git -C $K clean -qfd -e /out
export KCOMMIT PATCHES="${EXTRA_PATCHES:-}" ART="${ART:-$HOME/oneli/dp-art2}" BASE="${BASE:-union}" RELEASE="${RELEASE:-0}"
export EXTRA_CONFIG="CONFIG_NETCONSOLE=m CONFIG_NETCONSOLE_DYNAMIC=y ${EXTRA_CONFIG:-}"
exec bash "$(dirname "$0")/build-lynx.sh" "$@"
