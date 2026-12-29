# SPDX-License-Identifier: GPL-2.0-only
source "$(dirname "${BASH_SOURCE[0]}")/../margay4-flip/options.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/margay4-flip2/0009-reasons.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay4-flip/-margay4-flip2}"
