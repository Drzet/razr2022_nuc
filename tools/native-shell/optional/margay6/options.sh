# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# The kernel after margay5, from a commit. margay5 with three repairs folded in, its settings and its own name.
# Source in a subshell before build-commit.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay5/options.sh"
# Branch oneli/margay6 of Drzet/linux
export KCOMMIT=561277b1a4827ca6745666a9a46726bb6d1512a1 KTREE=5562ee9f65864ca265576ec9110a0989be9cda39
# Only what is not in the branch yet, one patch for one subject
export EXTRA_PATCHES=""
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay5/-margay6}"
