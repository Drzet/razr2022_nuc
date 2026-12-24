# SPDX-License-Identifier: GPL-2.0-only
# The installed iris3-cover2 plus cover touch. Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../monitoring/options.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/cover-touch/0001-oneli-cover-touch.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/iris3-cover2/iris3-touch1} CONFIG_TOUCHSCREEN_CYTTSP5=m"
