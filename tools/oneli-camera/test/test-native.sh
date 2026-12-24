#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# native-build and build-set with a stand-in for the kernel build: stop, resume,
# restart in between, missing packages, changed inputs, recovery set, final checks.
#   test-native.sh PARTS_DIR GEN_INIT_CPIO_C
#   PARTS_DIR: desktop.config desktop.dtb camera.config camera.dtb
set -uo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); top=$(cd "$here/../.." && pwd); parts=$(realpath "$1"); GEN=$(realpath "$2")
[ "$(id -u)" = 0 ] || [ -n "${IN_CLONE:-}" ] || { echo "run as root: it tests in a clone as an ordinary user"; exit 2; }
[ "$(id -u)" != 0 ] || { u=${TEST_USER:-nobody}; t=$(mktemp -d); chmod 755 "$t"; git -c safe.directory='*' clone -q "$top" "$t/repo"; cp -r "$parts" "$t/parts"; cp "$GEN" "$t/gen.c"
  chown -R "$u" "$t"; [ -z "$(git -C "$top" status --porcelain -- tools)" ] || echo "note: only committed files are tested"
  # the recovery check runs as root, on copies
  r=$t/rec; mkdir -p "$r/inputs/oneli/installed" "$r/m/7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty" "$r/m/other"; echo image > "$r/inputs/oneli/installed/oneli-shell-$(echo image | sha256sum | cut -c1-8).img"; (cat "$r"/inputs/oneli/installed/*.img; echo rest) > "$r/boot"; echo 1 > "$r/m/other/a.ko"
  (cd "$r/inputs/oneli/installed" && sha256sum *.img > iris3-cover3.sha256); export BOOT_A=$r/boot MODDIR=$r/m; q() { "$here/native-build" recovery "$r" "$1" 2>&1 | tail -1; }
  a=$(q save); b=$(q check); echo 2 > "$r/m/other/a.ko"; c=$(q check); echo 1 > "$r/m/other/a.ko"; echo Image > "$r/boot"; d=$(q check); e=$(q save); unset BOOT_A MODDIR
  [[ $b == PASS* && $c == *changed && $d == *changed && $e == *"does not hold"* ]] && echo "ok    recovery set: unchanged, changed module, changed boot_a, wrong boot_a" || echo "WRONG recovery: $a | $b | $c | $d | $e"
  runuser -u "$u" -- env IN_CLONE=1 HOME="$t" TMPDIR="$t" bash "$t/repo/tools/oneli-camera/test/test-native.sh" "$t/parts" "$t/gen.c"; rc=$?; rm -rf "$t"; exit $rc; }
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; bad=0; N=$here/native-build; B=$here/build-set
git -C "$top" config user.email t@t; git -C "$top" config user.name t; git -C "$top" config commit.gpgsign false   # a throwaway clone
# base: main with a stand-in for the long build
MAIN=9216531065315fbc4fcbaf0b2bb0bc12e5bfc723
git -C "$top" worktree add -q --detach "$t/base" $MAIN
L=$t/base/tools/native-shell/build-lynx.sh; tail -n +"$(grep -nxF 'echo "== dropbear $DB_TAG"' "$L" | cut -d: -f1)" "$L" > "$t/tail"
cat > "$L" <<S
#!/bin/bash
set -euo pipefail
echo "config (union): stand-in"; apt-get install -y -q gcc make >/dev/null; sudo apt-get install -y make >/dev/null
[ "\$KCOMMIT" = 6ae444199945eae07c5e3dccec9b9e6ed33e8dd1 ] && [ "\$BASE" = union ]
K=\$HOME/oneli/linux-ncm; [ -d "\$K/.git" ]; [ ! -e "\$K/added-by-patch" ]; touch "\$K/added-by-patch"; mkdir -p "\$K/out"; echo "\$EXTRA_CONFIG" > "\$K/out/.config"
for p in \$PATCHES; do echo "applying \$p"; done
if [ -e $t/slow ]; then echo built > "\$K/out/first.o"; (exec -a compiler-stand-in sleep 300) & sleep 300; fi
[ ! -e $t/broken ] || { echo "error: stand-in"; exit 1; }
[ ! -e $t/resumed ] || [ -e "\$K/out/first.o" ]
python3 $here/test/fake-set.py camera "\$HOME/oneli/shell" $parts
S
echo "touch $t/reached; exit 9   # must never run" > "$t/never"; { head -1 "$t/tail"; cat "$t/never"; } >> "$L"
git -C "$t/base" commit -qam "stand-in"; export BASE_COMMIT; BASE_COMMIT=$(git -C "$t/base" rev-parse HEAD)
# this machine plays the phone
mkdir -p "$t/bin"; echo 7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty > "$t/release"
printf '#!/bin/bash\n[ "$1" = -r ] && cat %s/release || /usr/bin/uname "$@"\n' "$t" > "$t/bin/uname"
printf '#!/bin/bash\n[ "$1" = --print-architecture ] && echo arm64 || /usr/bin/dpkg "$@"\n' > "$t/bin/dpkg"
printf '#!/bin/bash\n[ "${@: -1}" = "$(cat %s/absent 2>/dev/null)" ] && echo not-installed || echo installed\n' "$t" > "$t/bin/dpkg-query"; chmod +x "$t"/bin/*
export PATH="$t/bin:$PATH" MIN_FREE_GB=1
w=$t/work; i=$w/inputs/oneli; mkdir -p "$w/build" "$i/installed" "$i"/dp-art2; echo x > "$i/dp-art2/kernel.config"
echo "an init with another C library" > "$t/init"; git init -q "$t/linux"; mkdir "$t/linux/usr"; cp "$GEN" "$t/linux/usr/gen_init_cpio.c"; git -C "$t/linux" add -A; git -C "$t/linux" -c user.name=t -c user.email=t@t -c commit.gpgsign=false commit -qm x
fake() { python3 "$here/test/fake-set.py" desktop "$1" "$parts" "$t/init" "$t/linux" "$top/tools/native-shell/pack-v4.py"; }; fake "$i/installed"
ID=$(basename "$i"/installed/oneli-shell-*.img .img); ID=${ID#oneli-shell-}; (cd "$i/installed" && sha256sum *.img *.tar *.id > iris3-cover3.sha256)
seal() { (cd "$i" && find . -type f -exec sha256sum {} + | sort -k2) > "$w/inputs/SHA256SUMS"; }; seal
cp "$N" "$t/nb"; mkdir -p "$t/x/tools/oneli-camera"; NB=$t/nb; sed -i "s|^here=.*pwd);|here=$top;|" "$NB"; chmod +x "$NB"
mkdir -p "$w/seed"; cp -a "$t/linux" "$w/seed/linux-ncm"; echo ok > "$w/seed/complete"
try() { local want=$1 text=$2 name=$3 out rc; shift 3; out=$("$@" 2>&1); rc=$?
  if [ $rc = "$want" ] && grep -q -- "$text" <<< "$out"; then echo "ok    $name: $(grep -m1 -- "$text" <<< "$out" | cut -c1-140)"; else bad=1; printf 'WRONG %s (status %s)\n%s\n' "$name" $rc "$(tail -15 <<< "$out")"; fi; }
is() { [ "$2" = "$3" ] && echo "ok    $1: $2" || { echo "WRONG $1: $2 instead of $3"; bad=1; }; }
gone() { [ -z "$(pgrep -u "$(id -u)" -f ^compiler-stand)" ] && echo "ok    $1" || { echo "WRONG $1: processes left"; bad=1; pkill -u "$(id -u)" -f ^compiler-stand; }; }
fresh() { rm -rf "$w"/build/*-*/ "$w/state"; git -C "$top" worktree prune; }

try 0 READY "ready" "$NB" check "$w"
echo flex > "$t/absent"; try 1 "not ready" "package missing" "$NB" check "$w"; try 1 "apt-get install.* flex" "package named" "$NB" check "$w"; rm "$t/absent"
echo 7.3.0-other > "$t/release"; try 1 "not ready" "another kernel is running" "$NB" build "$w"; echo 7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty > "$t/release"
echo y >> "$i/dp-art2/kernel.config"; try 1 "inputs changed" "input changed" "$NB" build "$w"; seal
try 1 "nothing to resume" "resume without a build" "$NB" build "$w" --resume; is state "$(cut -d' ' -f1 "$w/state")" failed; fresh
# stopped by the supervisor, then resumed
touch "$t/slow"; "$NB" build "$w" > "$t/out" 2>&1 & p=$!; for n in $(seq 60); do sleep 0.5; pgrep -u "$(id -u)" -f ^compiler-stand >/dev/null && break; done
is "state while building" "$(cut -d' ' -f1 "$w/state")" running; try 1 "no finished build" "export too early" "$NB" export "$w" "$t/exp"
kill -TERM $p; wait $p; is "status after SIGTERM" $? 20; is state "$(cut -d' ' -f1 "$w/state")" stopped; gone "no compiler left after the stop"
rm "$t/slow"; touch "$t/resumed"; try 1 "exists" "fresh build over a stopped one" "$NB" build "$w"
f=$(echo "$w"/build/*-*/started); cp "$f" "$t/boot"; echo other > "$f"; try 1 "restarted since" "resume after a restart of the phone" "$NB" build "$w" --resume; cp "$t/boot" "$f"
try 0 "RESULT: PASS" "resumed and verified" "$NB" build "$w" --resume; is state "$(cut -d' ' -f1 "$w/state")" "done"
try 0 "set in" "export" "$NB" export "$w" "$t/exp"; (cd "$t/exp" && sha256sum --quiet -c SHA256SUMS) || bad=1; is "exported files" "$(ls "$t/exp" | wc -l)" 8
sum=$(awk '/img$/ {print $1}' "$i/installed/iris3-cover3.sha256")
try 0 "fastboot boot" "exported set is accepted on its own" "$here/camset" boot "$t"/exp/camera-set-*.json --baseline "$i/installed/oneli-shell-$ID.img" "$sum"
# the same finished files again, without a build: as on 24 December, no pahole on the building machine
rm "$t/resumed"; fresh; cp "$parts/camera.config" "$t/cfg"; sed -i '/^CONFIG_PAHOLE_/d; $a CONFIG_PAHOLE_VERSION=0' "$parts/camera.config"
try 0 "without effect" "other pahole, BTF off" "$NB" build "$w"
echo "failed 1" > "$w/state"; try 1 "no finished build" "export of a failed state" "$NB" export "$w" "$t/exp2"
rm "$t"/work/build/*/home/oneli/shell/camera-set-*.json; before=$(find "$w"/build/*/home/oneli/linux-ncm/out -type f -exec stat -c '%n %Y' {} + | md5sum)
try 0 "RESULT: PASS" "recheck" "$NB" recheck "$w"; is state "$(cut -d' ' -f1 "$w/state")" "done"; is "nothing compiled" "$(find "$w"/build/*/home/oneli/linux-ncm/out -type f -exec stat -c '%n %Y' {} + | md5sum)" "$before"
try 0 "set in" "export after the recheck" "$NB" export "$w" "$t/exp2"; is "says how it was checked" "$(grep -c "checked again" "$t/exp2/checked.txt")" 1
f=$(ls "$w"/build/*/home/oneli/shell/oneli-shell-*.img); cp "$f" "$t/k"; printf x >> "$f"; try 1 "does not pass" "recheck of a changed image" "$NB" recheck "$w"; cp "$t/k" "$f"
echo "# x" >> "$top/tools/native-shell/camera/options-desktop.sh"; try 1 "local changes" "recheck with local changes" "$NB" recheck "$w"
git -C "$top" commit -qam "other recipe"; try 1 "Build again" "recheck with another recipe" "$NB" recheck "$w"; git -C "$top" reset -q --hard HEAD~1
echo "# checks only" >> "$top/tools/oneli-camera/README.md"; git -C "$top" commit -qam "newer checks"; try 0 "RESULT: PASS" "recheck from a newer commit" "$NB" recheck "$w"; git -C "$top" reset -q --hard HEAD~1
# several differences are named in one run
sed 's/^CONFIG_VIDEO_QCOM_IRIS=m/# x/; s/^CONFIG_I2C_CHARDEV=y/CONFIG_I2C_CHARDEV=m/' "$t/cfg" > "$parts/camera.config"; fresh; out=$("$NB" build "$w" 2>&1); is "both named" "$(grep "^  STOP: unexpected settings" <<< "$out")" "  STOP: unexpected settings: CONFIG_I2C_CHARDEV CONFIG_VIDEO_QCOM_IRIS"; is "went on to the ramdisk" "$(grep -c "^ramdisk$" <<< "$out")" 1
(sed '/^CONFIG_PAHOLE_/d' "$t/cfg"; echo CONFIG_DEBUG_INFO_BTF=y) > "$parts/camera.config"; fresh; try 1 "CONFIG_PAHOLE_VERSION" "pahole differs with BTF on" "$NB" build "$w"
cp "$t/cfg" "$parts/camera.config"; fresh; touch "$t/broken"; try 1 "build failed" "compiler error" "$NB" build "$w"; is state "$(cut -d' ' -f1 "$w/state")" failed; rm "$t/broken"
fresh; export EXTRA_BOOT=qcom-camss; try 1 "STOP" "camera module in the ramdisk" "$NB" build "$w"; unset EXTRA_BOOT
fresh; export DROP=qcom-camss; try 1 "all camera modules present" "receiver module missing" "$NB" build "$w"; unset DROP
fresh
# make-image on its own
M=$here/make-image; I=$i/installed/oneli-shell-$ID.img; P=$top/tools/native-shell/pack-v4.py
try 0 "without a difference" "installed ramdisk taken apart and rebuilt" "$M" --roundtrip "$I" "$t/linux"
part() { rm -rf "$t/sh"; python3 "$here/test/fake-set.py" camera "$t/sh/shell" "$parts" > /dev/null; }
part; try 0 "DONE:" "image from the parts" "$M" "$I" "$t/sh/shell" "$t/linux" "$P"
N1=$(ls "$t"/sh/shell/oneli-shell-*.img); python3 - "$M" "$I" "$N1" <<'PY' || bad=1
import sys
g = {}; exec(open(sys.argv[1]).read().rsplit("\nmain(sys.argv", 1)[0], g)
a, b = (g["entries"](g["parts"](x)[1]) for x in sys.argv[2:])
n = lambda e: [x[0].replace("camera3-", "") for x in e]
assert n(a) == n(b), "order or names"; assert [x[1:5] for x in a] == [x[1:5] for x in b], "modes"
d = {x[0]: x[5] for x in b}; assert d["init"] == b"an init with another C library\n" and b"20:01:02" in d["bin/busybox"] and b"camera3" in d["lib/modules/onelifb.ko"]
print("ok    order, modes, init and busybox as installed, all modules new")
PY
part; rm "$t/sh/shell/onelifb.ko"; try 1 "onelifb.ko" "splash module missing" "$M" "$I" "$t/sh/shell" "$t/linux" "$P"
part; head -c 100 "$I" > "$t/cut.img"; try 1 "" "cut-off installed image" "$M" "$t/cut.img" "$t/sh/shell" "$t/linux" "$P"
cp "$I" "$t/keep.img"; printf x >> "$I"; seal; try 1 "SHA-256" "installed image changed" "$NB" build "$w"; is "nothing built" "$(ls "$w/build")" ""; cp "$t/keep.img" "$I"; seal
is "ramdisk part of the shared script never ran" "$(ls "$t/reached" 2>/dev/null)" ""
B2=$BASE_COMMIT; sed -i 's/^echo "== dropbear .*/echo "== dropbear"/' "$L"; git -C "$t/base" commit -qam "other script"; BASE_COMMIT=$(git -C "$t/base" rev-parse HEAD); try 1 "not the one this recipe" "shared script changed" "$NB" build "$w"; BASE_COMMIT=$B2
echo 1 > "$i/installed/iris3-cover3.sha256"; seal; try 1 "no checksum" "no checksum for the installed image" "$NB" check "$w"
try 1 "no Iris3-cover3" "older base" "$B" fc07972 HEAD "$t/w2" none none
try 1 "not as root\|as root" "recovery needs root" "$NB" recovery "$w" save
[ $bad = 0 ] && echo "ALL NATIVE BUILD CASES AS EXPECTED"; exit $bad
