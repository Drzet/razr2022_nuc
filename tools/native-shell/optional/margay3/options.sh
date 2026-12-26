# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# margay2, unchanged, plus what the owner's phone showed on 26 December 2026: the loudspeakers' bus stays out of
# clock stop (../sound/add-bus.sh, three patches), and the inner screen's own compression ranges (one patch).
# No new setting, no new module. Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay2/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-margay2"'* ]] || { echo "STOP: this base is not margay2" >&2; exit 1; }
source "$(dirname "${BASH_SOURCE[0]}")/../sound/add-bus.sh"
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/inner-lines/0001-inner-panel-own-ranges.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay2/-margay3}"
