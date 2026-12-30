# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# margay4-paired, its two gauges, and the modem as in recipe 8e467bf895db. docs/evidence/cellular-permanent-plan-2026-12-30.md
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay4-paired/options.sh"
paired=$EXTRA_PATCHES; config=$EXTRA_CONFIG
source "$(dirname "${BASH_SOURCE[0]}")/../cellular/options.sh"
[[ $EXTRA_PATCHES == "$paired "* && $config == *'CONFIG_LOCALVERSION="-margay4-paired"'* ]] || { echo "STOP: this base is not margay4-paired" >&2; exit 1; }
export EXTRA_PATCHES="$paired ../optional/margay4-gauges/0013-main.patch ../optional/margay4-gauges/0014-flip.patch ../optional/margay5/0015-full.patch${EXTRA_PATCHES#"$paired"}"
export EXTRA_CONFIG="${config/-margay4-paired/-margay5}"
