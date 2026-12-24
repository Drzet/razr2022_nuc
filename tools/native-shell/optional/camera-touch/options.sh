# SPDX-License-Identifier: GPL-2.0-only
# The installed iris3-cover3 plus the cameras plus cover touch, third build: with the
# fix for the I2C read faults, the wait after waking the main lens, and the ultrawide
# sensor switched off after every stream.
# Source in a subshell before build-combined.sh. Both lists come from their own files.
source "$(dirname "${BASH_SOURCE[0]}")/../../camera/options-desktop.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/cover-touch/0001-oneli-cover-touch.patch ../optional/cover-touch/0002-dma-gpi-retire-read-commands.patch ../optional/camera-touch/0001-ak7375-wait-after-waking.patch ../optional/camera-touch/0002-hi1336-power-off-after-stream.patch"
# "-iris3-cover3-camera3-" stays in the name: the camera tools on the phone ask for it.
export EXTRA_CONFIG="${EXTRA_CONFIG/-cover3-camera3/-cover3-camera3-touch3} CONFIG_TOUCHSCREEN_CYTTSP5=m"
