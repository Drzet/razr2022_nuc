# SPDX-License-Identifier: GPL-2.0-only
# The installed iris3-cover3 plus the inner display. Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../../monitoring/options.sh"
I=../optional/inner-display
export EXTRA_PATCHES="$EXTRA_PATCHES $I/0001-dpu-single-dsc-encoder-for-one-slice.patch $I/0002-dpu-dsc-on-odd-pingpong.patch $I/0003-dpu-core-clock-for-command-mode.patch $I/0004-oneli-inner-display.patch $I/0005-mdss-power-cycle-once.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/iris3-cover3/iris3-inner1} CONFIG_DRM_PANEL_ONELI_INNER=m"
