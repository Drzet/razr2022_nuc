# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# margay3, unchanged, plus issue 71: the volume up key and a torch that is allowed and ends by itself. Four
# patches, two settings for the restart of a dead kernel, no new module. Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay3/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-margay3"'* ]] || { echo "STOP: this base is not margay3" >&2; exit 1; }
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/keys-torch/0001-oneli-volume-up.patch ../optional/keys-torch/0002-leds-qcom-flash-torch-with-an-end.patch ../optional/keys-torch/0003-oneli-torch-500-mA.patch ../optional/keys-torch/0004-leds-qcom-flash-oneli-torch-steps.patch"
# Only a kernel that has stopped for good restarts by itself (owner, 28 December). After the crash of one driver it
# goes on and has it in the log, as margay3 does. A processor that is stuck but takes interrupts is only reported
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay3/-margay4} CONFIG_PANIC_TIMEOUT=5 CONFIG_BOOTPARAM_HARDLOCKUP_PANIC=y"
