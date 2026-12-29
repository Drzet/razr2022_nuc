# SPDX-License-Identifier: GPL-2.0-only
source "$(dirname "${BASH_SOURCE[0]}")/../margay4/options.sh"
[[ $EXTRA_CONFIG == *'CONFIG_LOCALVERSION="-margay4"'* ]] || { echo "STOP: expected margay4" >&2; exit 1; }
F=../optional/flip-battery
export EXTRA_PATCHES="$EXTRA_PATCHES $F/0001-oneli-flip.patch $F/0002-oneli-flip-dt.patch $F/review/0003-oneli-control.patch $F/review/0004-oneli-thermal.patch $F/trial/0005-drivers.patch $F/trial/0006-arch.patch $F/trial/0007-deficit.patch ../optional/margay4-flip/0008-session.patch"
export EXTRA_CONFIG="${EXTRA_CONFIG/-margay4/-margay4-flip} CONFIG_CHARGER_ONELI_FLIP=m"
