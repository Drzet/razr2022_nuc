#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# desktop-install and phone-parts against a stand-in phone: order, refusals, failed flash,
# a system that does not start, way back. A flash and a restart change what the phone runs.
set -uo pipefail
here=$(cd "$(dirname "$0")/../../../../.." && pwd); t=$(mktemp -d); bad=0; export HOME=$t/home F=$t/f STEP=0 FIRST=0 SETTLE=0 TTY=$t/tty
wrong() { bad=1; echo "WRONG: $*"; }
mkdir -p "$t/bin" "$t/r/tools/native-shell/optional" "$t/r/tools/native-shell/iris"; cp -r "$here/tools/oneli-camera" "$here/tools/fingerprint" "$t/r/tools/"; cp -r "$here"/tools/native-shell/optional/{inner-touch,inner-display} "$t/r/tools/native-shell/optional/"
X=$t/r/tools/native-shell/optional/inner-touch; echo 'print("live")' > "$t/r/tools/native-shell/iris/check.py"; git -C "$t/r" init -q; git -C "$t/r" -c user.name=t -c user.email=t@t commit -q --allow-empty -m t
export R3=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; export R4=${R3/iris3-cover3/iris3-cover3-camera3-in1}; NAME=iris3-cover3-camera3-in1
W=$HOME/oneli/shell; W2=$HOME/oneli/intouch/home/oneli/shell; OUT=$HOME/oneli/private/$NAME; mkdir -p "$W" "$W2" "$OUT/camera"
echo c3 > "$W/c3.img"; mkdir "$t/m"; echo k > "$t/m/a.ko"; tar -C "$t/m" -cf "$W/modules-$R3.tar" a.ko; echo id3 > "$W/modules-$R3.id"; echo c3.img > "$W/iris3-cover3.image"; (cd "$W"; sha256sum c3.img modules-* > iris3-cover3.sha256)
S3=$(sha256sum "$W/c3.img" | cut -c1-8); B=$HOME/oneli/private/iris/rollback-$S3; mkdir -p "$B"; cp "$W"/c3.img "$W"/modules* "$B/"
echo new > "$W2/new.img"; echo x > "$W2/modules-$R4.tar"; (cd "$W2"; sha256sum new.img modules-* > $NAME.sha256); echo "$W2/new.img" > "$W2/$NAME.image"
echo "{\"image_sha256\": \"$(sha256sum "$W2/new.img" | cut -c1-64)\"}" > "$W2/set.json"; echo "SET $W2/set.json" > "$OUT/camera/set.txt"
cat > "$X/try-inner-touch" <<'P'
#!/bin/bash
echo "try $1" >> $F/calls; [ ! -e $F/try-$1 ] || exit 1; [ $1 != back ] || { echo $R3 > $F/release; }
P
cat > "$t/r/tools/oneli-camera/camset" <<'P'
#!/bin/bash
[ ! -e $F/camset-$1 ] || exit 1; case $1 in installed) cmp -s "$2" $F/boot_a;; esac
P
cat > "$t/bin/ssh" <<'P'
#!/bin/bash
a="$*"; a="${a#*root@172.16.42.1 }"; [ ! -e $F/dead ] || exit 255
case "$a" in *fp-setup*) cat > /dev/null; echo "fp remove" >> $F/calls; [ ! -e $F/fpstuck ];; "ps -o user="*) [ ! -e $F/nologin ];; "uname -r") cat $F/release;; "cat > "*|"python3 - --live") cat > /dev/null;; "cat /lib/modules/$R3/.oneli-build") [ -e $F/nomods ] || echo id3;; "find /lib/modules/"*) echo 1;;
 *"phone-parts "*) echo "parts ${a##* }" >> $F/calls; [ ! -e $F/parts-${a##* } ];; *monitor-check) [ ! -e $F/nomon ];; *isScriptLoaded*) echo "b true";; *"_present"*) [ ! -e $F/nocam ];; *"health check") if [ -e $F/differs ]; then cat $F/differs; exit 1; fi;; "dpkg-query"*) echo "package p 1";; *"touch-check state"*) cat >/dev/null;; "journalctl"*) echo "inner panel start 1: status 0x9c at attempt 1";; esac
P
cat > "$t/bin/fastboot" <<'P'
#!/bin/bash
case $1 in devices) echo "x fastboot";; flash) echo "flash $2 ${3##*/}" >> $F/calls; [ ! -e $F/flashfail ] || exit 1; cp "$3" $F/boot_a;;
 reboot) rm -f $F/dead; if grep -q new $F/boot_a; then echo $R4 > $F/release; [ ! -e $F/newdead ] || touch $F/dead; else echo $R3 > $F/release; fi;; esac
