# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. Shared by build-cellular and run-cellular. Sourced. How to talk to the phone is margay1's common.sh, unchanged.
# margay4 is the installed kernel and the way back, 4 in the names. The kernel with the modem has 5. It is only ever
# started from RAM: nothing here writes boot_a.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../margay4" && pwd)/common.sh"
M4=$D; D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); OUT=$HOME/oneli/private/cellular; mkdir -p -m 700 "$OUT"
R5=7.3.0-rc6-margay4-cellular; HOME5=$HOME/oneli/cellular/home; W5=$HOME5/oneli/shell; K5=$HOME5/oneli/linux-ncm; X=/run/oneli-cellular
# Image, modules and record of margay4 on cat5, by content. Its image has no fixed number: the recipe and margay4's own
# record say which one it is. Sets IMG4, I4, SET4
installed_here() { local D=$M4; margay4_here; }
margay4_modules() { addr; "$C/camset" phone "$SET4" $A > "$OUT/phone-margay4.txt" 2>&1; }     # all files identical
# The finished kernel with the modem, unchanged since its check, from the sources of this checkout. After installed_here
cellular_here() {
  local f; SET5=$(cat "$W5/cellular.set" 2>/dev/null) && [ -s "$SET5" ] || halt "no finished margay4-cellular. First: run-cellular build"
  IMG5=$(cat "$W5/cellular.image"); f=$("$D/check-recipe" source | sed -n 's/^RECIPE //p') || halt "the recipe in this checkout is not the accepted one"
  [ -n "$f" ] && [ "$f" = "$(cat "$W5/cellular.recipe")" ] || halt "margay4-cellular was built from another recipe"
  (cd "$W5" && sha256sum --quiet -c cellular.sha256) || halt "margay4-cellular has changed since its check"
  "$C/camset" check "$SET5" --baseline "$IMG4" "$I4" > "$OUT/cellular.txt" 2>&1 || { tail -4 "$OUT/cellular.txt"; halt "image, modules and margay4 do not fit together"; }
  echo "  ok  margay4-cellular on cat5: ${IMG5##*/}, checked, same start program and firmware as margay4"; }
part_send() { P "rm -rf $X; mkdir -m 700 $X && cat > $X/phone" < "$D/phone" && P "cat > $X/nfc-power" < "$D/nfc-power"; }
