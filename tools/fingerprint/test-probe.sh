#!/bin/sh
# Host test: the exact command sequence of each probe mode, against a mock TEE.
set -eu
cd "$(dirname "$0")"; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; CC=${CC:-cc}
$CC -D_GNU_SOURCE -Wall -Wextra -Werror -O2 -o "$W/probe" oneli-fp-probe.c
$CC -Wall -Wextra -Werror -shared -fPIC -o "$W/mock.so" test-probe.c
run() { LD_PRELOAD="$W/mock.so" "$W/probe" "$@" 2>&1 >/dev/null | grep '^mock' | sed 's/^mock //' | tr '\n' ';'; }
check() { [ "$2" = "$3" ] && echo "ok   $1" || { echo "FAIL $1"; echo " got  $2"; echo " want $3"; exit 1; }; }
check build-info "$(run --build-info)" "open /dev/teepriv0;open /dev/tee0;invoke 12/1;"
check sensor-info "$(run --sensor-info)" "open /dev/fpc1020;open /dev/teepriv0;open /dev/tee0;invoke 12/1;invoke 10/0;invoke 10/6;invoke 10/5;"
check "sleep after failed init" "$(MOCK_FAIL_INIT=1 run --sensor-info)" "open /dev/fpc1020;open /dev/teepriv0;open /dev/tee0;invoke 12/1;invoke 10/0;invoke 10/5;"
LD_PRELOAD="$W/mock.so" "$W/probe" --enrol >/dev/null 2>&1 && { echo "FAIL unknown mode accepted"; exit 1; } || echo "ok   unknown mode refused"
