#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# The PID 1 check: b4e0fc0531 (uncorrected) must be refused, also by build-set
# itself and before it creates anything. fc07972 (corrected) must pass.
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; bad=0
F=tools/native-shell/init.c
git -C "$here" show b4e0fc0531:$F > "$t/old.c"; git -C "$here" show fc07972:$F > "$t/new.c"
G='	if (getpid() != 1) _exit(128 + sig);'
try() { # expected status, needle, name, command...
  local want=$1 text=$2 name=$3 out rc; shift 3; out=$("$@" 2>&1); rc=$?
  if [ $((rc != 0)) = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name: $(tail -1 <<< "$out" | cut -c1-150)"
  else bad=1; echo "WRONG $name (status $rc): $out"; fi
}
grep -q 'getpid() != 1' "$t/old.c" || { echo "WRONG: this case no longer tests the text match"; bad=1; }
try 0 verified "fc07972" "$here/check-init" "$t/new.c"
try 1 "SIGTERM in a child process reboots" "b4e0fc0531" "$here/check-init" "$t/old.c"
grep -vF "$G" "$t/new.c" > "$t/m.c"; try 1 "child process reboots" "guard removed, comment kept" "$here/check-init" "$t/m.c"
sed "s/^\tif (getpid() != 1) _exit(128 + sig);/\t\/\/ if (getpid() != 1) _exit(128 + sig);/" "$t/new.c" > "$t/m.c"; try 1 "child process reboots" "guard commented out" "$here/check-init" "$t/m.c"
sed "s/^\tif (getpid() != 1) _exit(128 + sig);/\tif (getpid() == 1) _exit(128 + sig);/" "$t/new.c" > "$t/m.c"; try 1 "PID 1 ends with" "guard inverted" "$here/check-init" "$t/m.c"
sed "s/^\tif (getpid() != 1) _exit(128 + sig);/\tif (sig != SIGTERM \&\& getpid() != 1) _exit(128 + sig);/" "$t/new.c" > "$t/m.c"; try 1 "SIGTERM in a child" "guard skips SIGTERM" "$here/check-init" "$t/m.c"
try 1 "PID 1 correction missing" "build-set on b4e0fc0531" "$here/build-set" b4e0fc0531 HEAD "$t/work" --evidence-only
try 1 "not camera commit" "build-set with another camera commit" "$here/build-set" fc07972 4edca33 "$t/work" --evidence-only
try 1 "not released yet" "build-set with the inner camera" env CAMERA_FRONT=1 "$here/build-set" fc07972 HEAD "$t/work" --evidence-only
[ ! -e "$t/work" ] || { echo "WRONG: build-set left files behind"; bad=1; }
[ $bad = 0 ] && echo "ALL PID 1 CASES AS EXPECTED"; exit $bad