P
printf '#!/bin/bash\n:\n' > "$t/bin/sudo"; chmod +x "$t"/bin/* "$t/r/tools/oneli-camera/camset"
new() { rm -rf "$F" "$W"/installed.*; mkdir "$F"; cp "$W/c3.img" "$F/boot_a"; echo "$R4" > "$F/release"; : > "$F/calls"; echo b > "$OUT/camera/check.pass"; echo yes > "$TTY"; }
try() { local want=$1 text=$2 name=$3 out rc; shift 3; out=$(PATH="$t/bin:$PATH" timeout 60 bash "$X/desktop-install" "$@" 2>&1); rc=$?
  if [ $((rc != 0)) = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name"; else wrong "$name (status $rc)"; tail -9 <<< "$out"; fi; }
is() { grep -q "$1" "$F/boot_a" && [ "$(cat "$F/release")" = "$2" ] || wrong "phone has $(cat "$F/boot_a"), runs $(cat "$F/release")"; }
dry() { ! grep -q '^flash' "$F/calls" || wrong "flashed: $1"; }
new; try 0 "RESULT: PASS, ready" "check" check; dry check; ! grep -q "parts add" "$F/calls" || wrong "check changed the phone"
new; try 0 "RESULT: installed" "install" go; is new "$R4"; [ -s "$W/installed.sha256" ] || wrong "no baseline"; [ "$(grep -c ^flash "$F/calls")" = 1 ] && grep -q "flash boot_a new.img" "$F/calls" || wrong "flash calls"; try 0 "installed: the new desktop" "status" status
try 1 "boot_a is not iris3-cover3" "install twice" go; try 0 "RESULT: iris3-cover3 is back" "back from installed" back; is c3 "$R3"; grep -q "parts remove" "$F/calls" && [ ! -e "$W/installed.image" ] || wrong "left over"; try 0 "installed: iris3-cover3" "status after" status
new; try 0 "RESULT: iris3-cover3 is back" "back without installing" back; dry back; echo no > "$TTY"; new; echo no > "$TTY"; try 1 "not installed, nothing" "owner says no" go; dry no
for x in camset-check camset-phone nomods parts-state nomon try-freeze parts-add; do new; touch "$F/$x"; try 1 "STOP" "refused: $x" go; dry $x; done
new; rm "$OUT/camera/check.pass"; try 1 "camera check has not passed" "no camera check" go; dry camera
new; touch "$F/flashfail"; try 1 "flash failed" "flash fails" go; is c3 "$R4"; rm "$F/flashfail"
new; touch "$F/newdead"; try 1 "does not come back" "does not start" go; try 0 "RESULT: iris3-cover3 is back" "back from a dead system" back; is c3 "$R3"
new; touch "$F/nocam"; try 1 "INSTALLED, but" "cameras missing afterwards" go; is new "$R4"
new; echo "< network wlp1s0 up" > "$F/differs"; try 0 "RESULT: installed" "only the Wi-Fi differs" go; new; echo "< display DSI-1 connected" > "$F/differs"; try 1 "INSTALLED, but" "a screen is missing" go
new; try 1 "is not installed" "finish before installing" finish; try 0 "RESULT: installed" "install, then finish" go; try 0 "RESULT: installed" "finish again" finish; touch "$F/fpstuck"; try 1 "fingerprint part was not removed" "fingerprint part stuck" back; rm "$F/fpstuck"; try 0 "is back" "back then" back; grep -q "fp remove" "$F/calls" || wrong "fingerprint part left"
new; touch "$F/nologin"; try 1 "nobody logged in" "nobody logs in" go
new; try 0 "RESULT: installed" "install again" go; touch "$F/nomods"; try 1 "Do not flash" "back without cover3 modules" back; is new "$R4"
new; echo z >> "$W2/new.img"; try 1 "not the one that was tested" "image damaged" go; dry damaged
# phone-parts on an invented phone
r=$t/p; mkdir -p "$r"/{var/log/apt,var/lib/oneli-screens/cover,var/lib/oneli-camera,usr/local/sbin,etc/{sddm.conf.d,udev/rules.d,modprobe.d},home/u/.config,root/oneli-inner,sys/class/power_supply/{b,k}} "$t/x"
printf 'Start-Date: 1\nCommandline: apt-get -y install vim\nInstall: vim:arm64 (1)\n\nStart-Date: 2\nCommandline: apt-get -q -y install maliit-keyboard qtwayland5\nInstall: maliit-keyboard:arm64 (2.3), libx:arm64 (1, automatic), qtwayland5:arm64 (5)\nEnd-Date: 2\n\nStart-Date: 3\nCommandline: apt-get install v4l-utils\nInstall: v4l-utils:arm64 (1)\n' > "$r/var/log/apt/history.log"
echo inner > "$r/var/lib/oneli-screens/current"; echo cover-touch > "$r/usr/local/sbin/oneli-screens"; chmod +x "$r/usr/local/sbin/oneli-screens"; echo "x --inputmethod maliit-keyboard" > "$r/etc/sddm.conf.d/zz-oneli-keyboard.conf"; echo 'InputMethod[$e]=/x/com.github.maliit.keyboard.desktop' > "$r/home/u/.config/kwinrc"
echo saved > "$r/var/lib/oneli-camera/state"; echo uaccess > "$r/etc/udev/rules.d/60-oneli-camera.rules"; echo "softdep qcom_camss" > "$r/etc/modprobe.d/oneli-camera.conf"; printf 'blacklist fpc1264_tee\nblacklist qseecomtee\n' > "$r/etc/modprobe.d/oneli-intouch.conf"; echo t > "$r/root/oneli-inner/kde.tar"
echo 40 > "$r/sys/class/power_supply/b/capacity"; echo 90 > "$r/sys/class/power_supply/k/capacity"; echo Device > "$r/sys/class/power_supply/k/scope"
cp "$X"/{oneli-screens,fit-inner,fit-windows.js,kwin-script/metadata.json} "$t/x/"; pp() { ROOT=$r X=$t/x PATH="$t/bin:$PATH" G=$F bash "$X/phone-parts" "$1" 2>&1; }
out=$(pp state) && ! grep -q MISSING <<< "$out" && echo "ok    phone state" || { wrong "phone state"; grep MISSING <<< "$out"; }
echo 20 > "$r/sys/class/power_supply/b/capacity"; out=$(pp state); [ $? = 1 ] && grep -q "MISSING  battery" <<< "$out" && echo "ok    battery low, keyboard's battery not counted" || wrong battery
printf '#!/bin/bash\necho installed\n' > "$t/bin/dpkg-query"; printf '#!/bin/bash\nif [ "$1" = -s ]; then for p in maliit-keyboard libx qtwayland5; do echo "Purg $p [1]"; done; [ ! -e $G/later ] || echo "Remv owners-own [1]"; else echo "$*" > $G/apt; fi\n' > "$t/bin/apt-get"; chmod +x "$t"/bin/*
pp add | grep -q "3 packages" && [ "$(xargs < "$r/var/lib/oneli-inner-desktop/packages")" = "libx maliit-keyboard qtwayland5" ] && [ -s "$r/usr/share/kwin/scripts/oneli-fit-windows/contents/code/main.js" ] && echo "ok    phone parts added" || wrong "add"
touch "$F/later"; out=$(pp remove); [ $? = 1 ] && grep -q "owners-own was installed later" <<< "$out" && [ ! -e "$F/apt" ] && echo "ok    owner's later package protected" || wrong "later package"; rm "$F/later"
pp remove | grep -q "3 packages" && [ ! -e "$r/usr/share/kwin/scripts/oneli-fit-windows" ] && [ ! -e "$r/usr/local/sbin/oneli-fit-inner" ] && [ ! -e "$r/var/lib/oneli-inner-desktop" ] && echo "ok    phone parts removed" || wrong "remove"
[ $bad = 0 ] && echo "ALL AS EXPECTED"; exit $bad
