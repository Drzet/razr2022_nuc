#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# The guided trial on simulated tools: one camera failing while the
# others go on, restart during or between stages, regressions, no way to continue afterwards.
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; bad=0; export CASE=good HEALTH_WAIT=0 WATCH_EVERY=1
# reuse the simulated media-ctl, v4l2-ctl and cam
sed -n '/^mkdir "\$t\/bin"/,/^chmod +x "\$t"\/bin/p' "$here/test/test-capture.sh" > "$t/fakes"; . "$t/fakes"
cat > "$t/bin/dmesg" <<P
#!/bin/bash
echo "hi1336 20-0020: Hi1336 found"; for i in \$(seq \$(cat $t/faults)); do echo "Internal error: Oops"; done
[ ! -e $t/ring ] || echo "gpi a00000.dma-controller: not enough space in ring"
P
printf '#!/bin/bash\necho "${TEST_RELEASE:-7.3.0-rc6-dpdiag-camera2-gtest}"\n' > "$t/bin/uname"; printf '#!/bin/bash\necho "$*" >> %s/loaded\n' "$t" > "$t/bin/modprobe"; printf '#!/bin/bash\ncat %s/failed\n' "$t" > "$t/bin/systemctl"
printf '#!/bin/bash\necho x >> %s/cams; exec python3 %s/bin/cam.py "$@"\n' "$t" "$t" > "$t/cam.sh"; mv "$t/bin/cam" "$t/bin/cam.py"; mv "$t/cam.sh" "$t/bin/cam"; chmod +x "$t"/bin/*
S=$t/sys D=$t/var; mkdir -p "$S/class/drm/card1-DP-1" "$S/class/net/wlp1s0" "$S/class/bluetooth/hci0" "$S/bus/usb/devices" "$S/class/regulator/regulator.9"; echo oneli-bobc-from-variable-bplus > "$S/class/regulator/regulator.9/name"
sed -i "s|^D=/var/lib.*|D=$D; SYS=$S; BOOT=$t/boot; MODULES=$t/modules|; s|^STATUS=.*|STATUS=$D/state|; s|^root() .*|root() { :; }|; s|sleep 3$|:|; s|sleep 0.3|:|" "$t/oneli-camera"
drivers() { local x; rm -rf "$S/bus/i2c"; for x in hi1336/20-0020 ov32c4c/18-0010 ov50a/19-0010; do mkdir -p "$S/bus/i2c/drivers/${x%/*}"; [[ " $GONE " == *" ${x%/*} "* ]] || mkdir "$S/bus/i2c/drivers/$x"; done; }
new() { export GONE=${1:-}; drivers; : > "$t/loaded"; rm -rf "$D"; mkdir -p "$D"; echo saved > "$D/state"; echo 3320000 > "$S/class/regulator/regulator.9/microvolts"; : > "$t/modules"; echo boot-a > "$t/boot"; echo connected > "$S/class/drm/card1-DP-1/status"; echo up > "$S/class/net/wlp1s0/operstate"; echo 1 > "$t/faults"; : > "$t/failed"; export CASE=good; run health save >/dev/null; }
run() { PATH="$t/bin:$PATH" "$t/oneli-camera" "$@" 2>&1; }
try() { local want=$1 text=$2 name=$3 out rc; shift 3; out=$(run "$@"); rc=$?
  if [ $((rc != 0)) = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name: $(grep -m1 -E "$text" <<< "$out" | cut -c1-120)"; else bad=1; printf 'WRONG %s (status %s)\n%s\n' "$name" $rc "$(tail -12 <<< "$out")"; fi; }
stages() { awk '{print $2}' "$D/trial" | uniq | grep -c "$1" || true; }
is() { [ "$2" = "$3" ] || { echo "WRONG: $1: $2 instead of $3"; bad=1; }; }
new; try 1 "trial raw has to pass" "video before raw" trial video
try 0 "DONE: trial raw" "raw, all cameras" trial raw
is "stages passed" "$(grep -c '^ok ' "$D/trial")" 24; is mask "$(grep -o 'csiphy_ports=.*' "$t/loaded")" csiphy_ports=22
ls "$D"/results/{ultrawide,inner,main}-repeat{1,2,3}.png "$D"/results/{ultrawide,main}-{full,bars,focus}.png > /dev/null || bad=1
[ -z "$(find "$D/results" -name '*.raw')" ] || { echo "WRONG: raw files left"; bad=1; }
is "starts" "$(grep -h 'starts gave' "$D"/results/ultrawide-starts-*.txt | xargs)" "moving lens: 20 of 20 starts gave all frames still lens: 20 of 20 starts gave all frames"
echo boot-b > "$t/boot"; try 1 "restarted since" "restart between the parts" trial video
# only the two rear cameras, main first; the inner camera's driver stays out
new; export ONELI_CAMERAS="main ultrawide"; try 0 "DONE: trial raw" "main and ultrawide only" trial raw; is "inner driver loads" "$(grep -c ov32c4c "$t/loaded")" 0; is mask "$(grep -o 'csiphy_ports=.*' "$t/loaded")" csiphy_ports=18
is order "$(awk '/^begin/ {print $2}' "$D/trial" | xargs)" "sensors main-picture main-bars main-repeat1 main-repeat2 main-repeat3 main-full main-again main-focus ultrawide-bars ultrawide-picture ultrawide-repeat1 ultrawide-repeat2 ultrawide-repeat3 ultrawide-1080 ultrawide-full ultrawide-again ultrawide-starts-still ultrawide-starts-moving ultrawide-focus"
unset ONELI_CAMERAS
try 1 "cannot read the flip battery" "video stays held on camera2" trial video --restarted
new ov50a; try 0 "main: does not answer" "main camera silent, the others go on" trial raw; is mask "$(grep -o 'csiphy_ports=.*' "$t/loaded")" csiphy_ports=20; is "main stages" "$(stages main)" 0; is good "$(awk '{print $2}' "$D/good" | xargs)" "ultrawide inner"
new "hi1336 ov32c4c ov50a"; try 1 "no camera could be started" "no sensor answers" trial raw; try 1 "ended at 'sensors'" "no going on after that" trial raw
new; CASE=stale; try 1 "no camera gave a complete set" "every capture stale" trial raw; is "stages after a failed picture" "$(stages repeat)" 0; CASE=good
# only the main camera gives a bad picture
new; cp "$t/bin/v4l2-ctl" "$t/keep"; mv "$t/bin/v4l2-ctl" "$t/bin/v.py"; printf '#!/bin/bash\n[ "$(cat "$SIZE_FILE")" != 2048x1152 ] || export CASE=short\nexec python3 %s/bin/v.py "$@"\n' "$t" > "$t/bin/v4l2-ctl"; chmod +x "$t/bin/v4l2-ctl"
try 0 "main: 0 stages passed; failed: picture" "main camera picture broken, the others complete" trial raw; is good "$(awk '{print $2}' "$D/good" | xargs)" "ultrawide inner"
cp "$t/keep" "$t/bin/v4l2-ctl"
new; export STAGE_LIMIT=4; CASE=hang; try 1 "did not come back" "a stage hangs" trial raw; is "went on" "$(stages .)" 2; unset STAGE_LIMIT; CASE=good
new; echo "begin main-full boot-a" > "$D/trial"; echo boot-b > "$t/boot"; try 1 "RESTARTED during 'main-full'" "reset during a stage" trial raw
new; echo down > "$S/class/net/wlp1s0/operstate"; try 1 "REGRESSION" "Wi-Fi lost before the first stage" trial raw; [ ! -s "$D/trial" ] || { echo "WRONG: started anyway"; bad=1; }
cover="$S/class/drm/card0-DSI-1"
mkdir -p "$cover"; echo connected > "$cover/status"; new
echo disconnected > "$cover/status"; try 1 "REGRESSION" "present cover changed" health check
rm "$cover/status"; try 0 "as recorded" "camera2 omits cover" health check
echo disconnected > "$S/class/drm/card1-DP-1/status"; try 1 "REGRESSION" "DP lost while cover absent" health check
echo connected > "$S/class/drm/card1-DP-1/status"
export TEST_RELEASE=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty
try 1 "REGRESSION" "desktop did not restore cover" health check
echo connected > "$cover/status"; try 0 "as recorded" "desktop restored cover" health check
unset TEST_RELEASE; rm "$cover/status"
new; echo disconnected > "$S/class/drm/card1-DP-1/status"; try 1 "REGRESSION" "display lost" trial raw
new; echo "foo.service loaded failed failed Foo" > "$t/failed"; try 1 "failed service foo" "service failed" trial raw
new; echo 3416000 > "$S/class/regulator/regulator.9/microvolts"; try 1 "supply BOB 3416000" "BOB changed" trial raw; run health save >/dev/null; try 1 "not recorded at 3.320" "BOB already changed before" trial raw
new; echo "fpc1264_tee 1 0 - Live 0" > "$t/modules"; try 1 "another experiment" "fingerprint driver loaded" trial raw
new; echo 2 > "$t/faults"; try 1 "kernel faults 2" "new kernel fault" trial raw
new; echo 0 > "$t/faults"; try 0 "as recorded" "fewer kernel faults" health check
new; printf '#!/bin/bash\n[[ "$*" != *--stream-to* ]] || echo down > %s/class/net/wlp1s0/operstate\nexec python3 %s/keep "$@"\n' "$S" "$t" > "$t/bin/v4l2-ctl"
try 1 "regression after 'ultrawide-bars'" "Wi-Fi lost during a capture" trial raw; is "stages after the regression" "$(stages .)" 2
# one capture in the moving run gives nothing: counted, the trial goes on
new; cat > "$t/bin/v4l2-ctl" <<X
#!/bin/bash
if [[ "\$*" == *--stream-count=6\ * ]]; then n=\$((\$(cat $t/n) + 1)); echo \$n > $t/n; [ \$n != 27 ] || export CASE=short; fi
exec python3 $t/keep "\$@"
X
echo 0 > "$t/n"; try 0 "failed: starts-moving" "one of forty starts fails" trial raw; is "failed starts" "$(grep -h 'starts gave' "$D/results/ultrawide-starts-moving.txt")" "moving lens: 19 of 20 starts gave all frames"
# the I2C fault comes back during the pictures
new; printf '#!/bin/bash\n[[ "$*" != *--stream-to* ]] || touch %s/ring\nexec python3 %s/keep "$@"\n' "$t" "$t" > "$t/bin/v4l2-ctl"
try 1 "new bus or display fault after" "I2C ring fault during a capture" trial raw; rm "$t/ring"; cp "$t/keep" "$t/bin/v4l2-ctl"
# --- the desktop kernel: cover, logs, decoder and battery limits. The gate uses the real monitoring code.
export TEST_RELEASE=7.3.0-rc6-dpdiag-iris3-cover3-camera3-gtest; O=$here/../native-shell/optional; P=$t/packs; mkdir -p "$P" "$t/flip" "$t/dec"
cp "$O"/monitoring/oneli-heat-log "$O"/pack-telemetry/oneli-{packs,flip-watch} "$O"/thermal/oneli-thermal "$O"/thermal/stock-policy.json "$P/"; sed -i "s|/var/log/oneli-flip|$t/flip|" "$P/oneli-flip-watch"
printf '#!/bin/bash\ncat %s/logs; ! grep -q FAIL %s/logs\n' "$t" "$t" > "$P/monitor-check"; chmod +x "$P/monitor-check"
echo x > "$t/dec/clip.mp4"; printf 'import os, sys\nsys.exit(int(open("%s/decoder").read()))\n' "$t" > "$t/dec/decode.py"
sed -i "s|^PACKS=.*|PACKS=$P; DECODE=$t/dec|" "$t/oneli-camera"
flip() { ( cd "$P"; python3 - "$t/flip" "$@" <<'PY'
import csv, sys, time
F = ("time","uptime_s","flip_c","gauge_chip_c","flip_ma","flip_mv","flip_pct","charger","main_c","main_ma","cpu_max_c","gpu_max_c","linux_throttle","error")
d, f, m, err = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else ""
off = 3000 if err != "old" else -300
r = dict.fromkeys(F, ""); r.update(time=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + min(off, 0))), uptime_s=round(time.clock_gettime(time.CLOCK_BOOTTIME)) + min(off, 0), flip_c=f, main_c=m, error="" if err == "old" else err)
with open(d + "/2026-12-23.csv", "w", newline="") as h:
    w = csv.DictWriter(h, F); w.writeheader(); w.writerow(r)
PY
) ; }
live() { while :; do flip "$@"; sleep 5; done; }   # a log that keeps growing
desk() { mkdir -p "$cover"; echo connected > "$cover/status"; new "${1:-}"; echo "RESULT: PASS" > "$t/logs"; echo 0 > "$t/decoder"; }
calm() { [ -z "${L:-}" ] || { kill $L; wait $L 2>/dev/null; }; L=; [ $# = 0 ] || { flip "$@"; live "$@" & L=$!; }; }
grep -q '^qcom_iris ' "$t/modules" || echo "qcom_iris 1 0 - Live 0" >> "$t/modules"; cp "$t/modules" "$t/modules-desk"
cp "$t/keep" "$t/bin/v4l2-ctl"; calm 31.5 33.0
desk; cp "$t/modules-desk" "$t/modules"; try 0 "DONE: trial raw" "desktop kernel, decoder loaded" trial raw; is "desktop stages" "$(grep -c '^ok desktop' "$D/trial")" 2; is "camera stages" "$(grep -cE '^ok (ultrawide|inner|main)-' "$D/trial")" 23
echo boot-b > "$t/boot"; try 1 "restarted since" "restart between the parts, desktop kernel" trial video
try 0 "DONE: trial video" "video after a restart by the owner" trial video --restarted; is "video stages" "$(stages video)" 4
desk; cp "$t/modules-desk" "$t/modules"; echo "good inner boot-a" > "$D/good"; try 0 "DONE: trial video" "video with one good camera" trial video; is "other video" "$(stages 'main\|ultra')" 0
# --- video of the two rear cameras without a raw test before it
desk; cp "$t/modules-desk" "$t/modules"; export ONELI_CAMERAS="ultrawide main"; try 0 "DONE: trial rear" "rear video" trial rear
is order "$(awk '/^begin/ {print $2}' "$D/trial" | xargs)" "sensors ultrawide-video720 main-video720 main-video1080"; is "inner driver loads" "$(grep -c ov32c4c "$t/loaded")" 0
for x in ultrawide-video-1280x720 main-video-1280x720 main-video-1920x1080; do [ -s "$D/results/$x.png" ] || { echo "WRONG: no sample $x"; bad=1; }; done
[ "$(wc -l < "$D/results/batteries.txt")" -gt 30 ] || { echo "WRONG: batteries not watched"; bad=1; }; [ -z "$(ls -d /dev/shm/cam.* 2>/dev/null)" ] || { echo "WRONG: samples left in memory"; bad=1; }
desk; ONELI_CAMERAS=main; try 0 "main: 2 stages passed; failed: none" "only main asked for" trial rear; is order "$(awk '/^begin/ {print $2}' "$D/trial" | xargs)" "sensors main-video720 main-video1080"; ONELI_CAMERAS="ultrawide main"
desk hi1336; try 0 "ultrawide: does not answer" "only main answers" trial rear; is order "$(awk '/^begin/ {print $2}' "$D/trial" | xargs)" "sensors main-video720 main-video1080"
desk; CASE=slow; try 1 "no camera passed at 720p" "both too slow" trial rear; is "no 1080p then" "$(stages video1080)" 0; CASE=good
desk; ( sleep 12; calm2() { kill $L; }; calm2; for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30; do flip 45.2 33.0; sleep 0.5; done ) & H=$!
t0=$SECONDS; try 1 "STOP: too warm" "flip battery reaches 45 during a video" trial rear; [ $((SECONDS - t0)) -lt 28 ] || { echo "WRONG: the video was not cut short: $((SECONDS - t0)) s"; bad=1; }; kill $H 2>/dev/null; wait $H 2>/dev/null; is "stages after the stop" "$(awk '/^begin/' "$D/trial" | wc -l)" 2; L=; calm 31.5 33.0
desk; calm; flip 31.0 33.0; sed -i 's/,no,\|,,33.0/,fast,33.0/' "$t/flip/2026-12-23.csv"; try 1 "being charged" "flip battery is charged" trial rear; calm 31.5 33.0
unset ONELI_CAMERAS
# --- a system that starts the cameras by itself
printf '#!/bin/bash\necho "zet   "; [ ! -e %s/nologin ] || echo "sddm  " >&2\n' "$t" > "$t/bin/ps"; printf '#!/bin/bash\n[ "$3" = -- ] && shift 3\nexec "$@"\n' > "$t/bin/runuser"
printf '#!/bin/bash\n[ "$1" = -u ] && [ -n "${2:-}" ] && { echo 1000; exit; }; exec /usr/bin/id "$@"\n' > "$t/bin/id"; printf '#!/bin/bash\n:\n' | tee "$t/bin/chown" "$t/bin/pgrep" > /dev/null; mv "$t/bin/cam" "$t/bin/cam.sh"
cat > "$t/bin/cam" <<X
#!/bin/bash
# the sensor stays powered for a second after a stream
x=$S/bus/i2c/drivers/ov50a/19-0010/power/runtime_status
"$t/bin/cam.sh" "\$@"; r=\$?; [[ "\$*" != *-C* ]] || { echo active > \$x; ( sleep \${OVSLEEP:-1}; [ -e $t/stuck ] || echo suspended > \$x ) > /dev/null 2>&1 & }
exit \$r
X
cat > "$t/bin/v4l2-ctl" <<X
#!/bin/bash
case "\$*" in *focus_absolute=0) s=suspended;; *focus_absolute=*) s=active;; *) exec python3 $t/keep "\$@";; esac
v="\$*"; n=ak7375/19-000c; [ "\${v##*=}" != 500 ] && [ -z "\$(cat $t/last 2>/dev/null)" ] || n=dw9719/20-000c; [ "\${v##*=}" != 500 ] || echo x > $t/last
[ -e $t/lensdead ] || echo \$s > $S/bus/i2c/drivers/\$n/power/runtime_status
X
chmod +x "$t"/bin/*
own() { desk "$@"; cp "$t/modules-desk" "$t/modules"; rm -f "$t"/{stuck,lensdead,last}; local x; for x in hi1336/20-0020 ov50a/19-0010 ak7375/19-000c dw9719/20-000c; do mkdir -p "$S/bus/i2c/drivers/$x/power"; echo suspended > "$S/bus/i2c/drivers/$x/power/runtime_status"; done
  mkdir -p "$S/class/video4linux/video0" "$S/class/regulator/regulator.20"; echo qcom-iris-decoder > "$S/class/video4linux/video0/name"; echo oneli-cam-vio > "$S/class/regulator/regulator.20/name"; echo disabled > "$S/class/regulator/regulator.20/state"; }
own; try 0 "DONE: trial desktop" "cameras by themselves" trial desktop; is order "$(awk '/^begin/ {print $2}' "$D/trial" | xargs)" "present idle reopen idle-after lens"; is "drivers loaded by hand" "$(wc -l < "$t/loaded")" 0
grep -E "^start|sees|off after|both lenses" "$D"/results/{present,reopen,idle-after,lens}.txt | sed 's/.*results.//'; [ -z "$(ls -d /dev/shm/cam.* 2>/dev/null)" ] || { echo "WRONG: pictures left in memory"; bad=1; }
own; echo enabled > "$S/class/regulator/regulator.20/state"; try 1 "failed: idle idle-after lens" "a supply stays on" trial desktop
own; touch "$t/stuck"; try 1 "failed: idle-after lens" "the sensor stays on after use" trial desktop
own; echo active > "$S/bus/i2c/drivers/ak7375/19-000c/power/runtime_status"; try 1 "powered although only open" "lens powered by opening alone" trial desktop
own; touch "$t/lensdead"; try 1 "failed: lens" "lens gets no power" trial desktop
own; OVSLEEP=0 try 1 "so this shows nothing" "sensor off too early to prove a restart" trial desktop
own; export CASE=err; try 1 "failed: reopen" "libcamera reports an error at a start" trial desktop; CASE=good
own; echo camss_video > "$S/class/video4linux/video0/name"; try 1 "not the video decoder" "a camera took /dev/video0" trial desktop; is "stages after it" "$(stages .)" 1
own; echo "ov32c4c 1 0 - Live 0" >> "$t/modules"; try 1 "inner camera's driver is loaded" "inner camera's driver loaded" trial desktop
own; export CASE=nocam; try 1 "desktop user does not see" "user has no access" trial desktop; CASE=good
mv "$t/bin/cam.sh" "$t/bin/cam"; cp "$t/keep" "$t/bin/v4l2-ctl"; rm "$t"/bin/{ps,runuser,id,chown,pgrep}
desk; cp "$t/modules-desk" "$t/modules"
rm "$cover/status"; try 1 "REGRESSION" "cover missing on the desktop kernel" trial raw
desk; echo "RESULT: FAIL" > "$t/logs"; try 1 "do not work" "a log is not live" trial raw; is "stages without logs" "$(stages .)" 1
desk; echo 2 > "$t/decoder"; try 1 "do not work" "decoder broken before the cameras" trial raw
desk; echo "fpc1264_tee 1 0 - Live 0" >> "$t/modules"; try 1 "another experiment" "fingerprint driver on the desktop kernel" trial raw; cp "$t/modules-desk" "$t/modules"
desk; calm 40.2 33.0; try 1 "not started" "flip battery warm at the start" trial raw; [ ! -s "$D/trial" ] || { echo "WRONG: started warm"; bad=1; }
desk; calm 31.0 45.1; try 1 "not started" "main battery hot at the start" trial raw
desk; calm 31.0 32.0 "gauge: no answer"; try 1 "not started" "flip reading with an error" trial raw
desk; calm; flip 31.0 32.0 old; try 1 "not started" "flip log stopped" trial raw
desk; calm 39.0 39.0; printf '#!/bin/bash\n[[ "$*" != *--stream-to* ]] || touch %s/heat\nexec python3 %s/keep "$@"\n' "$t" "$t" > "$t/bin/v4l2-ctl"
( while [ ! -e "$t/heat" ]; do sleep 0.1; done; kill $L; while [ -e "$t/heat" ]; do flip 45.0 39.0; sleep 0.2; done ) & H=$!
try 1 "too warm or not readable after" "flip battery reaches 45 during the pictures" trial raw; rm -f "$t/heat"; wait $H; L=; try 1 "Report, then roll back" "no going on after that" trial raw; cp "$t/keep" "$t/bin/v4l2-ctl"
export TEST_RELEASE=7.3.0-rc6-dpdiag-camera2-gtest; rm -rf "$cover"; calm; new; mkdir -p "$D"
cp "$t/modules-desk" "$t/modules"; try 1 "another experiment" "decoder on the camera2 kernel" trial raw
calm; unset TEST_RELEASE
[ $bad = 0 ] && echo "ALL TRIAL CASES AS EXPECTED"; exit $bad
