# SPDX-License-Identifier: GPL-2.0-only
# Flip-pack RAM diagnostic: the bus patch only. Sourced by build-ramboot.
export EXTRA_PATCHES="../optional/pack-telemetry/patches/0001-oneli-flip-i2c-bus.patch"
export EXTRA_CONFIG='CONFIG_I2C_CHARDEV=y CONFIG_DEBUG_FS=y CONFIG_I2C_QCOM_GENI=y CONFIG_LOCALVERSION="-dpdiag-flip1"'
