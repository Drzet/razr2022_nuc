#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Runs oneli-rtc against stand-in files. Never touches the real clock.
set -u; H=$(cd "$(dirname "$0")" && pwd); X=$(mktemp -d); trap 'rm -rf "$X"' EXIT; bad=0
export ROOT=$X TRIES=2 X; R=$X/sys/class/rtc/rtc0; F=$X/var/lib/oneli-rtc/offset; mkdir -p "$R" "${F%/*}" "$X/bin"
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
[ $bad = 0 ] && echo "RESULT: pass" || { echo "RESULT: FAIL"; exit 1; }
