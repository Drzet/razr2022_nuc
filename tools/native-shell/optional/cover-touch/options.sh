# SPDX-License-Identifier: GPL-2.0-only
# The installed iris3-cover3 plus cover touch. Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../monitoring/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-dpdiag-iris3-cover3"'* && " $EXTRA_PATCHES " == *" ../optional/cover-display/0002-dpu-cmd-encoder-ctl-cleanup.patch "* ]] || { echo "STOP: expected cover3 with CTL cleanup" >&2; exit 1; }
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/cover-touch/0001-oneli-cover-touch.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/iris3-cover3/iris3-touch2} CONFIG_TOUCHSCREEN_CYTTSP5=m"
