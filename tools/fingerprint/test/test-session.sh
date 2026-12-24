#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# fp-session against a stand-in phone: ssh, fastboot and sudo are scripts here.
set -uo pipefail
R=$(cd "$(dirname "$0")/../ramboot" && pwd); X=$(mktemp -d); trap 'rm -r "${X:?}"' EXIT
H=$X/home/oneli; mkdir -p "$H/shell" "$H/fp/abc" "$X/bin"; export X
R3=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; RT=${R3/cover3/cover3-fp1}
head -c 5000 /dev/urandom > "$X/img"; s=$(sha256sum "$X/img" | cut -c1-64); I=oneli-shell-${s:0:8}.img; cp "$X/img" "$H/shell/$I"; cp "$X/img" "$X/boot_a"
echo "$H/shell/$I" > "$H/shell/iris3-cover3.image"; echo "$s  $I" > "$H/shell/iris3-cover3.sha256"
head -c 4000 /dev/urandom > "$H/fp/abc/t.img"; echo log > "$H/fp/abc/build.log"
echo "{\"image\":\"t.img\",\"sha256\":\"$(sha256sum "$H/fp/abc/t.img" | cut -c1-64)\",\"source\":\"abc\",\"release\":\"$RT\"}" > "$H/fp/abc/fp-set.json"
cat > "$X/bin/ssh" <<'E2'
#!/bin/bash
while [ "$1" != root@172.16.42.1 ]; do shift; done; shift; [ -e $X/down ] && exit 255; r=$(cat $X/rel)
case "$*" in
true) ;; "uname -r") echo "$r";; head*boot_a*) sha256sum < $X/boot_a | cut -c1-64;; *DSI-1*) [ ! -e $X/nocover ];;
*oneli-flip*) echo 1000; echo "time,uptime_s,flip_c,flip_ma,charger,main_c,error"; echo "x,$(cat $X/at),$(cat $X/flip),0,no,33.0,";;
*qcom_camss*) [ -e $X/cam ] && echo "qcom_camss 1";; *tee*) echo "QTEE version 5.2.1";;
"cat /run/fp.log") n=$(($(cat $X/n) + 1)); echo $n > $X/n; [ -e $X/crash ] && [ $n -gt 3 ] && { touch $X/down; exit 255; }; echo "R begin sensor"; [ $n -gt 4 ] && echo "R ended 0"; true;;
dmesg) echo kmsg;; fp-report) echo "RESULT: PASS. stand-in";; *fp-otp*) echo secret;; reboot) cp $X/flashed $X/rel;; *systemctl*) ;; *) echo "UNEXPECTED $*" >&2; exit 9;;
esac
E2
cat > "$X/bin/fastboot" <<'E2'
#!/bin/bash
echo "$*" >> $X/fb; case "$1" in devices) echo "1 fastboot";; boot) [ -e $X/nofb ] && exit 1; cp $X/test $X/rel;; *) echo "FORBIDDEN fastboot $1" >&2; exit 9;; esac
E2
printf '#!/bin/bash\nexit 0\n' > "$X/bin/sudo"; chmod +x "$X"/bin/*
echo "$R3" > "$X/flashed"; echo "$RT" > "$X/test"
export HOME=$X/home PATH=$X/bin:$PATH STEP=0.01 FIRST=0; bad=0
fresh() { rm -f "$X"/{nocover,cam,crash,down,nofb}; echo "$R3" > "$X/rel"; echo 0 > "$X/n"; echo 995 > "$X/at"; echo 34.1 > "$X/flip"; }
t() { local want=$1; shift; o=$("$R/fp-session" "$@" 2>&1); if grep -qF -- "$want" <<< "$o"; then echo "ok   $* -> $want"; else echo "FAIL $*: want '$want'"; echo "$o"; bad=1; fi; }
fresh; t "RESULT: ready" check; t "QTEE version 5.2.1" check
echo 41 > "$X/flip"; t "between 10 and 40" check; fresh; echo 100 > "$X/at"; t "no fresh battery" check; fresh; touch "$X/cam"; t "driver is loaded" check
fresh; touch "$X/nocover"; t "cover display" check; fresh; echo x >> "$X/boot_a"; t "boot_a is not" check; cp "$X/img" "$X/boot_a"; fresh; echo other > "$X/rel"; t "does not run iris3-cover3" boot
fresh; t "RESULT: test ended (done)" boot; L=$H/private/fp1/last
[ "$(stat -c %a "$L/otp.bin")" = 600 ] && [ -s "$L/fp.log" ] && [ -s "$L/kernel.log" ] && [ -s "$L/report.txt" ] && echo "ok   logs kept, private file 0600" || { echo "FAIL logs"; bad=1; }
t "RESULT: iris3-cover3 is back" back
fresh; sleep 1.1; touch "$X/crash"; t "RESULT: test ended (lost)" boot; grep -q "STOPPED at: sensor" "$L/report.txt" && echo "ok   step named after a crash" || { cat "$L/report.txt"; bad=1; }
fresh; t "RESULT: iris3-cover3 is back" back; [ "$(ls -d "$H"/private/fp1/2* | wc -l)" = 2 ] && echo "ok   both runs kept" || { echo "FAIL runs"; bad=1; }
fresh; sleep 1.1; touch "$X/nofb"; t "was not started" boot; fresh; echo x >> "$H/fp/abc/t.img"; t "does not match" check
grep -vE '^(devices|boot )' "$X/fb" && { echo "FAIL forbidden fastboot command"; bad=1; }; exit $bad
