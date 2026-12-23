#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# native-build and build-set with a stand-in for the kernel build: stop, resume,
# restart in between, missing packages, changed inputs, recovery set, final checks.
#   test-native.sh PARTS_DIR   desktop.config desktop.dtb camera.config camera.dtb
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); top=$(cd "$here/../.." && pwd); parts=$(realpath "$1")
[ "$(id -u)" = 0 ] || [ -n "${IN_CLONE:-}" ] || { echo "run as root: it tests in a clone as an ordinary user"; exit 2; }
[ "$(id -u)" != 0 ] || { u=${TEST_USER:-nobody}; t=$(mktemp -d); chmod 755 "$t"; git -c safe.directory='*' clone -q "$top" "$t/repo"; cp -r "$parts" "$t/parts"
  chown -R "$u" "$t"; [ -z "$(git -C "$top" status --porcelain -- tools)" ] || echo "note: only committed files are tested"
  # the recovery check runs as root, on copies
  r=$t/rec; mkdir -p "$r/inputs/oneli/installed" "$r/m/7.3.0-rc6-dpdiag-iris3-cover2-g6ae444199945-dirty" "$r/m/other"; echo image > "$r/inputs/oneli/installed/oneli-shell-c67bb9ad.img"; (cat "$r"/inputs/oneli/installed/*.img; echo rest) > "$r/boot"; echo 1 > "$r/m/other/a.ko"
  (cd "$r/inputs/oneli/installed" && sha256sum *.img > iris3-cover2.sha256); export BOOT_A=$r/boot MODDIR=$r/m; q() { "$here/native-build" recovery "$r" "$1" 2>&1 | tail -1; }
  a=$(q save); b=$(q check); echo 2 > "$r/m/other/a.ko"; c=$(q check); echo 1 > "$r/m/other/a.ko"; echo Image > "$r/boot"; d=$(q check); e=$(q save); unset BOOT_A MODDIR
  [[ $b == PASS* && $c == *changed && $d == *changed && $e == *"does not hold"* ]] && echo "ok    recovery set: unchanged, changed module, changed boot_a, wrong boot_a" || echo "WRONG recovery: $a | $b | $c | $d | $e"
  runuser -u "$u" -- env IN_CLONE=1 HOME="$t" TMPDIR="$t" bash "$t/repo/tools/oneli-camera/test/test-native.sh" "$t/parts"; rc=$?; rm -rf "$t"; exit $rc; }
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; bad=0; N=$here/native-build; B=$here/build-set
git -C "$top" config user.email t@t; git -C "$top" config user.name t; git -C "$top" config commit.gpgsign false   # a throwaway clone
# base: main with a stand-in for the long build
MAIN=74a0e8e8f0848851303a187f4bee09b98ed826fa
git -C "$top" worktree add -q --detach "$t/base" $MAIN
cat > "$t/base/tools/native-shell/build-combined.sh" <<S
#!/bin/bash
set -e
echo "config (union): stand-in"; apt-get install -y -q gcc make >/dev/null; sudo apt-get install -y make >/dev/null
[ -z "\${KCOMMIT:-}\${CROSS_COMPILE:-}" ]
K=\$HOME/oneli/linux-ncm; [ -d "\$K/.git" ]; [ ! -e "\$K/added-by-patch" ]; touch "\$K/added-by-patch"; mkdir -p "\$K/out"; echo "\$EXTRA_CONFIG" > "\$K/out/.config"
for p in \$EXTRA_PATCHES; do echo "applying \$p"; done
if [ -e $t/slow ]; then echo built > "\$K/out/first.o"; (exec -a compiler-stand-in sleep 300) & sleep 300; fi
[ ! -e $t/broken ] || { echo "error: stand-in"; exit 1; }
[ ! -e $t/resumed ] || [ -e "\$K/out/first.o" ]
python3 $here/test/fake-set.py "\$HOME/oneli/shell" camera $parts "$t/init"
S
git -C "$t/base" commit -qam "stand-in"; export BASE_COMMIT; BASE_COMMIT=$(git -C "$t/base" rev-parse HEAD)
# this machine plays the phone
mkdir -p "$t/bin"; echo 7.3.0-rc6-dpdiag-iris3-cover2-g6ae444199945-dirty > "$t/release"
printf '#!/bin/bash\n[ "$1" = -r ] && cat %s/release || /usr/bin/uname "$@"\n' "$t" > "$t/bin/uname"
printf '#!/bin/bash\n[ "$1" = --print-architecture ] && echo arm64 || /usr/bin/dpkg "$@"\n' > "$t/bin/dpkg"
printf '#!/bin/bash\n[ "${@: -1}" = "$(cat %s/absent 2>/dev/null)" ] && echo not-installed || echo installed\n' "$t" > "$t/bin/dpkg-query"; chmod +x "$t"/bin/*
export PATH="$t/bin:$PATH" MIN_FREE_GB=1
w=$t/work; i=$w/inputs/oneli; mkdir -p "$w/build" "$i/installed" "$i"/{dp-art2,gpufw,btfw,wififw}; echo x > "$i/dp-art2/kernel.config"
git -C "$top" show "$MAIN:tools/native-shell/init.c" > "$t/init.c"; (cd "$t" && gcc -static -O2 -Wall -Wno-format-truncation -o "$t/init" init.c 2>/dev/null)
python3 "$here/test/fake-set.py" "$i/installed" desktop "$parts" "$t/init" > /dev/null
ID=$(basename "$i"/installed/oneli-shell-*.img .img); ID=${ID#oneli-shell-}; (cd "$i/installed" && sha256sum *.img *.tar *.id > iris3-cover2.sha256)
seal() { (cd "$i" && find . -type f -exec sha256sum {} + | sort -k2) > "$w/inputs/SHA256SUMS"; }; seal
sed "s/ID=c67bb9ad/ID=$ID/" "$N" > "$t/nb"; mkdir -p "$t/x/tools/oneli-camera"; NB=$t/nb; sed -i "s|^here=.*pwd);|here=$top;|" "$NB"; chmod +x "$NB"
mkdir -p "$w/seed/linux-ncm" "$w/seed/shell"; git init -q "$w/seed/linux-ncm"; echo ok > "$w/seed/complete"
try() { local want=$1 text=$2 name=$3 out rc; shift 3; out=$("$@" 2>&1); rc=$?
  if [ $rc = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name: $(grep -m1 -- "$text" <<< "$out" | cut -c1-140)"; else bad=1; printf 'WRONG %s (status %s)\n%s\n' "$name" $rc "$(tail -15 <<< "$out")"; fi; }
is() { [ "$2" = "$3" ] && echo "ok    $1: $2" || { echo "WRONG $1: $2 instead of $3"; bad=1; }; }
gone() { [ -z "$(pgrep -f compiler-stand-in)" ] && echo "ok    $1" || { echo "WRONG $1: processes left"; bad=1; pkill -f compiler-stand-in; }; }
fresh() { rm -rf "$w"/build/*-*/ "$w/state"; git -C "$top" worktree prune; }

try 0 READY "ready" "$NB" check "$w"
echo flex > "$t/absent"; try 1 "not ready" "package missing" "$NB" check "$w"; try 1 "apt-get install.* flex" "package named" "$NB" check "$w"; rm "$t/absent"
echo 7.3.0-other > "$t/release"; try 1 "not ready" "another kernel is running" "$NB" build "$w"; echo 7.3.0-rc6-dpdiag-iris3-cover2-g6ae444199945-dirty > "$t/release"
echo y >> "$i/dp-art2/kernel.config"; try 1 "inputs changed" "input changed" "$NB" build "$w"; seal
try 1 "nothing to resume" "resume without a build" "$NB" build "$w" --resume; is state "$(cut -d' ' -f1 "$w/state")" failed; fresh
# stopped by the supervisor, then resumed
touch "$t/slow"; "$NB" build "$w" > "$t/out" 2>&1 & p=$!; for n in $(seq 60); do sleep 0.5; pgrep -f compiler-stand-in >/dev/null && break; done
is "state while building" "$(cut -d' ' -f1 "$w/state")" running; try 1 "no finished build" "export too early" "$NB" export "$w" "$t/exp"
kill -TERM $p; wait $p; is "status after SIGTERM" $? 20; is state "$(cut -d' ' -f1 "$w/state")" stopped; gone "no compiler left after the stop"
rm "$t/slow"; touch "$t/resumed"; try 1 "exists" "fresh build over a stopped one" "$NB" build "$w"
f=$(echo "$w"/build/*-*/started); cp "$f" "$t/boot"; echo other > "$f"; try 1 "restarted since" "resume after a restart of the phone" "$NB" build "$w" --resume; cp "$t/boot" "$f"
try 0 "RESULT: PASS" "resumed and verified" "$NB" build "$w" --resume; is state "$(cut -d' ' -f1 "$w/state")" "done"
try 0 "set in" "export" "$NB" export "$w" "$t/exp"; (cd "$t/exp" && sha256sum --quiet -c SHA256SUMS) || bad=1; is "exported files" "$(ls "$t/exp" | wc -l)" 8
sum=$(awk '/img$/ {print $1}' "$i/installed/iris3-cover2.sha256")
try 0 "fastboot boot" "exported set is accepted on its own" "$here/camset" boot "$t"/exp/camera-set-*.json --baseline "$i/installed/oneli-shell-$ID.img" "$sum"
rm "$t/resumed"; fresh; touch "$t/broken"; try 1 "build failed" "compiler error" "$NB" build "$w"; is state "$(cut -d' ' -f1 "$w/state")" failed; rm "$t/broken"
fresh; export CHANGE=bin/extra; try 1 "only in one ramdisk" "extra file in the ramdisk" "$NB" build "$w"; fresh; CHANGE=bin/dp-up; try 1 "does not change" "changed script in the ramdisk" "$NB" build "$w"; unset CHANGE
fresh; export DROP=qcom-camss; try 1 "all camera modules present" "receiver module missing" "$NB" build "$w"; unset DROP
fresh
# an installed image whose init came from another compiler
(cat "$t/init"; echo x) > "$t/init2"; rm -r "$i/installed"; python3 "$here/test/fake-set.py" "$i/installed" desktop "$parts" "$t/init2" > /dev/null; I2=$(basename "$i"/installed/*.img .img); I2=${I2#oneli-shell-}
(cd "$i/installed" && sha256sum *.img *.tar *.id > iris3-cover2.sha256); seal; sed "s/ID=$ID/ID=$I2/" "$NB" > "$t/nb2"; chmod +x "$t/nb2"; try 1 "init differs" "init from another compiler" "$t/nb2" build "$w"; is "nothing built" "$(ls "$w/build")" ""
echo 1 > "$i/installed/iris3-cover2.sha256"; seal; try 1 "no checksum" "no checksum for the installed image" "$t/nb2" check "$w"
try 1 "no Iris3-cover2" "older base" "$B" fc07972 HEAD "$t/w2" --evidence-only
try 1 "not as root\|as root" "recovery needs root" "$NB" recovery "$w" save
[ $bad = 0 ] && echo "ALL NATIVE BUILD CASES AS EXPECTED"; exit $bad
