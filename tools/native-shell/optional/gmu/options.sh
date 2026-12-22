# SPDX-License-Identifier: GPL-2.0-only
# Source in a subshell, then run build-combined.sh. One set per build:
#   . optional/gmu/options.sh irq        g01 g02, lost GMU answers (the recorded timeout)
#   . optional/gmu/options.sh recovery   irq + g03 g04 g05, GMU crash report and restart
#   . optional/gmu/options.sh upstream   g06 g07 g08, Linux 7.4 fixes for this GPU
#   . optional/gmu/options.sh bus        g09 g10 g11, memory bandwidth votes. Adds heat: after T
#   . optional/gmu/options.sh all        everything, compile check only
# Without this file the default build is unchanged.
_g=../optional/gmu
_i="$_g/g01-hfi-irq-keep-answers.patch $_g/g02-mask-hfi-before-boot.patch"
_r="$_g/g03-cm3-fault-bit.patch $_g/g04-cold-boot-after-hang.patch $_g/g05-bound-coredump-wait.patch"
_u="$_g/g06-reset-preempt-records.patch $_g/g07-gx-secondary-rail.patch $_g/g08-slumber-idle-bit.patch"
_b="$_g/g09-boot-bandwidth-vote.patch $_g/g10-a730-gmu-bandwidth.patch $_g/g11-dts-oneli-gpu-bandwidth.patch"
case "${1:-}" in
irq) export EXTRA_PATCHES="$_i" EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-gmuirq1"';;
recovery) export EXTRA_PATCHES="$_i $_r" EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-gmurec1"';;
upstream) export EXTRA_PATCHES="$_u" EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-gmuup1"';;
bus) export EXTRA_PATCHES="$_b" EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-gmubus1"';;
all) export EXTRA_PATCHES="$_i $_r $_u $_b" EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-gmuall"';;
*) echo "options.sh: irq, recovery, upstream, bus or all" >&2; unset EXTRA_PATCHES EXTRA_CONFIG; false;;
esac
