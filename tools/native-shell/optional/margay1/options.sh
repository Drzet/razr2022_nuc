# SPDX-License-Identifier: GPL-2.0-only
# First kernel with the project's own name: the installed in3, unchanged, plus the reset after a
# failed switch of the graphics chip, the brightness report of the inner panel, the CPU capacities,
# PCIe0 without L0s and both rear cameras turned by 180 degrees. Kept apart from ../in3, whose tools must go on describing the installed in3.
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../in3/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-dpdiag-iris3-cover3-camera3-in3"'* ]] || { echo "STOP: this base is not the installed desktop in3" >&2; exit 1; }
M=../optional/margay1
export EXTRA_PATCHES="$EXTRA_PATCHES $M/0001-drm-msm-reset-after-a-failed-preemption.patch $M/0002-panel-oneli-inner-report-brightness.patch $M/0003-sm8450-cpu-capacities.patch $M/0004-pcie0-without-l0s.patch $M/0005-rear-cameras-rotation-270.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-dpdiag-iris3-cover3-camera3-in3/-margay1} CONFIG_LOCALVERSION_AUTO=n"
# Set and empty. Without it the kernel appends a "+" when LOCALVERSION_AUTO is off (scripts/setlocalversion)
export LOCALVERSION=
unset M
