# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# margay4-paired, both gauges, daily charging, the modem as in recipe 8e467bf895db, and memory speed on demand. docs/evidence/cellular-permanent-plan-2026-12-30.md
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay4-paired/options.sh"
paired=$EXTRA_PATCHES; config=$EXTRA_CONFIG
source "$(dirname "${BASH_SOURCE[0]}")/../cellular/options.sh"
[[ $EXTRA_PATCHES == "$paired "* && $config == *'CONFIG_LOCALVERSION="-margay4-paired"'* ]] || { echo "STOP: this base is not margay4-paired" >&2; exit 1; }
export EXTRA_PATCHES="$paired ../optional/margay4-gauges/0013-main.patch ../optional/margay4-gauges/0014-flip.patch ../optional/margay5/0015-full.patch ../optional/margay5/0016-daily.patch${EXTRA_PATCHES#"$paired"}"
for p in 0017-cpufreq-sm8475-own-driver 0018-arm64-sm8450-cdsp-memory-path 0019-oneli-memory-on-demand 0020-a730-gmu-bandwidth 0021-oneli-gpu-bandwidth; do EXTRA_PATCHES+=" ../optional/margay5/$p.patch"; done
# Built in: without the L3 driver the processor has no clock control
export EXTRA_CONFIG="${config/-margay4-paired/-margay5} CONFIG_QCOM_ICC_BWMON=y CONFIG_INTERCONNECT_QCOM_OSM_L3=y"
