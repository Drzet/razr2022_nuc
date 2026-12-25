# SPDX-License-Identifier: GPL-2.0-only
# NOT for the installed desktop: that one takes ../in2/options.sh.
# The monitoring build plus the PMIC clock. Source in a subshell before build-combined.sh.
# HCTOSYS must stay off: it would copy the bare counter (a date near 1970) to the system time.
source "$(dirname "${BASH_SOURCE[0]}")/../monitoring/options.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/rtc/0001-oneli-rtc.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/iris3-cover3/iris3-rtc1} CONFIG_RTC_DRV_PM8XXX=m CONFIG_RTC_HCTOSYS=n"
