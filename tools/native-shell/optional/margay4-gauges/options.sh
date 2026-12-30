# SPDX-License-Identifier: GPL-2.0-only
# Source comparison only. No release or start.
source "$(dirname "${BASH_SOURCE[0]}")/../margay4-paired/options.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/margay4-gauges/0013-main.patch ../optional/margay4-gauges/0014-flip.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay4-paired/-margay4-gauges}"
