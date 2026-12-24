# SPDX-License-Identifier: GPL-2.0-only
# The installed iris3-cover3 plus all three cameras plus cover touch.
# Source in a subshell before build-combined.sh. Both lists come from their own files.
source "$(dirname "${BASH_SOURCE[0]}")/../../camera/options-desktop.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/cover-touch/0001-oneli-cover-touch.patch"
# "-iris3-cover3-camera3-" stays in the name: the camera tools on the phone ask for it.
export EXTRA_CONFIG="${EXTRA_CONFIG/-cover3-camera3/-cover3-camera3-touch} CONFIG_TOUCHSCREEN_CYTTSP5=m"
