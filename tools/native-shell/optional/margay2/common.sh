# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. Shared by build-margay2, run-margay2 and install-margay2. Sourced. How to talk to the phone is
# margay1's common.sh, unchanged. Here: margay1 is the installed kernel and the way back, 1 in the names.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../margay1" && pwd)/common.sh"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); W1=$W4; K1=$K4; R1=$R4; IMG1=$W1/oneli-shell-37ce90a8.img; SET1=$W1/camera-set-37ce90a8.json
I1=37ce90a8c617587356c7b67050258748e1a099a2784adcfaad5acc7ce4cf7371; RECIPE1=6e13ae17e6568b7e2af1df0ea33e7c73c475671ff2d24531cd1d2109c107e11d
R4=7.3.0-rc6-margay2; HOME4=$HOME/oneli/margay2/home; W4=$HOME4/oneli/shell; K4=$HOME4/oneli/linux-ncm; OUT=$HOME/oneli/private/margay2; mkdir -p -m 700 "$OUT"
SND=$(cd "$D/../sound" && pwd); HOLD=/etc/modprobe.d/oneli-sound-hold.conf
unset R3 W3 IMG3 SET3 RECIPE3 I3     # nothing here may take in3 for the installed kernel
# late-start on the phone. The order holds for margay1 as well, its cameras were lost on 26 December
late() { P 'cat > /run/late-start' < "$D/late-start" && S "sh /run/late-start $*"; }
# Image, modules and record of margay1 on cat5, by content. Only read, never written
margay1_here() {
  [ "$(cat "$W1/margay1.recipe" 2>/dev/null)" = "$RECIPE1" ] || halt "cat5 has no record of the installed margay1 (37ce90a8). Without it there is no way back"
  for f in "${IMG1##*/}" "modules-$R1.tar" "modules-$R1.id"; do grep -qF "  $f" "$W1/margay1.sha256" || halt "margay1's record does not name $f"; done
  { (cd "$W1" && sha256sum --quiet -c margay1.sha256) && [ "$(sha256sum < "$IMG1" | cut -c1-64)" = "$I1" ]; } > /dev/null 2>&1 || halt "the installed margay1 is not complete on cat5. Without it there is no way back"
  "$C/camset" check "$SET1" > "$OUT/margay1.txt" 2>&1 || { tail -3 "$OUT/margay1.txt"; halt "the set of margay1 on cat5 is damaged"; }
  echo "  ok  margay1 on cat5: image, modules and record, by content"; }
margay1_modules() { addr; "$C/camset" phone "$SET1" $A > "$OUT/phone-margay1.txt" 2>&1; }   # all files identical
# The finished margay2: which one, unchanged since its check, from the sources of this checkout
margay2_here() {
  local f; SET4=$(cat "$W4/margay2.set" 2>/dev/null) && [ -s "$SET4" ] || halt "no finished margay2. First: build-margay2"
  IMG4=$(cat "$W4/margay2.image"); I4=$(sha256sum < "$IMG4" | cut -c1-64); f=$("$D/check-recipe" source | sed -n 's/^RECIPE //p') || halt "the recipe in this checkout is not the accepted one"
  [ -n "$f" ] && [ "$f" = "$(cat "$W4/margay2.recipe")" ] || halt "margay2 was built from another recipe"
  (cd "$W4" && sha256sum --quiet -c margay2.sha256) || halt "margay2 has changed since its check"
  "$C/camset" check "$SET4" --baseline "$IMG1" "$I1" > "$OUT/margay2.txt" 2>&1 || { tail -4 "$OUT/margay2.txt"; halt "image, modules and margay1 do not fit together"; }
  echo "  ok  margay2 on cat5: ${IMG4##*/}, checked, same start program and firmware as margay1"; }
