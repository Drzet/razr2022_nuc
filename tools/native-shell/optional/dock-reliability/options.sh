# SPDX-License-Identifier: GPL-2.0-only
# Source in a subshell, then run build-combined.sh. One set per build:
#   . optional/dock-reliability/options.sh teardown   u01-u09, PC to dock reset
#   . optional/dock-reliability/options.sh aux        d01 d02, adapter AUX loss
#   . optional/dock-reliability/options.sh lanes      aux + d03 d04, four lanes with pin C/E
# Without this file the default build is unchanged.
_d=../optional/dock-reliability
_t="$_d/u01-dwc3-reject-disabled-ep.patch $_d/u02-dwc3-track-end-transfer-timeout.patch $_d/u03-dwc3-clear-delayed-stop.patch $_d/u04-dwc3-noop-start-streams-only.patch $_d/u05-dwc3-wait-end-transfer.patch $_d/u06-dwc3-reset-ep-flags.patch $_d/u07-dwc3-recover-end-transfer-timeout.patch $_d/u08-dwc3-halt-before-host.patch $_d/u09-dwc3-recovery-per-role.patch"
_a="$_d/d01-ucsi-leave-mux-to-altmode.patch $_d/d02-msm-dp-report-training-failure.patch"
_l="$_d/d03-msm-dp-lanes-from-typec-mode.patch $_d/d04-dts-oneli-dp-four-lanes.patch"
case "${1:-}" in
teardown) export EXTRA_PATCHES="$_t" EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-dock1"';;
aux) export EXTRA_PATCHES="$_a" EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-aux1"';;
lanes) export EXTRA_PATCHES="$_a $_l" EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-lanes1"';;
*) echo "options.sh: teardown, aux or lanes" >&2; unset EXTRA_PATCHES EXTRA_CONFIG; false;;
esac
