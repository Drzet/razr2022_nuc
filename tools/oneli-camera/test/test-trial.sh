#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# The guided trial on simulated tools: order, stop at the first failure,
# restart during or between stages, regressions, no way to continue afterwards.
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; bad=0; export CASE=good HEALTH_WAIT=0
# reuse the simulated media-ctl, v4l2-ctl and cam
sed -n '/^mkdir "\$t\/bin"/,/^chmod +x "\$t"\/bin/p' "$here/test/test-capture.sh" > "$t/fakes"; . "$t/fakes"
cat > "$t/bin/dmesg" <<P
#!/bin/bash
echo "hi1336 20-0020: Hi1336 found"; for i in \$(seq \$(cat $t/faults)); do echo "Internal error: Oops"; done
P
printf '#!/bin/bash\necho 7.3.0-rc6-dpdiag-camera1-gtest\n' > "$t/bin/uname"; printf '#!/bin/bash\n' > "$t/bin/modprobe"; printf '#!/bin/bash\ncat %s/failed\n' "$t" > "$t/bin/systemctl"
printf '#!/bin/bash\necho x >> %s/cams; exec python3 %s/bin/cam.py "$@"\n' "$t" "$t" > "$t/cam.sh"; mv "$t/bin/cam" "$t/bin/cam.py"; mv "$t/cam.sh" "$t/bin/cam"; chmod +x "$t"/bin/*
S=$t/sys D=$t/var; mkdir -p "$S/class/drm/card1-DP-1" "$S/class/net/wlp1s0" "$S/class/bluetooth/hci0" "$S/bus/usb/devices" "$S/class/regulator/regulator.9"; echo oneli-bobc-from-variable-bplus > "$S/class/regulator/regulator.9/name"
sed -i "s|^D=/var/lib.*|D=$D; SYS=$S; BOOT=$t/boot; MODULES=$t/modules|; s|^STATUS=.*|STATUS=$D/state|; s|^root() .*|root() { :; }|; s|^  sleep 3; dmesg|  dmesg|" "$t/oneli-camera"
new() { rm -rf "$D"; mkdir -p "$D"; echo saved > "$D/state"; echo 3320000 > "$S/class/regulator/regulator.9/microvolts"; : > "$t/modules"; echo boot-a > "$t/boot"; echo connected > "$S/class/drm/card1-DP-1/status"; echo up > "$S/class/net/wlp1s0/operstate"; echo 1 > "$t/faults"; : > "$t/failed"; export CASE=good; run health save >/dev/null; }
run() { PATH="$t/bin:$PATH" "$t/oneli-camera" "$@" 2>&1; }
try() { local want=$1 text=$2 name=$3 out rc; shift 3; out=$(run "$@"); rc=$?
  if [ $((rc != 0)) = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name: $(grep -m1 -E "$text" <<< "$out" | cut -c1-120)"; else bad=1; printf 'WRONG %s (status %s)\n%s\n' "$name" $rc "$(tail -12 <<< "$out")"; fi; }
new; try 1 "trial raw has to pass" "video before raw" trial video
try 0 "PASS: trial raw" "raw, all stages" trial raw
[ "$(grep -c '^ok ' "$D/trial")" = 9 ] && ls "$D"/results/repeat{1,2,3}.png "$D/results/full.png" >/dev/null && [ -z "$(ls "$D"/results/*.raw 2>/dev/null)" ] || { echo "WRONG: stages or pictures missing"; cat "$D/trial"; bad=1; }
echo boot-b > "$t/boot"; try 1 "restarted since" "restart between the parts" trial video
try 0 "PASS: trial video" "restart by the owner" trial video --restarted
new; CASE=stale; try 1 "ended at 'binned'" "stale frame" trial raw; CASE=good; try 1 "ended at 'binned'" "no going on after a failure" trial raw
[ "$(grep -c '^begin' "$D/trial")" = 3 ] || { echo "WRONG: went on after the failure"; bad=1; }
new; echo "begin full boot-a" > "$D/trial"; echo boot-b > "$t/boot"; try 1 "RESTARTED during 'full'" "reset during a stage" trial raw
new; echo down > "$S/class/net/wlp1s0/operstate"; try 1 "REGRESSION" "Wi-Fi lost before the first stage" trial raw; [ ! -s "$D/trial" ] || { echo "WRONG: started anyway"; bad=1; }
new; echo disconnected > "$S/class/drm/card1-DP-1/status"; try 1 "REGRESSION" "display lost" trial raw
new; echo "foo.service loaded failed failed Foo" > "$t/failed"; try 1 "failed service foo" "service failed" trial raw
new; echo 3416000 > "$S/class/regulator/regulator.9/microvolts"; try 1 "supply BOB 3416000" "BOB changed" trial raw; run health save >/dev/null; try 1 "not recorded at 3.320" "BOB already changed before" trial raw
new; echo "fpc1264_tee 1 0 - Live 0" > "$t/modules"; try 1 "another experiment" "fingerprint driver loaded" trial raw
new; echo 2 > "$t/faults"; try 1 "kernel faults 2" "new kernel fault" trial raw
new; echo 0 > "$t/faults"; try 0 "as recorded" "fewer kernel faults" health check
new; printf '#!/bin/bash\n[[ "$*" != *--stream-to* ]] || echo down > %s/class/net/wlp1s0/operstate\nexec python3 %s/bin/v.py "$@"\n' "$S" "$t" > "$t/v"; mv "$t/bin/v4l2-ctl" "$t/bin/v.py"; mv "$t/v" "$t/bin/v4l2-ctl"; chmod +x "$t/bin/v4l2-ctl"
try 1 "ended at 'bars'" "Wi-Fi lost during a capture" trial raw
[ $bad = 0 ] && echo "ALL TRIAL CASES AS EXPECTED"; exit $bad
