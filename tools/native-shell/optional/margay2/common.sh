# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. For build-margay2, sourced. Everything about the phone and in3 is that of margay1, unchanged.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../margay1" && pwd)/common.sh"
D1=$D; R1=$R4; W1=$W4; K1=$K4; OUT1=$OUT
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); R4=7.3.0-rc6-margay2
HOME4=$HOME/oneli/margay2/home; W4=$HOME4/oneli/shell; K4=$HOME4/oneli/linux-ncm; OUT=$HOME/oneli/private/margay2; mkdir -p -m 700 "$OUT"
# The finished margay1 that ran on 26 December, checked by its own function
margay1_base() {
  ( D=$D1; R4=$R1; W4=$W1; K4=$K1; OUT=$OUT1; margay1_here ) || exit 1
  IMG1=$(cat "$W1/margay1.image"); [[ $(sha256sum < "$IMG1") == 37ce90a8* ]] || halt "cat5 has another margay1 than the one that ran on 26 December"; }
