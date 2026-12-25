#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Runs oneli-rtc against stand-in files. Never touches the real clock.
set -u; H=$(cd "$(dirname "$0")" && pwd); X=$(mktemp -d); trap 'rm -rf "$X"' EXIT; bad=0
export ROOT=$X TRIES=2 X MODPROBE=true; P=$X/proc/device-tree/soc@0/spmi@c400000/pmic@0/rtc@6100; mkdir -p "$P"; printf 'okay\0' > "$P/status"; R=$X/sys/class/rtc/rtc0; F=$X/var/lib/oneli-rtc/offset; mkdir -p "$R" "${F%/*}" "$X/bin"
printf '#!/bin/bash\ncat "$X/sync"\n' > "$X/bin/timedatectl"
cat > "$X/bin/date" <<'S'
#!/bin/bash
case "$*" in +%s) cat "$X/now";; "-u -s @"*) echo "${3#@}" > "$X/set";; *) exec /usr/bin/date "$@";; esac
S
chmod +x "$X/bin/"*; export PATH=$X/bin:$PATH
# reset COUNTER NOW SYNC OFFSET(- = none)
reset() { echo "rtc-pm8xxx test" > "$R/name"; echo "$1" > "$R/since_epoch"; echo "$2" > "$X/now"; echo "$3" > "$X/sync"; rm -f "$X/set" "$F"; [ "$4" = - ] || echo "$4" > "$F"; }
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: got '$2', want '$3'"; bad=1; fi; }
run() { bash "$H/oneli-rtc" "$1" > "$X/out" 2>&1; rc=$?; }
got() { cat "$1" 2>/dev/null || echo none; }
reset 1000 1798000000 yes -;             run save;    check "save writes the offset" "$rc $(got "$F")" "0 1797999000"
reset 1000 1798000000 no -;              run save;    check "save needs network time" "$rc $(got "$F")" "0 none"
reset 1000 1798000001 yes 1797999000;    run save;    check "save ignores one second" "$rc $(got "$F")" "0 1797999000"
reset 1000 1798000005 yes 1797999000;    run save;    check "save follows drift" "$rc $(got "$F")" "0 1797999005"
reset 1798000009 1798000000 yes -;       run save;    check "save refuses a negative offset" "$rc $(got "$F")" "1 none"
reset 5000 1798000000 no 1797999000;     run restore; check "restore moves forward" "$rc $(got "$X/set")" "0 1798004000"
reset 0 1798000000 no 1797999000;        run restore; check "restore never goes back" "$rc $(got "$X/set")" "0 none"
reset 5000 1798000000 no -;              run restore; check "restore without offset" "$rc $(got "$X/set")" "0 none"
reset 5000 1798000000 no '1; rm x';      run restore; check "restore rejects a bad file" "$rc $(got "$X/set")" "0 none"
reset 5000 1798000000 no 1797999000; echo other > "$R/name"; run restore; check "restore ignores another RTC" "$rc $(got "$X/set")" "0 none"
# Without the clock: no waiting, whatever else is there
export TRIES=600
quick() { local t; mv "$R" "$X/away"; t=$(/usr/bin/date +%s%N); run restore; t=$((($(/usr/bin/date +%s%N) - t) / 1000000)); mv "$X/away" "$R"
  check "$1: leaves at once" "$rc $(got "$X/set") $([ $t -lt 1000 ] && echo quick || echo "$t ms")" "0 none quick"; }
reset 5000 1798000000 no 1797999000; printf 'disabled\0' > "$P/status"; quick "clock disabled in the device tree"
mv "$P" "$X/node"; quick "no clock in the device tree"; mv "$X/node" "$P"
export TRIES=2; printf 'okay\0' > "$P/status"; mv "$R" "$X/away"; run restore; mv "$X/away" "$R"; check "switched on, but the driver fails: ends by itself" "$rc $(got "$X/set")" "0 none"
mv "$P/status" "$X/st"; run restore; mv "$X/st" "$P/status"; check "no status means on" "$rc $(got "$X/set")" "0 1798004000"
# The units do what the script is for
u() { sed -n "s/^$2=//p" "$H/$1" | xargs; }
check "unit: restore before the time is used" "$(u oneli-rtc.service ExecStart), $(u oneli-rtc.service WantedBy)" "/usr/local/sbin/oneli-rtc restore, sysinit.target"
check "unit: save, from its timer" "$(u oneli-rtc-save.service ExecStart), $(u oneli-rtc-save.timer WantedBy), $(u oneli-rtc-save.timer OnUnitActiveSec)" "/usr/local/sbin/oneli-rtc save, timers.target, 30min"
[ $bad = 0 ] && echo "RESULT: pass" || { echo "RESULT: FAIL"; exit 1; }
