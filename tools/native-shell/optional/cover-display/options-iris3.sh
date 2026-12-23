# SPDX-License-Identifier: GPL-2.0-only
# Working desktop kernel (Iris2) plus the cover display. Source in a subshell
# before build-combined.sh, like iris/options.sh. Only after the RAM test has
# passed and the coordinator has approved an installed test.
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$here/../../iris/options.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/cover-display/0001-oneli-cover-display.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-dpdiag-iris2/-dpdiag-iris3} CONFIG_BACKLIGHT_CLASS_DEVICE=m CONFIG_DRM_PANEL_ONELI_COVER=m"
