# SPDX-License-Identifier: GPL-2.0-only
# Inner display RAM test: both internal screens, nothing else. Sourced by build-ramboot.
I=../optional/inner-display
export EXTRA_PATCHES="../optional/cover-display/0001-oneli-cover-display.patch ../optional/cover-display/0002-dpu-cmd-encoder-ctl-cleanup.patch $I/0001-dpu-single-dsc-encoder-for-one-slice.patch $I/0002-dpu-dsc-on-odd-pingpong.patch $I/0003-dpu-core-clock-for-command-mode.patch $I/0004-oneli-inner-display.patch $I/0005-mdss-power-cycle-once.patch"
export EXTRA_CONFIG='CONFIG_BACKLIGHT_CLASS_DEVICE=m CONFIG_DRM_PANEL_ONELI_COVER=m CONFIG_DRM_PANEL_ONELI_INNER=m CONFIG_LOCALVERSION="-dpdiag-inner2"'
