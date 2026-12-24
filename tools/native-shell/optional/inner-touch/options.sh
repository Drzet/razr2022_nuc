# SPDX-License-Identifier: GPL-2.0-only
# Rear cameras, cover touch and the fingerprint parts (tools/fingerprint/options.sh at
# 49e81e45), then the inner display (d176891), then touch on both screens.
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../../../fingerprint/options.sh"
[[ $EXTRA_CONFIG == *'-camera3-fp2"'* ]] || { echo "STOP: this base is not the desktop with the fingerprint patches" >&2; exit 1; }
I=../optional/inner-display; U=../optional/inner-touch
export EXTRA_PATCHES="$EXTRA_PATCHES $I/0001-dpu-single-dsc-encoder-for-one-slice.patch $I/0002-dpu-dsc-on-odd-pingpong.patch $I/0003-dpu-core-clock-for-command-mode.patch $I/0004-oneli-inner-display.patch $I/0005-mdss-power-cycle-once.patch $U/0001-oneli-inner-touch.patch $U/0002-oneli-cover-touch-size.patch"
# Replaced, not appended: the full kernel name has 61 of 64 characters.
export EXTRA_CONFIG="${EXTRA_CONFIG/-fp2/-in1} CONFIG_DRM_PANEL_ONELI_INNER=m CONFIG_TOUCHSCREEN_GOODIX_BERLIN_I2C=m"
