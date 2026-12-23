# SPDX-License-Identifier: GPL-2.0-only
# Optional thermal telemetry build. Source in a subshell before build-combined.sh.
# Do not mix with other experiments. Paths are relative to native-shell/patches.
# TRACE=1 adds the kernel event tracer for "oneli-thermal trace" (off in the default build).
ONELI_THERM=../optional/thermal/patches
export EXTRA_PATCHES="$ONELI_THERM/0001-oneli-board-thermistors.patch $ONELI_THERM/0002-adc7-report-timeout.patch"
export EXTRA_CONFIG='CONFIG_QCOM_SPMI_ADC5=m CONFIG_ARM64_AMU_EXTN=y CONFIG_LOCALVERSION="-dpdiag-therm1"'
[ "${TRACE:-0}" = 1 ] && EXTRA_CONFIG="$EXTRA_CONFIG CONFIG_FTRACE=y CONFIG_ENABLE_DEFAULT_TRACERS=y"
true
