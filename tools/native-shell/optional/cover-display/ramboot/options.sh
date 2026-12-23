# SPDX-License-Identifier: GPL-2.0-only
# Cover display RAM test: the cover patch only. Sourced by build-ramboot.
export EXTRA_PATCHES="../optional/cover-display/0001-oneli-cover-display.patch"
export EXTRA_CONFIG='CONFIG_BACKLIGHT_CLASS_DEVICE=m CONFIG_DRM_PANEL_ONELI_COVER=m CONFIG_LOCALVERSION="-dpdiag-cover1"'
