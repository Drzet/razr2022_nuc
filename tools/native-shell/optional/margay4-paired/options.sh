# SPDX-License-Identifier: GPL-2.0-only
# Source only, ordered on the merged #102 kernel. No release.
source "$(dirname "${BASH_SOURCE[0]}")/../margay4-flip3/options.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/margay4-paired/0011-normal.patch ../optional/margay4-paired/0012-private.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay4-flip3/-margay4-paired}"
