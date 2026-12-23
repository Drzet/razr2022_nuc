# SPDX-License-Identifier: GPL-2.0-only
# Optional pack telemetry build. Source in a subshell before build-combined.sh.
# Do not mix with other experiments. Paths are relative to native-shell/patches.
P=../optional/pack-telemetry/patches
export EXTRA_PATCHES="$P/0001-oneli-flip-i2c-bus.patch $P/0002-qcom-battmgr-signed-temperature.patch"
export EXTRA_CONFIG='CONFIG_I2C_CHARDEV=y CONFIG_DEBUG_FS=y CONFIG_LOCALVERSION="-dpdiag-packs1"'
