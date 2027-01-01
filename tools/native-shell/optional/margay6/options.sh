# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# The kernel after margay5, from a commit. Today the same source and settings as margay5, with its own name.
# Source in a subshell before build-commit.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay5/options.sh"
# Branch oneli/margay5 of Drzet/linux
export KCOMMIT=b375c39501bfea8bb2bd30c37b9336eb9291a0f4 KTREE=e9734067f7b1fe86c27b2997c4a239bb9d1f8353
# Only what is not in the branch yet, one patch for one subject
export EXTRA_PATCHES=""
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay5/-margay6}"
