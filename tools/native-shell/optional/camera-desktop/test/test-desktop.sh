#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# The installer against a simulated phone: ssh, fastboot and camset are fakes. A
# flash and a restart change what the phone runs. Checks order, refusals and way back.
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; bad=0
export HOME=$t/home F=$t/f; W=$HOME/oneli/shell; OUT=$HOME/oneli/private/camera-desktop; mkdir -p "$W" "$F" "$t/bin"
export R3=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; export R6=${R3/iris3-cover3/iris3-cover3-camera3-touch4}
mkdir -p "$t/r/tools/native-shell/optional" "$t/r/tools/native-shell/iris"; cp -r "$here/../../../oneli-camera" "$t/r/tools/"; cp -r "$here" "$t/r/tools/native-shell/optional/"
echo 'print("live")' > "$t/r/tools/native-shell/iris/check.py"
cat > "$t/r/tools/oneli-camera/camset" <<'P'
#!/bin/bash
echo "camset $1" >> $F/calls; [ ! -e $F/camset-$1 ] || exit 1
case $1 in installed) cmp -s "$2" $F/boot_a;; push) touch $F/modules;; unpush) rm -f $F/modules;; phone) [ -e $F/modules ];; esac
P
echo cover3 > "$W/oneli-shell-c3.img"; S3=$(sha256sum "$W/oneli-shell-c3.img" | cut -c1-64); echo "$W/oneli-shell-c3.img" > "$W/iris3-cover3.image"; echo "$S3  oneli-shell-c3.img" > "$W/iris3-cover3.sha256"
B=$HOME/oneli/private/iris/rollback-${S3:0:8}; mkdir -p "$B"; cp "$W/oneli-shell-c3.img" "$B/"; (cd "$B"; sha256sum oneli-shell-c3.img > SHA256SUMS)
echo new > "$W/oneli-shell-new.img"; echo m > "$W/m.tar"; S6=$(sha256sum "$W/oneli-shell-new.img" | cut -c1-64)
echo "{\"image\": \"oneli-shell-new.img\", \"image_sha256\": \"$S6\", \"modules\": \"m.tar\", \"camera_commit\": \"abc\"}" > "$W/set.json"; echo "$W/set.json" > "$W/camera-touch4.set"
mkdir -p "$HOME/oneli/camera/libcam-be391b18/debs"; echo ok > "$HOME/oneli/camera/libcam-be391b18/ok"
cat > "$t/bin/ssh" <<'P'
#!/bin/bash
a="$*"; a="${a#*root@172.16.42.1 }"; L=/var/lib/oneli-camera; [ ! -e $F/dead ] || exit 255
restart() { if cmp -s $F/boot_a $HOME/oneli/shell/oneli-shell-new.img; then echo $R6; else echo $R3; fi > $F/release; echo "boot-$RANDOM$RANDOM" > $F/boot; }
case "$a" in
 "uname -r") cat $F/release;; "cat /proc/sys/kernel/random/boot_id") cat $F/boot;; "systemctl reboot") restart;;
 "df "*) echo 5000;; "test -f $L/used") [ -e $F/used ];; "touch $L/used") touch $F/used;;
 "test -f $L/state || "*) touch $F/state;; *"health save") touch $F/health; cat $F/record;;
 *"setup tools"*) echo "$a" >> $F/calls; [ ! -e $F/nopkg ] && touch $F/pkg;;
 *"softdep qcom_camss"*) [ -e $F/pkg ];; *cyttsp5*) true;; "journalctl"*) echo log;;
 *"trial desktop"*) echo "$a" >> $F/calls; [ ! -e $F/checkfail ] || { echo "STOP: failed: idle"; exit 1; }; echo "DONE: trial desktop";;
 "test -d /lib/modules/"*) [ ! -e $F/nomods ];;
 *"health check") cat $F/health-check; grep -q "as recorded" $F/health-check;;
 *" _present"|*" _idle") [ ! -e $F/latefail ];; *monitor-check) true;;
 "test -f $L/state") [ -e $F/state ];; "test -f $L/health") [ -e $F/health ];;
 *"setup rollback") cat $F/etc; ! grep -q undone $F/etc;; *"setup finish"*) echo "$a" >> $F/calls; rm -f $F/state $F/health $F/used $F/pkg;;
 "python3 - --live") cat > /dev/null; echo live;;
esac
P
cat > "$t/bin/fastboot" <<'P'
#!/bin/bash
[ "$1" = devices ] || echo "fastboot $1 ${2##*/} ${3##*/}" >> $F/calls
case $1 in devices) echo "x fastboot";; boot) echo $R6 > $F/release; echo "boot-$RANDOM$RANDOM" > $F/boot;;
 flash) [ ! -e $F/flashfail ] || exit 1; cp "$3" $F/boot_a;;
 reboot) rm -f $F/dead; if cmp -s $F/boot_a $HOME/oneli/shell/oneli-shell-new.img; then [ ! -e $F/newdead ] || touch $F/dead; echo $R6; else echo $R3; fi > $F/release; echo "boot-$RANDOM$RANDOM" > $F/boot;; esac
