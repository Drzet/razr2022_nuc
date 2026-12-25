# SPDX-License-Identifier: GPL-2.0-only
# Next desktop kernel: the installed in2, unchanged, plus g01 and g02 against the lost answers
# of the graphics chip's power controller. Nothing else, no setting, no device tree.
# Kept apart from ../in2, whose tools must go on describing the installed in2.
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../in2/options.sh"
[[ $EXTRA_CONFIG == *'-camera3-in2"'* ]] || { echo "STOP: this base is not the installed desktop in2" >&2; exit 1; }
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/gmu/g01-hfi-irq-keep-answers.patch ../optional/gmu/g02-mask-hfi-before-boot.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-camera3-in2/-camera3-in3}"
