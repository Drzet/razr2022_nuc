# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-only
# margay4, unchanged, plus the modem. CELLULAR_IPA=1 adds its data path, for later, build-cellular never sets it. Never
# booted with success. docs/evidence/cellular-esim-2026-12-29.md. Source in a subshell before build-combined.sh.
source "$(dirname "${BASH_SOURCE[0]}")/../margay4/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-margay4"'* ]] || { echo "STOP: this base is not margay4" >&2; exit 1; }
export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/cellular/0001-oneli-modem.patch ../optional/cellular/0003-oneli-why-no-storage.patch ../optional/cellular/0004-net-qrtr-announce-services-after-hello.patch"
if [ "${CELLULAR_IPA:-0}" = 1 ]; then
  for p in "$(dirname "${BASH_SOURCE[0]}")"/ipa/*.patch; do EXTRA_PATCHES+=" ../optional/cellular/ipa/${p##*/}"; done
  export EXTRA_PATCHES="$EXTRA_PATCHES ../optional/cellular/0002-oneli-ipa.patch"
fi
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay4/-margay4-cellular}"
