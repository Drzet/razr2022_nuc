# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# margay4-paired, unchanged, plus the modem and its data path (IPA v5.1). docs/evidence/cellular-data-plan-2026-12-30.md
# Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay4-paired/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-margay4-paired"'* ]] || { echo "STOP: this base is not margay4-paired" >&2; exit 1; }
for p in "$(dirname "${BASH_SOURCE[0]}")"/ipa/000[1-3]-*.patch; do EXTRA_PATCHES+=" ../optional/cellular/ipa/${p##*/}"; done
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/cellular/0001-oneli-modem.patch ../optional/cellular/0003-oneli-why-no-storage.patch ../optional/cellular/0004-net-qrtr-announce-services-after-hello.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay4-paired/-margay4-paired-cellular}"
