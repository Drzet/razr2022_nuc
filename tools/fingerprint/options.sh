# SPDX-License-Identifier: GPL-2.0-only
# The prepared desktop with rear cameras and cover touch (claude/touch-gpi-ring ddc4009)
# plus the fingerprint sensor. Source in a subshell before build-combined.sh, from a tree
# that has both; ramboot/build-ramboot makes one. TrustZone is reached with mainline's
# qcomtee, so patches 0001, 0002 and 0005 (QSEECOM) are not in this build.
source "$(dirname "${BASH_SOURCE[0]}")/../native-shell/optional/camera-desktop/options.sh"
[[ $EXTRA_CONFIG == *'-touch4"'* && " $EXTRA_PATCHES " == *"/0002-dma-gpi-retire-read-commands.patch "* ]] || { echo "STOP: this base is not the desktop with cameras and touch" >&2; exit 1; }
F=../../fingerprint/patches
export EXTRA_PATCHES="$EXTRA_PATCHES $F/0003-misc-fpc-tee-control.patch $F/0004-oneli-dt-fingerprint.patch $F/0006-misc-fpc-tee-line-level-and-count.patch"
# "-iris3-cover3-camera3-" stays for the camera tools. At most 64 characters in all.
export EXTRA_CONFIG="${EXTRA_CONFIG/-touch4/-fp2} CONFIG_QCOMTEE=m CONFIG_SENSORS_FPC1264_TEE=m"
