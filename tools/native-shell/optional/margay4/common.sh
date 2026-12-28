# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. Shared by build-margay4, run-margay4 and install-margay4. Sourced. How to talk to the phone is margay1's
# common.sh, unchanged. Here: margay3 is the installed kernel and the way back, 1 in the names. margay2 is not needed.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../margay3" && pwd)/common.sh"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); W1=$W4; K1=$K4; R1=$R4; IMG1=$W1/oneli-shell-a5dfb305.img; SET1=$W1/camera-set-a5dfb305.json
I1=a5dfb305410b99fccdce9a49e08c8d7ffbf3d0cb1cdbf0cd05b0987b2140ea89; RECIPE1=53497206aea946fddb2dd541a84a405be39694239c3fe7667ae6f79186af966b
R4=7.3.0-rc6-margay4; HOME4=$HOME/oneli/margay4/home; W4=$HOME4/oneli/shell; K4=$HOME4/oneli/linux-ncm; OUT=$HOME/oneli/private/margay4; mkdir -p -m 700 "$OUT"
unset -f margay2_here margay2_modules awake
checks_send() { sed 's/rc6-margay2/rc6-margay4/' "$D/../margay2/checks" | P 'rm -rf /run/margay4; mkdir -m 700 /run/margay4 && cat > /run/margay4/checks'; }
new_send() { tar -C "$D/../keys-torch" -cf - phone oneli-torch oneli-torch.desktop | P 'rm -rf /run/keys-torch; mkdir -m 700 /run/keys-torch && tar -C /run/keys-torch --no-same-owner -xf -'; }
# Image, modules and record of margay3 on cat5, by content. Only read, never written
margay3_here() {
  [ "$(cat "$W1/margay3.recipe" 2>/dev/null)" = "$RECIPE1" ] || halt "cat5 has no record of the installed margay3 (3492aa87). Without it there is no way back"
  for f in "${IMG1##*/}" "modules-$R1.tar" "modules-$R1.id"; do grep -qF "  $f" "$W1/margay3.sha256" || halt "margay3's record does not name $f"; done
  { (cd "$W1" && sha256sum --quiet -c margay3.sha256) && [ "$(sha256sum < "$IMG1" | cut -c1-64)" = "$I1" ]; } > /dev/null 2>&1 || halt "the installed margay3 is not complete on cat5. Without it there is no way back"
  "$C/camset" check "$SET1" > "$OUT/margay3.txt" 2>&1 || { tail -3 "$OUT/margay3.txt"; halt "the set of margay3 on cat5 is damaged"; }
  echo "  ok  margay3 on cat5: image, modules and record, by content"; }
margay3_modules() { addr; "$C/camset" phone "$SET1" $A > "$OUT/phone-margay3.txt" 2>&1; }   # all files identical
# The finished margay4: which one, unchanged since its check, from the sources of this checkout
margay4_here() {
  local f; SET4=$(cat "$W4/margay4.set" 2>/dev/null) && [ -s "$SET4" ] || halt "no finished margay4. First: build-margay4"
  IMG4=$(cat "$W4/margay4.image"); I4=$(sha256sum < "$IMG4" | cut -c1-64); f=$("$D/check-recipe" source | sed -n 's/^RECIPE //p') || halt "the recipe in this checkout is not the accepted one"
  [ -n "$f" ] && [ "$f" = "$(cat "$W4/margay4.recipe")" ] || halt "margay4 was built from another recipe"
  (cd "$W4" && sha256sum --quiet -c margay4.sha256) || halt "margay4 has changed since its check"
  "$C/camset" check "$SET4" --baseline "$IMG1" "$I1" > "$OUT/margay4.txt" 2>&1 || { tail -4 "$OUT/margay4.txt"; halt "image, modules and margay3 do not fit together"; }
  echo "  ok  margay4 on cat5: ${IMG4##*/}, checked, same start program and firmware as margay3"; }
