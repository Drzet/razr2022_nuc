# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. Shared by build-margay3, run-margay3 and install-margay3. Sourced. How to talk to the phone is margay1's
# common.sh, unchanged. Here: margay2 is the installed kernel and the way back, 1 in the names. margay1 is not needed.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../margay2" && pwd)/common.sh"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); W1=$W4; K1=$K4; R1=$R4; IMG1=$W1/oneli-shell-3492aa87.img; SET1=$W1/camera-set-3492aa87.json
I1=3492aa87c0fa3c44279c16e35cbf219a298717ff5b599fb39703f4ab58109a22; RECIPE1=099f4d26c0d507c5e12675d9e5473471ce227f90761a46c15295c54c4ad79ab0
R4=7.3.0-rc6-margay3; HOME4=$HOME/oneli/margay3/home; W4=$HOME4/oneli/shell; K4=$HOME4/oneli/linux-ncm; OUT=$HOME/oneli/private/margay3; mkdir -p -m 700 "$OUT"
Y=/run/oneli-sound; unset -f margay1_here margay1_modules
late() { P 'cat > /run/late-start' < "$D/../margay2/late-start" && S "sh /run/late-start $*"; }
checks_send() { sed 's/rc6-margay2/rc6-margay3/' "$D/../margay2/checks" | P 'rm -rf /run/margay3; mkdir -m 700 /run/margay3 && cat > /run/margay3/checks'; }
sound_send() { tar -C "$SND" -cf - phone Motorola-oneli-tplg.bin ucm2 | P "rm -rf $Y; mkdir -m 755 $Y && tar -C $Y --no-same-owner -xf - && chmod -R a+rX $Y"; }
# "awake" is the makeshift for margay2: its amplifiers do not survive a pause. margay3 has to do without it
awake() { sound_send && S "sh $Y/phone awake $1" > /dev/null; }
# card, amplifiers, desktop. Then the amplifiers' own chip IDs, at once and after the bus has slept: that failed on margay2
sound_state() {
  ! S 'test -e /etc/modprobe.d/oneli-sound-awake.conf' || { echo "      NOT: the bus is kept awake by the makeshift, that would hide the fault"; return 1; }
  sound_send && S "sh $Y/phone state && sh $Y/phone amps && sh $Y/phone amps paused" > "$OUT/sound-state.txt" 2>&1 && ! grep -q 'kept awake' "$OUT/sound-state.txt" && echo "  ok  sound: card, desktop devices, both amplifiers answer, also after a pause" && return 0
  grep -vE 'pw_rtkit|mod\.rt' "$OUT/sound-state.txt" | sed 's/^/      /'; return 1; }
screen_state() { [ "$(S 'cat /sys/module/panel_oneli_inner/parameters/dsc_table')" = 3 ] && echo "  ok  inner screen: its own compression ranges"; }
# Image, modules and record of margay2 on cat5, by content. Only read, never written
margay2_here() {
  [ "$(cat "$W1/margay2.recipe" 2>/dev/null)" = "$RECIPE1" ] || halt "cat5 has no record of the installed margay2 (3492aa87). Without it there is no way back"
  for f in "${IMG1##*/}" "modules-$R1.tar" "modules-$R1.id"; do grep -qF "  $f" "$W1/margay2.sha256" || halt "margay2's record does not name $f"; done
  { (cd "$W1" && sha256sum --quiet -c margay2.sha256) && [ "$(sha256sum < "$IMG1" | cut -c1-64)" = "$I1" ]; } > /dev/null 2>&1 || halt "the installed margay2 is not complete on cat5. Without it there is no way back"
  "$C/camset" check "$SET1" > "$OUT/margay2.txt" 2>&1 || { tail -3 "$OUT/margay2.txt"; halt "the set of margay2 on cat5 is damaged"; }
  echo "  ok  margay2 on cat5: image, modules and record, by content"; }
margay2_modules() { addr; "$C/camset" phone "$SET1" $A > "$OUT/phone-margay2.txt" 2>&1; }   # all files identical
# The finished margay3: which one, unchanged since its check, from the sources of this checkout
margay3_here() {
  local f; SET4=$(cat "$W4/margay3.set" 2>/dev/null) && [ -s "$SET4" ] || halt "no finished margay3. First: build-margay3"
  IMG4=$(cat "$W4/margay3.image"); I4=$(sha256sum < "$IMG4" | cut -c1-64); f=$("$D/check-recipe" source | sed -n 's/^RECIPE //p') || halt "the recipe in this checkout is not the accepted one"
  [ -n "$f" ] && [ "$f" = "$(cat "$W4/margay3.recipe")" ] || halt "margay3 was built from another recipe"
  (cd "$W4" && sha256sum --quiet -c margay3.sha256) || halt "margay3 has changed since its check"
  "$C/camset" check "$SET4" --baseline "$IMG1" "$I1" > "$OUT/margay3.txt" 2>&1 || { tail -4 "$OUT/margay3.txt"; halt "image, modules and margay2 do not fit together"; }
  echo "  ok  margay3 on cat5: ${IMG4##*/}, checked, same start program and firmware as margay2"; }
