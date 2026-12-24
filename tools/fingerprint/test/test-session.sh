#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# fp-session against a stand-in phone: ssh, fastboot, sudo and build-ramboot are scripts here.
set -uo pipefail
R=$(cd "$(dirname "$0")/../ramboot" && pwd); X=$(mktemp -d); trap 'rm -r "${X:?}"' EXIT; export X
H=$X/home/oneli; mkdir -p "$H/shell" "$X/bin" "$X/src"; cp "$R"/fp-session "$R"/fp-report "$R"/fp-run "$X/src/"
R3=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; RT=${R3/cover3/cover3-fp1}
cat > "$X/src/build-ramboot" <<'E2'
#!/bin/bash
o=$(git -C $X/src rev-parse HEAD); d=$1/${o:0:8}; mkdir -p $d; head -c 4000 /dev/urandom > $d/t.img; echo log > $d/build.log; echo p > $d/oneli-fp-probe; echo build >> $X/calls
echo "{\"image\":\"t.img\",\"sha256\":\"$(sha256sum $d/t.img | cut -c1-64)\",\"source\":\"$o\"}" > $d/fp-set.json
E2
chmod +x "$X/src/build-ramboot"; g() { git -C "$X/src" -c user.name=t -c user.email=t@t "$@"; }; g init -q; g add -A; g commit -qm a
head -c 5000 /dev/urandom > "$X/img"; s=$(sha256sum "$X/img" | cut -c1-64); I=oneli-shell-${s:0:8}.img; cp "$X/img" "$H/shell/$I"; cp "$X/img" "$X/boot_a"
echo "$H/shell/$I" > "$H/shell/iris3-cover3.image"; echo "$s  $I" > "$H/shell/iris3-cover3.sha256"
cat > "$X/bin/ssh" <<'E2'
#!/bin/bash
while [ "$1" != root@172.16.42.1 ]; do shift; done; shift; [ -e $X/down ] && exit 255; r=$(cat $X/rel)
case "$*" in
true) ;; "uname -r") echo "$r";; head*boot_a*) sha256sum < $X/boot_a | cut -c1-64;; *is-system-running*) ;; *--failed*) cat $X/failed;;
"[ ! -e /run/fp-sensor-tried ]") [ ! -e $X/tried ];; "cat > /bin/"*) cat > /dev/null; echo push >> $X/calls;; *"(fp-run;"*) echo rerun >> $X/calls; cp $X/log2 $X/log;; "touch /run/stay") echo stay >> $X/calls;;
"cat /run/fp.log") [ -e $X/crash ] && { echo "R begin sensor" ; rm $X/crash; touch $X/crashed; exit 0; }; [ -e $X/crashed ] && { cp $X/flashed $X/rel; exit 1; }; cat $X/log;;
*dmesg) echo kmsg;; *fp-otp*) echo secret;; reboot) echo reboot >> $X/calls; cp $X/flashed $X/rel;; *) echo "UNEXPECTED $*" >&2; exit 9;;
esac
E2
cat > "$X/bin/fastboot" <<'E2'
#!/bin/bash
case "$1" in devices) [ ! -e $X/infb ] || echo "1 fastboot";; boot) echo boot >> $X/calls; [ ! -e $X/nofb ] || exit 1; rm $X/infb; cp $X/test $X/rel; [ ! -e $X/breaks ] || echo a-new.service > $X/failed;; *) echo "FORBIDDEN fastboot $1" >> $X/calls; exit 9;; esac
E2
printf '#!/bin/bash\n[ "$1" = -n ] && exit 1\nexit 0\n' > "$X/bin/sudo"; chmod +x "$X"/bin/*
echo $R3 > "$X/flashed"; echo $RT > "$X/test"; export HOME=$X/home PATH=$X/bin:$PATH STEP=0.01 FIRST=0; bad=0
PASS=$'R start_script ok\nR firmware 9_of_9\nR route qcomtee\nR sensor_driver ok\nR begin sensor\nR sensor ok\nR l9c_after off\nR ended 0'
fresh() { sleep 1.1; rm -f "$X"/{down,nofb,crash,crashed,tried,infb}; : > "$X/calls"; echo old.service > "$X/failed"; echo $R3 > "$X/rel"; echo "$PASS" > "$X/log"; }
t() { local w=$1; shift; o=$("$X/src/fp-session" "$@" 2>&1); has "$w"; }
has() { if grep -qF -- "$1" <<< "$o"; then echo "ok   $1"; else echo "FAIL want '$1'"; echo "$o"; bad=1; fi; }
calls() { if [ "$(paste -sd' ' "$X/calls")" = "$1" ]; then echo "ok   calls: $1"; else echo "FAIL calls: $(paste -sd' ' "$X/calls"), want $1"; bad=1; fi; }
later() { (sleep 1; touch "$X/infb") & }
fresh; later; t "RESULT: PASS"; has "newly failed services: none"; has "RESULT: iris3-cover3 is back"; calls "build boot reboot"
L=$H/private/fp1/last; [ "$(stat -c %a "$L/otp.bin")" = 600 ] && [ -s "$L/report.txt" ] && [ -s "$L/kernel.log" ] && echo "ok   logs kept, private file 0600" || { echo "FAIL logs"; bad=1; }
fresh; touch "$X/infb"; printf 'R start_script ok\nR begin firmware\nR firmware 8_of_9\nR ended 1\n' > "$X/log"; t "runs without a restart"; has "STOPPED at: firmware"; calls "boot stay"
# corrected version, same start
sleep 1.1; g commit -q --allow-empty -m b; : > "$X/calls"; echo "$PASS" > "$X/log2"; t "New scripts, no restart"; has "RESULT: PASS"; has "iris3-cover3 is back"; calls "build push push push rerun reboot"
fresh; touch "$X/tried"; echo $RT > "$X/rel"; t "tried already"; t "iris3-cover3 is back" back
fresh; touch "$X/infb" "$X/crash"; t "ended with: lost"; has "iris3-cover3 is back"
fresh; touch "$X/infb" "$X/nofb"; t "was not started"
fresh; touch "$X/breaks"; later; t "newly failed services: a-new.service"; rm "$X/breaks"
fresh; echo x >> "$X/boot_a"; t "boot_a is not" back; cp "$X/img" "$X/boot_a"
fresh; echo x >> "$X/src/fp-run"; t "local changes"; g checkout -q fp-run
o=$(g rev-parse HEAD); echo x >> "$H/fp/${o:0:8}/t.img"; t "not the one built from this checkout"
grep FORBIDDEN "$X/calls" && bad=1; exit $bad
