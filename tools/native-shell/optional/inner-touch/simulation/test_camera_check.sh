#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# camera-check against a stand-in phone: order, refusals, clean-up after a failure.
set -uo pipefail
here=$(cd "$(dirname "$0")/../../../../.." && pwd); t=$(mktemp -d); bad=0; export HOME=$t/home F=$t/f
mkdir -p "$t/bin" "$t/r/tools/native-shell/optional" "$t/r/tools/native-shell/iris"; cp -r "$here/tools/oneli-camera" "$t/r/tools/"
cp -r "$here"/tools/native-shell/optional/{inner-touch,inner-display} "$t/r/tools/native-shell/optional/"; X=$t/r/tools/native-shell/optional/inner-touch
echo 'print("live")' > "$t/r/tools/native-shell/iris/check.py"; R3=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; export R4=${R3/iris3-cover3/iris3-cover3-camera3-in1}
W=$HOME/oneli/shell; W2=$HOME/oneli/intouch/home/oneli/shell; mkdir -p "$W" "$W2" "$HOME/oneli/private"
echo c3 > "$W/oneli-shell-c3.img"; echo m > "$W/modules-$R3.tar"; echo i > "$W/modules-$R3.id"; echo oneli-shell-c3.img > "$W/iris3-cover3.image"; (cd "$W"; sha256sum oneli-shell-c3.img modules-* > iris3-cover3.sha256)
s=$(sha256sum "$W/oneli-shell-c3.img" | cut -c1-8); B=$HOME/oneli/private/iris/rollback-$s; mkdir -p "$B"; cp "$W"/*.img "$W"/modules* "$B/"
echo new > "$W2/new.img"; (cd "$W2"; sha256sum new.img > iris3-cover3-camera3-in1.sha256); touch "$HOME/oneli/private/iris3-cover3-camera3-in1-frozen-x.tar.gz"
L=$HOME/oneli/camera/libcam-be391b18; mkdir -p "$L/debs"; echo zip > "$L/a.zip"; echo ok > "$L/ok"; echo d > "$L/debs/d"; (cd "$L/debs"; sha256sum d > SHA256SUMS)
sed -i "s/^  Z=be391b.*L=/  Z=$(sha256sum "$L/a.zip" | cut -c1-64); L=/;s/libcam-\${Z:0:8}/libcam-be391b18/" "$X/camera-check"
cat > "$t/r/tools/oneli-camera/camset" <<'P'
#!/bin/bash
[ ! -e $F/camset-$1 ] || exit 1; case $1 in record) echo "SET /x.json";; phone) echo "  ok  running kernel is this candidate";; esac
P
cat > "$t/bin/ssh" <<'P'
#!/bin/bash
a="$*"; a="${a#*root@172.16.42.1 }"; V=/var/lib/oneli-camera; echo "$a" | head -1 | cut -c1-90 >> $F/calls
case "$a" in true) ;; "uname -r") echo $R4;; "cat /proc/sys/kernel/random/boot_id") cat $F/boot;; "ps -o"*) [ ! -e $F/nologin ];;
 "test -f $V/state") [ -e $F/state ];; "test ! -e $V") [ ! -e $F/state ];; *"setup save") touch $F/state; echo saved;;
 *"setup tools"*) [ ! -e $F/nonet ] || { echo "cannot fetch"; exit 1; }; touch $F/pkg;; "udevadm control"*) echo x >> $F/applied;;
 *"trial desktop") [ ! -e $F/fail ] || { echo "STOP: failed: idle"; exit 1; }; echo "DONE: trial desktop";;
 case*rollback*) if [ -e $F/differs ]; then echo "< a"; echo "The trial's own changes are undone."; exit 1; fi; echo PASS;; *"setup finish"*) echo "$a" >> $F/fin; rm -f $F/state $F/pkg;;
 "python3 - --live") cat > /dev/null;; esac
P
printf '#!/bin/bash\n:\n' | tee "$t/bin/sudo" "$t/bin/scp" > /dev/null; chmod +x "$t"/bin/* "$t/r/tools/oneli-camera/camset"; echo > "$t/tty"
new() { rm -rf "$F" "$HOME/oneli/private/iris3-cover3-camera3-in1"; mkdir "$F"; echo b1 > "$F/boot"; }
try() { local want=$1 text=$2 name=$3 out rc; shift 3; out=$(PATH="$t/bin:$PATH" TTY=$t/tty timeout 60 bash "$X/camera-check" "$@" 2>&1); rc=$?
  if [ $((rc != 0)) = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name"; else bad=1; printf 'WRONG %s (status %s)\n%s\n' "$name" $rc "$(tail -8 <<< "$out")"; fi; }
gone() { [ ! -e "$F/state" ] && [ ! -e "$F/pkg" ] || { bad=1; echo "WRONG: software left ($1)"; }; }
new; try 0 "RESULT: PASS" "whole way"; [ -e "$F/pkg" ] || bad=1; [ "$(wc -l < "$F/applied")" = 1 ] || bad=1; try 0 "already in this start" "again"; try 0 "removed, packages" "back" back; gone back; try 0 "none on the phone" "back again" back
new; touch "$F/fail"; try 1 "camera check failed" "failed check cleans up"; gone fail; [ ! -e "$HOME/oneli/private/iris3-cover3-camera3-in1/camera/check.pass" ] || bad=1
new; touch "$F/nonet"; try 1 "guest Wi-Fi" "no internet cleans up"; gone net
new; touch "$F/state"; try 0 "RESULT: PASS" "unfinished attempt before"
new; touch "$F/nologin"; try 1 "log in" "not logged in"; for x in record phone installed; do new; touch "$F/camset-$x"; try 1 "STOP" "wrong set: $x"; gone $x; done
new; touch "$F/state" "$F/differs"; try 0 "something else changed" "other changes since" back; grep -q accept "$F/fin" || bad=1; gone differs
echo x >> "$W2/new.img"; new; try 1 "not the one that was tested" "image damaged"; ! grep -q 'setup' "$F/calls" || bad=1
[ $bad = 0 ] && echo "ALL AS EXPECTED"; exit $bad
