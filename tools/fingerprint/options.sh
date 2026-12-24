# SPDX-License-Identifier: GPL-2.0-only
# The installed iris3-cover3 plus the fingerprint sensor, nothing else. Source in a
# subshell before build-combined.sh. No camera and no other experiment together with it.
source "$(dirname "${BASH_SOURCE[0]}")/../native-shell/optional/monitoring/options.sh"
F=../../fingerprint/patches
export EXTRA_PATCHES="$EXTRA_PATCHES $F/0001-tee-qseecom-import.patch $F/0002-mdt-loader-elf64-qsee.patch $F/0003-misc-fpc-tee-control.patch $F/0004-oneli-dt-fingerprint.patch $F/0005-tee-qseecom-reuse-device-pool.patch $F/0006-misc-fpc-tee-line-level-and-count.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-iris3-cover3/-iris3-cover3-fp1} CONFIG_QCOMTEE=m CONFIG_QCOM_QSEECOM=y CONFIG_QCOM_MDT_LOADER=y CONFIG_TEE_QSEECOM=m CONFIG_SENSORS_FPC1264_TEE=m"
