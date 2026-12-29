# SPDX-License-Identifier: GPL-2.0-only
source "$(dirname "${BASH_SOURCE[0]}")/../margay4-flip2/options.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/margay4-flip3/0010-use.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay4-flip2/-margay4-flip3}"
