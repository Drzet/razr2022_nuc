# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. Shared by build-margay1, try-margay1 and install-margay1. Sourced.
# in3 is the installed desktop and the way back, known by its content only.
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); T=$(cd "$D/../.." && pwd); C=$(cd "$T/../oneli-camera" && pwd); SENS=$(cd "$T/../sensors" && pwd)
R3=7.3.0-rc6-dpdiag-iris3-cover3-camera3-in3-g6ae444199945-dirty; R4=7.3.0-rc6-margay1
W3=$HOME/oneli/in3/home/oneli/shell; IMG3=$W3/oneli-shell-8ae30eaf.img; SET3=$W3/camera-set-8ae30eaf.json
RECIPE3=239be33031e2c1a54740d672e85bc9999ad65433abf4c1ca133975837f88114d
# The full hash of in3 is only on cat5, in the list that build-in3 wrote after its check
I3=$(sed -nE 's/^(8ae30eaf[0-9a-f]{56})  oneli-shell-8ae30eaf\.img$/\1/p' "$W3/in3.sha256" 2>/dev/null) || I3=
HOME4=$HOME/oneli/margay1/home; W4=$HOME4/oneli/shell; K4=$HOME4/oneli/linux-ncm; OUT=$HOME/oneli/private/margay1; mkdir -p -m 700 "$OUT"
A=root@172.16.42.1; TTY=${TTY:-/dev/tty}
halt() { echo "STOP: $1" >&2; exit 1; }
addr() { { sudo nmcli device set usb0 managed no || true; sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up; } </dev/null >/dev/null 2>&1 || true; }
P() { addr; ssh -o ConnectTimeout=5 -o ServerAliveInterval=15 -o ServerAliveCountMax=8 -o LogLevel=ERROR -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null $A "$@"; }
S() { P "$@" </dev/null; }     # P takes input, S does not
reach() { local i; for i in $(seq "$1"); do S true 2>/dev/null && return 0; sleep "${STEP:-3}"; done; return 1; }
runs() { [ "$(S 'uname -r' 2>/dev/null)" = "$1" ]; }
boot_id() { S 'cat /proc/sys/kernel/random/boot_id'; }
# Image, modules and record of in3 on cat5. Only read, never written
in3_here() {
  [ -n "$I3" ] && [ "$(cat "$W3/in3.recipe" 2>/dev/null)" = "$RECIPE3" ] || halt "cat5 has no record of the installed in3 (8ae30eaf). Without it there is no way back"
  for f in "modules-$R3.tar" "modules-$R3.id"; do grep -qF "  $f" "$W3/in3.sha256" || halt "in3's record does not name $f"; done
  (cd "$W3" && sha256sum --quiet -c in3.sha256) > /dev/null 2>&1 || halt "the installed in3 is not complete on cat5. Without it there is no way back"
  "$C/camset" check "$SET3" > "$OUT/in3.txt" 2>&1 || { tail -3 "$OUT/in3.txt"; halt "the set of in3 on cat5 is damaged"; }
  echo "  ok  in3 on cat5: image, modules and record, by content"; }
# image, sha256: is it in boot_a? Another content is "no". Not being able to read it is neither
# yes nor no and ends everything: seen on 25 December, the phone had only just started
flashed() {
  local o _; for _ in 1 2 3 4 5; do addr; o=$("$C/camset" installed "$1" "$2" $A 2>&1) && return 0
    ! grep -q 'not true or not possible: phone: boot_a holds this image' <<< "$o" || return 1; sleep "${STEP:-3}"; done
  tail -1 <<< "$o" >&2; halt "boot_a could not be read. It says nothing about its content. Check the cable, wait a minute after a start, then repeat"; }
in3_modules() { addr; "$C/camset" phone "$SET3" $A > "$OUT/phone-in3.txt" 2>&1; }   # all files identical
# The finished margay1: which one, unchanged since its check, from the sources of this checkout
margay1_here() {
  local f; SET4=$(cat "$W4/margay1.set" 2>/dev/null) && [ -s "$SET4" ] || halt "no finished margay1. First: build-margay1"
  IMG4=$(cat "$W4/margay1.image"); I4=$(sha256sum < "$IMG4" | cut -c1-64); f=$("$D/check-recipe" source | sed -n 's/^RECIPE //p') || halt "the recipe in this checkout is not the accepted one"
  [ -n "$f" ] && [ "$f" = "$(cat "$W4/margay1.recipe")" ] || halt "margay1 was built from another recipe"
  (cd "$W4" && sha256sum --quiet -c margay1.sha256) || halt "margay1 has changed since its check"
  "$C/camset" check "$SET4" --baseline "$IMG3" "$I3" > "$OUT/margay1.txt" 2>&1 || { tail -4 "$OUT/margay1.txt"; halt "image, modules and in3 do not fit together"; }
  echo "  ok  margay1 on cat5: ${IMG4##*/}, checked, same start program and firmware as in3"; }
FB=
fb() { # wait for the phone, and only the phone, in fastboot
  local _ n; n=$( { fastboot devices 2>/dev/null; sudo -n fastboot devices 2>/dev/null; } | grep -cw fastboot) || true
  [ "${1:-}" = now ] || [ "$n" = 0 ] || halt "a device is in fastboot on cat5 already. Unplug it first. Nothing was changed"
  echo; echo "Restart the phone now and hold Volume Down until fastboot shows. Unfolded, cable on cat5. Waiting up to 10 minutes."
  for _ in $(seq 300); do
    if fastboot devices 2>/dev/null | grep -qw fastboot; then FB=fastboot; return; fi
    if sudo -n fastboot devices 2>/dev/null | grep -qw fastboot; then FB="sudo fastboot"; return; fi
    sleep "${STEP:-2}"; done
  halt "no phone in fastboot, nothing was started or written"; }
settle() { S 'timeout 90 systemctl is-system-running --wait >/dev/null 2>&1; true'; }
login() { # wait for the owner, no key needed on cat5
  local i; for i in $(seq 400); do ! S "ps -o user= -C kwin_wayland | grep -qvw sddm" || { sleep "${SETTLE:-15}"; return 0; }
    [ "$i" != 1 ] || echo "Log in on the phone as usual. This goes on by itself."; sleep "${STEP:-3}"; done; halt "nobody logged in"; }
ask() { local a; read -rp "$1 " a < "$TTY"; echo "$1 $a" >> "$OUT/seen.txt"; grep -qiE '^y(es)?$' <<< "$a"; }
packs() { # both batteries below 40 C and above 25 %
  local m fc fp mc mp; m=$(S /usr/local/lib/oneli-packs/monitor-check) || { grep '!' <<< "$m" || true; halt "battery monitoring does not work"; }
  read -r fc fp mc < <(sed -nE 's/^flip ([0-9.]+) C .* ([0-9.]+) %, charger .* \| main ([0-9.]+) C .*/\1 \2 \3/p' <<< "$m") || halt "no battery reading"
  mp=$(S 'for d in /sys/class/power_supply/*/; do [ "$(cat $d/type)" = Battery ] && [ "$(cat $d/scope 2>/dev/null)" != Device ] && cat $d/capacity; done | sort -n | head -1')
  echo "      flip $fc C $fp %, main $mc C $mp %"
  awk -v a="$fc" -v b="$mc" -v c="$fp" -v d="$mp" 'BEGIN {exit !(a != "" && b != "" && c != "" && d != "" && a < 40 && b < 40 && c > 25 && d > 25)}' || halt "both batteries must be below 40 C and above 25 %. Nothing was changed"; }
