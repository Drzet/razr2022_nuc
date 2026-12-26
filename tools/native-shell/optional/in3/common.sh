# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. Shared by build-in3, try-in3 and install-in3. Sourced.
# in2 is the installed desktop and the way back, known by its content only.
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); T=$(cd "$D/../.." && pwd); C=$(cd "$T/../oneli-camera" && pwd); SENS=$(cd "$T/../sensors" && pwd)
R2=7.3.0-rc6-dpdiag-iris3-cover3-camera3-in2-g6ae444199945-dirty; R3=${R2/-in2-/-in3-}
I2=b1cab736a82bcacae20668388f05f36004f1d69459e35047e662ade71408e7ef
M2=812e5cc9d9ad33d433d1a0508536623b66a04a49cc304108f4318e07a53c82e7
ID2=4812105d60569009c65396d63849172f3e34b27c094cbf9e14d3b69f4dd27238
W2=$HOME/oneli/in2/home/oneli/shell; IMG2=$W2/oneli-shell-b1cab736.img; SET2=$W2/camera-set-b1cab736.json
HOME3=$HOME/oneli/in3/home; W3=$HOME3/oneli/shell; K3=$HOME3/oneli/linux-ncm; OUT=$HOME/oneli/private/in3; mkdir -p -m 700 "$OUT"
A=root@172.16.42.1; TTY=${TTY:-/dev/tty}
halt() { echo "STOP: $1" >&2; exit 1; }
addr() { { sudo nmcli device set usb0 managed no || true; sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up; } </dev/null >/dev/null 2>&1 || true; }
P() { addr; ssh -o ConnectTimeout=5 -o ServerAliveInterval=15 -o ServerAliveCountMax=8 -o LogLevel=ERROR -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null $A "$@"; }
S() { P "$@" </dev/null; }     # P takes input, S does not
reach() { local i; for i in $(seq "$1"); do S true 2>/dev/null && return 0; sleep "${STEP:-3}"; done; return 1; }
runs() { [ "$(S 'uname -r' 2>/dev/null)" = "$1" ]; }
boot_id() { S 'cat /proc/sys/kernel/random/boot_id'; }
# Image, modules and record of in2 on cat5. Only read, never written
in2_here() {
  local h f; for f in "$IMG2:$I2" "$W2/modules-$R2.tar:$M2" "$W2/modules-$R2.id:$ID2"; do h=${f##*:}; f=${f%:*}
    [ -s "$f" ] && [ "$(sha256sum < "$f" | cut -c1-64)" = "$h" ] || halt "the installed in2 is not complete on cat5: $f. Without it there is no way back"; done
  [ -s "$SET2" ] || halt "the record of in2 is missing: $SET2"
  "$C/camset" check "$SET2" > "$OUT/in2.txt" 2>&1 || { tail -3 "$OUT/in2.txt"; halt "the set of in2 on cat5 is damaged"; }
  echo "  ok  in2 on cat5: image, modules and record, by content"; }
# image, sha256: is it in boot_a? Another content is "no". Not being able to read it is neither
# yes nor no and ends everything: seen on 25 December, the phone had only just started
flashed() {
  local o _; for _ in 1 2 3 4 5; do addr; o=$("$C/camset" installed "$1" "$2" $A 2>&1) && return 0
    ! grep -q 'not true or not possible: phone: boot_a holds this image' <<< "$o" || return 1; sleep "${STEP:-3}"; done
  tail -1 <<< "$o" >&2; halt "boot_a could not be read. It says nothing about its content. Check the cable, wait a minute after a start, then repeat"; }
in2_modules() { addr; "$C/camset" phone "$SET2" $A > "$OUT/phone-in2.txt" 2>&1; }   # all files identical
# The finished in3: which one, unchanged since its check, from the sources of this checkout
in3_here() {
  local f; SET3=$(cat "$W3/in3.set" 2>/dev/null) && [ -s "$SET3" ] || halt "no finished in3. First: build-in3"
  IMG3=$(cat "$W3/in3.image"); I3=$(sha256sum < "$IMG3" | cut -c1-64); f=$("$D/check-recipe" source | sed -n 's/^RECIPE //p') || halt "the recipe in this checkout is not the accepted one"
  [ -n "$f" ] && [ "$f" = "$(cat "$W3/in3.recipe")" ] || halt "in3 was built from another recipe"
  (cd "$W3" && sha256sum --quiet -c in3.sha256) || halt "in3 has changed since its check"
  "$C/camset" check "$SET3" --baseline "$IMG2" "$I2" > "$OUT/in3.txt" 2>&1 || { tail -4 "$OUT/in3.txt"; halt "image, modules and in2 do not fit together"; }
  echo "  ok  in3 on cat5: ${IMG3##*/}, checked, same start program and firmware as in2"; }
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
