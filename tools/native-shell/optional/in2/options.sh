# SPDX-License-Identifier: GPL-2.0-only
# Next desktop kernel, recipe only, no build released. The installed in1 (all its patches,
# unchanged) plus: the clock that survives a power-off, and the fold line GPIO115 free for use.
# Kept apart from ../inner-touch, whose tools must go on describing the installed in1.
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../inner-touch/options.sh"
[[ $EXTRA_CONFIG == *'-camera3-in1"'* ]] || { echo "STOP: this base is not the installed desktop in1" >&2; exit 1; }
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/rtc/0001-oneli-rtc.patch ../optional/in2/0001-oneli-free-the-fold-line.patch"
# HCTOSYS off: the kernel would take the bare counter, a date near 1970, for the time.
export EXTRA_CONFIG="${EXTRA_CONFIG/-camera3-in1/-camera3-in2} CONFIG_RTC_DRV_PM8XXX=m CONFIG_RTC_HCTOSYS=n"