P
printf '#!/bin/bash\n:\n' | tee "$t/bin/sudo" "$t/bin/scp" "$t/bin/sleep" > /dev/null; chmod +x "$t"/bin/* "$t/r/tools/oneli-camera/camset"
new() { rm -rf "$F" "$OUT" "$W"/installed.*; mkdir -p "$F"; cp "$W/oneli-shell-c3.img" "$F/boot_a"; echo $R3 > "$F/release"; echo boot-1 > "$F/boot"; : > "$F/calls"; printf 'display DSI-1 connected\nnetwork wlp1s0 up\nsupply BOB 3320000\n' > "$F/record"; echo "health: as recorded" > "$F/health-check"; echo "PASS: as recorded" > "$F/etc"; }
s() { PATH="$t/bin:$PATH" timeout 60 bash "$t/r/tools/native-shell/optional/camera-desktop/desktop" "$@" 2>&1; }
try() { local want=$1 text=$2 name=$3 out rc; shift 3; out=$(s "$@"); rc=$?
  if [ $((rc != 0)) = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name: $(grep -m1 -- "$text" <<< "$out" | cut -c1-150)"; else bad=1; printf 'WRONG %s (status %s)\n%s\n' "$name" $rc "$(tail -12 <<< "$out")"; fi; }
upto() { local x; for x in "$@"; do s "$x" > /dev/null || { echo "WRONG: setup step $x"; bad=1; }; done; }
holds() { cmp -s "$F/boot_a" "$W/oneli-shell-$1.img" && [ "$(cat "$F/release")" = "$2" ] || { echo "WRONG: not $1 in boot_a or not running: $(cat "$F/release")"; bad=1; }; }
clean() { [ ! -e "$F/state" ] && [ ! -e "$F/pkg" ] && [ ! -e "$F/modules" ] || { echo "WRONG: something was left"; bad=1; }; }
new; for x in "prepare still.installed" "boot runs.from.RAM" "check may.be.installed"; do try 0 "RESULT: .*${x#* }" "whole way, ${x% *}" "${x% *}"; done; holds c3 $R6; ! grep -q "fastboot flash" "$F/calls" || { echo "WRONG: flashed before keep"; bad=1; }
try 0 "RESULT: installed" "whole way, keep" keep; holds new $R6; grep -q "$S6" "$W/installed.sha256" || { echo "WRONG: baseline not recorded"; bad=1; }
[ "$(grep "fastboot flash" "$F/calls")" = "fastboot flash boot_a oneli-shell-new.img" ] || { echo "WRONG: flash calls"; bad=1; }
try 0 "installed: the new system" "status after it" status; try 1 "boot_a is not iris3-cover3" "check again when installed" check; try 1 "does not run iris3-cover3" "prepare on the new system" prepare
try 0 "RESULT: iris3-cover3 is back" "back after the installation" back; holds c3 $R3; clean; [ ! -e "$W/installed.image" ] || { echo "WRONG: baseline kept"; bad=1; }; try 0 "installed: iris3-cover3" "status after going back" status
new; upto prepare boot check; try 0 "RESULT: iris3-cover3 is back" "back without installing" back; ! grep -q "fastboot flash" "$F/calls" || { echo "WRONG: flash without need"; bad=1; }; holds c3 $R3; clean
new; upto prepare; try 0 "RESULT: iris3-cover3 is back" "back right after prepare" back; clean
new; upto prepare boot; try 1 "no PASS in this boot" "keep without check" keep; holds c3 $R6
touch "$F/checkfail"; try 1 "not good enough to install" "check fails" check; try 1 "no PASS in this boot" "keep after a failed check" keep; rm "$F/checkfail"
upto check; echo other > "$F/boot"; try 1 "no PASS in this boot" "keep after a restart since the check" keep; holds c3 $R6
new; upto prepare boot check; touch "$F/nomods"; try 1 "no way back" "cover3 modules missing on the phone" keep; holds c3 $R6
new; upto prepare boot check; touch "$F/flashfail"; try 1 "flash failed" "flash fails" keep; holds c3 $R6
new; upto prepare boot check; touch "$F/newdead"; try 1 "does not come back" "installed system does not start" keep; try 0 "RESULT: iris3-cover3 is back" "back from fastboot then" back; holds c3 $R3; clean
new; upto prepare boot check; touch "$F/latefail"; try 1 "cameras are not as in the test" "cameras missing after the installation" keep; rm "$F/latefail"; try 0 "RESULT: iris3-cover3 is back" "back then" back; holds c3 $R3
new; upto prepare boot check keep; echo "The trial's own changes are undone. The differences" > "$F/etc"; try 1 "your own updates" "back later, owner changed the system" back; try 0 "ACCEPTED DIFFERENCES: system-files" "accepted" back accept; holds c3 $R3; clean
new; touch "$F/nopkg"; try 1 "software was not installed" "packages fail" prepare; try 1 "run desktop prepare first" "boot after it" boot
new; sed -i 's/up$/down/' "$F/record"; try 1 "Wi-Fi is not up" "Wi-Fi down at the record" prepare; sed -i 's/down$/up/' "$F/record"; try 0 "RESULT: prepared" "prepare again" prepare
new; echo other > "$F/boot_a"; try 1 "boot_a is not iris3-cover3" "another image is installed" prepare
new; upto prepare boot; touch "$F/camset-check"; upto check; try 1 "set has changed" "image changed after the check" keep; holds c3 $R6
new; echo z >> "$B/oneli-shell-c3.img"; try 1 "Nothing is done without a way back" "copy of cover3 damaged" prepare
[ $bad = 0 ] && echo "ALL INSTALLER CASES AS EXPECTED"; exit $bad
