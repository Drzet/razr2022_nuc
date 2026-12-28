# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# margay3, unchanged, plus issue 71: the volume up key and a torch that is allowed and ends by itself. Four
# patches, four settings for the restart after a crash, no new module. Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay3/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-margay3"'* ]] || { echo "STOP: this base is not margay3" >&2; exit 1; }
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/keys-torch/0001-oneli-volume-up.patch ../optional/keys-torch/0002-leds-qcom-flash-torch-with-an-end.patch ../optional/keys-torch/0003-oneli-torch-500-mA.patch ../optional/keys-torch/0004-leds-qcom-flash-oneli-torch-steps.patch"
# A crashed or hung kernel restarts by itself. margay3 has both lockup detectors, but they only report
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay3/-margay4} CONFIG_PANIC_TIMEOUT=5 CONFIG_PANIC_ON_OOPS=y CONFIG_BOOTPARAM_SOFTLOCKUP_PANIC=1 CONFIG_BOOTPARAM_HARDLOCKUP_PANIC=y"
