#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# The session script against a simulated phone: ssh, fastboot and camset are fakes.
# Checks the gates and the texts, not the phone tools behind them.
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; bad=0
export HOME=$t/home F=$t/f TTY=$t/tty; W=$HOME/oneli/shell; OUT=$HOME/oneli/private/camera-touch2; mkdir -p "$W" "$F" "$t/bin"
R3=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; R5=${R3/iris3-cover3/iris3-cover3-camera3-touch2}
# a copy of the tree with a fake camset
mkdir -p "$t/r/tools"; cp -r "$here/../../../oneli-camera" "$t/r/tools/"; mkdir -p "$t/r/tools/native-shell/optional" "$t/r/tools/native-shell/iris"
cp -r "$here" "$here/../cover-touch" "$t/r/tools/native-shell/optional/"; echo 'print("live")' > "$t/r/tools/native-shell/iris/check.py"
printf '#!/bin/bash\necho "camset $1" >> %s/calls\n[ ! -e %s/camset-$1 ]\n' "$F" "$F" > "$t/r/tools/oneli-camera/camset"
echo "$W/oneli-shell-aaaa.img" > "$W/iris3-cover3.image"; echo "$(printf 'a%.0s' {1..64})  oneli-shell-aaaa.img" > "$W/iris3-cover3.sha256"
echo '{"image": "oneli-shell-bbbb.img"}' > "$W/set.json"; echo "$W/set.json" > "$W/camera-touch2.set"
cat > "$t/bin/ssh" <<'P'
#!/bin/bash
a="$*"; a="${a#*root@172.16.42.1 }"; L=/var/lib/oneli-camera
[[ $a == "cat > "* ]] && { cat > /dev/null; exit 0; }
case "$a" in
 true) ;;
 "uname -r") cat $F/release;;
 "cat /proc/sys/kernel/random/boot_id") cat $F/boot;;
 "systemctl reboot") echo 7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty > $F/release; echo boot-3 > $F/boot;;
 *"test -f $L/health && test -f $L/used"*) [ -e $F/health ] && [ -e $F/used ];;
 *"health save"*) touch $F/health $F/state;;
 "cat $L/health") printf 'display DSI-1 connected\nnetwork wlp1s0 up\nsupply BOB 3320000\n';;
 "test -f $L/health") [ -e $F/health ];;
 "touch $L/used") touch $F/used;;
 *"/proc/modules"*) [ -e $F/loaded ];;
 "journalctl -k"*) echo "[ 1.0] Linux"; cat $F/klog;;
 *touch-desktop*|*touch-burst*) echo tapped; [ ! -e $F/fewtaps ];;
 "cat /var/log/oneli-touch/record.log") echo x;;
 *"touch-record result"*) cat $F/result; grep -q PASS $F/result;;
 *"trial raw"*) echo "$a" >> $F/calls; cat > /dev/null < /dev/null; echo "DONE: trial"; [ ! -e $F/trialfail ];;
 tar*) mkdir -p $F/x/results; echo pic > $F/x/results/main-picture.png; tar -C $F/x -cf - results;;
 "cat /tmp/oneli-camera-report.txt") echo report;;
 "test -f $L/state") [ -e $F/state ];;
 "test ! -d $L/results") false;;
 *"health check"*) cat $F/health-check; grep -q "as recorded" $F/health-check;;
 *"setup rollback"*) cat $F/etc; ! grep -q undone $F/etc;;
 *"setup finish"*) echo "$a" >> $F/calls; rm -f $F/state $F/health $F/used;;
 "python3 - --live") cat > /dev/null; echo live;;
