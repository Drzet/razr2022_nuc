# SPDX-License-Identifier: GPL-2.0-only
# Optional fingerprint build. Source in a subshell before build-combined.sh.
# Do not mix with other experiments. Paths are relative to native-shell/patches.
F=../../fingerprint/patches
export EXTRA_PATCHES="$F/0001-tee-qseecom-import.patch $F/0002-mdt-loader-elf64-qsee.patch $F/0003-misc-fpc-tee-control.patch $F/0004-oneli-dt-fingerprint.patch $F/0005-tee-qseecom-reuse-device-pool.patch"
export EXTRA_CONFIG='CONFIG_QCOM_QSEECOM=y CONFIG_QCOM_MDT_LOADER=y CONFIG_TEE_QSEECOM=m CONFIG_SENSORS_FPC1264_TEE=m CONFIG_LOCALVERSION="-dpdiag-fp1"'
