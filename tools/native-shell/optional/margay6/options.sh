# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# margay5 with memory, system cache and L3 on demand. README.md
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay5/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-margay5"'* ]] || { echo "STOP: this base is not margay5" >&2; exit 1; }
for p in 0016-cpufreq-sm8475-own-driver 0017-arm64-sm8450-cdsp-memory-path 0018-oneli-memory-on-demand 0019-a730-gmu-bandwidth 0020-oneli-gpu-bandwidth; do EXTRA_PATCHES+=" ../optional/margay6/$p.patch"; done
# Built in: without the L3 driver the processor has no clock control
export EXTRA_PATCHES EXTRA_CONFIG="${EXTRA_CONFIG/-margay5/-margay6} CONFIG_QCOM_ICC_BWMON=y CONFIG_INTERCONNECT_QCOM_OSM_L3=y"
