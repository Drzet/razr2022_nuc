# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# The kernel after margay5, from a commit. margay5 with four repairs folded in, its settings and its own name.
# Source in a subshell before build-commit.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay5/options.sh"
# Branch oneli/margay6 of Drzet/linux
export KCOMMIT=d5df204919b0b0b39c66866653577ba068ed6179 KTREE=83ea0310127e07a830e2489c10135dee178924aa
# Only what is not in the branch yet, one patch for one subject
export EXTRA_PATCHES=""
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay5/-margay6}"