esac
P
printf '#!/bin/bash\n[ "$1" = devices ] && echo "x fastboot" || { echo %s > %s/release; echo boot-2 > %s/boot; }\n' "$R5" "$F" "$F" > "$t/bin/fastboot"
printf '#!/bin/bash\n:\n' | tee "$t/bin/sudo" "$t/bin/scp" "$t/bin/sleep" > /dev/null; chmod +x "$t"/bin/* "$t/r/tools/oneli-camera/camset"
new() { rm -rf "$F" "$OUT"; mkdir -p "$F"; echo $R3 > "$F/release"; echo boot-1 > "$F/boot"; : > "$F/klog"; : > "$F/calls"; echo y > "$TTY"; echo "RESULT: PASS" > "$F/result"; echo "health: as recorded" > "$F/health-check"; echo "PASS: as recorded" > "$F/etc"; }
s() { PATH="$t/bin:$PATH" bash "$t/r/tools/native-shell/optional/camera-touch/session" "$@" 2>&1; }
try() { local want=$1 text=$2 name=$3 out rc; shift 3; out=$(s "$@"); rc=$?
  if [ $((rc != 0)) = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name: $(grep -m1 -- "$text" <<< "$out" | cut -c1-140)"; else bad=1; printf 'WRONG %s (status %s)\n%s\n' "$name" $rc "$(tail -12 <<< "$out")"; fi; }
upto() { local x; for x in "$@"; do s "$x" > /dev/null || { echo "WRONG: setup step $x"; bad=1; }; done; }
new; for x in "prepare prepared" "boot running.from.RAM" "touch phone.is.recording" "result touch.PASS" "camera camera.test.finished" "back back.as.recorded"; do try 0 "RESULT: .*${x#* }" "whole session, ${x% *}" "${x% *}"; done
grep -q "ONELI_CAMERAS='main ultrawide'" "$F/calls" || { echo "WRONG: camera list"; bad=1; }; grep -q "camset unpush" "$F/calls" || { echo "WRONG: modules left"; bad=1; }
[ -s "$OUT/results/main-picture.png" ] && [ -s "$OUT/kernel-camera.log" ] && [ -s "$OUT/health-before.txt" ] || { echo "WRONG: files not kept"; bad=1; }
new; upto prepare boot; try 1 "no touch PASS in this boot" "camera without a touch test" camera
touch "$F/fewtaps"; try 1 "" "too few taps" touch; rm "$F/fewtaps"
echo "[ 90.1] gpi a00000: not enough space in ring" > "$F/klog"; try 1 "bus or cover fault" "I2C ring fault while tapping" touch
: > "$F/klog"; upto touch; echo "[ 700.1] enc35 frame done timeout" > "$F/klog"; try 1 "so no cameras" "cover timeout that the recorder missed" result; try 1 "no touch PASS" "no camera after it" camera
: > "$F/klog"; printf 'RESULT: no fault so far, still open:\n  dock\n' > "$F/result"; try 1 "do the open part" "second dock tap missing" result; try 1 "no touch PASS" "no camera after it" camera
echo "RESULT: FAULT" > "$F/result"; try 1 "Paste the output, then: session back" "recorder says fault" result
echo "RESULT: PASS" > "$F/result"; echo n > "$TTY"; try 1 "no touch PASS" "owner saw a wrong picture" result; try 1 "no touch PASS" "no camera after it" camera
echo y > "$TTY"; upto result; echo boot-9 > "$F/boot"; try 1 "no touch PASS in this boot" "restart after the touch PASS" camera
echo boot-2 > "$F/boot"; touch "$F/trialfail"; try 1 "ended early" "camera test stops" camera; [ -s "$OUT/results/main-picture.png" ] || { echo "WRONG: results lost"; bad=1; }
new; upto prepare boot; touch "$F/loaded"; echo $R3 > "$F/release"; try 1 "drivers loaded by themselves" "camera driver loaded at the start" boot
new; upto prepare boot; echo $R3 > "$F/release"; try 1 "already ran on this record" "prepare again without going back" prepare
new; upto prepare boot touch result camera; printf 'REGRESSION\n6c5\n< network wlp1s0 up\n---\n> network wlp1s0 down\n' > "$F/health-check"
try 1 "only the network differs" "Wi-Fi down after the way back" back; try 0 "ACCEPTED DIFFERENCES: network" "accepted by the owner" back accept
new; upto prepare boot touch result camera; printf 'REGRESSION\n< network wlp1s0 up\n> network wlp1s0 down\n< display DSI-1 connected\n' > "$F/health-check"; try 1 "Nothing was cleaned up" "cover lost cannot be accepted" back accept
echo "health: as recorded" > "$F/health-check"; echo "The trial's own changes are undone. The differences" > "$F/etc"; try 1 "something else changed" "other file changed" back
try 0 "ACCEPTED DIFFERENCES: system-files" "other file accepted" back accept; grep -q "finish --accept" "$F/calls" || { echo "WRONG: finish without --accept"; bad=1; }
new; touch "$F/camset-installed"; try 1 "boot_a is not" "boot_a changed" prepare
[ $bad = 0 ] && echo "ALL SESSION CASES AS EXPECTED"; exit $bad
