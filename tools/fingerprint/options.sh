# SPDX-License-Identifier: GPL-2.0-only
# The prepared desktop with rear cameras and cover touch (claude/touch-gpi-ring ddc4009)
# plus the fingerprint sensor. Source in a subshell before build-combined.sh, from a tree
# that has both; ramboot/build-ramboot makes one. The fingerprint application is reached
# with mainline's qcomtee. The QSEECOM driver (0001, 0002, 0005) is only for keymaster64,
# which signs the enrolment and asks Linux for its secure storage.
source "$(dirname "${BASH_SOURCE[0]}")/../native-shell/optional/camera-desktop/options.sh"
[[ $EXTRA_CONFIG == *'-touch4"'* && " $EXTRA_PATCHES " == *"/0002-dma-gpi-retire-read-commands.patch "* ]] || { echo "STOP: this base is not the desktop with cameras and touch" >&2; exit 1; }
F=../../fingerprint/patches
export EXTRA_PATCHES="$EXTRA_PATCHES $F/0001-tee-qseecom-import.patch $F/0002-mdt-loader-elf64-qsee.patch $F/0003-misc-fpc-tee-control.patch $F/0004-oneli-dt-fingerprint.patch $F/0005-tee-qseecom-reuse-device-pool.patch $F/0006-misc-fpc-tee-line-level-and-count.patch"
# "-iris3-cover3-camera3-" stays for the camera tools. At most 64 characters in all.
export EXTRA_CONFIG="${EXTRA_CONFIG/-touch4/-fp3} CONFIG_QCOMTEE=m CONFIG_QCOM_QSEECOM=y CONFIG_QCOM_MDT_LOADER=y CONFIG_TEE_QSEECOM=m CONFIG_SENSORS_FPC1264_TEE=m"
