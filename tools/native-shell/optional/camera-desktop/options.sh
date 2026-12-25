# SPDX-License-Identifier: GPL-2.0-only
# The next installed desktop: iris3-cover3 plus cover touch plus the two rear cameras.
# The tested list of camera-touch, then what an installed system needs in addition.
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../camera-touch/options.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/camera-touch/0003-ov50a-mode-change-while-powered.patch ../optional/camera-desktop/0001-rear-cameras-only.patch ../optional/camera-desktop/0002-lens-power-only-in-use.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-camera3-touch3/-camera3-touch4}"
