#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
export LC_ALL=C SOURCE_DATE_EPOCH=1791676800 KCONFIG_NOTIMESTAMP=1
src="$(cd "$(dirname "$0")/../dp-toolkit" && pwd)"
session="$(cd "$(dirname "$0")" && pwd)"
prior="$(realpath "$1")"
toolkit="$(realpath "$2")"
acm="$(realpath "$3")"
out="$(realpath -m "$4")"
test ! -e "$out"
test "$(git -C "$prior" rev-parse HEAD)" = 03dcddf972a6e9e1c97abfc30c6e281d016811d3
echo "f1a62694ce4ce816d8a238943db8ae4047acb49165b8ab79474a8d2998606627  $toolkit" | sha256sum -c -
echo "e7024fa09d8052010bfd962d21e72780991b9b537871ed9dc4e72e491f2babdb  $acm" | sha256sum -c -
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$out" "$work/overlay" "$work/toolkit" "$work/acm"
unzip -q "$toolkit" -d "$work/toolkit"
(cd "$work/toolkit" && sha256sum -c SHA256SUMS)
tar -xf "$work/toolkit/dp-toolkit.tar" -C "$work/overlay"
unzip -q "$acm" -d "$work/acm"
(cd "$work/acm" && sha256sum -c SHA256SUMS)
mkdir -p "$work/overlay/oneli-descriptor-modules" "$work/overlay/bin"
for m in libcomposite u_serial usb_f_acm; do
    install -m 0644 "$work/acm/modules/$m.ko" "$work/overlay/oneli-descriptor-modules/"
done
# Prior partial shell derivation is completed by this adapter, not replaced
# by a new independent PID1 implementation.
d="$prior/userspace/n1-native-shell"
python3 "$d/derive.py" | tee "$out/derive.log"
cp "$src/session-policy.h" "$src/shell-linux.h" "$d/"
python3 "$prior/userspace/adapter-status/configure-release.py" "$d/kernel.release" "$d"
flags=(-std=c11 -Os -Wall -Wextra -Werror -fno-ident -fno-pie -ffunction-sections -fdata-sections -fstack-protector-strong -static -no-pie -Wl,--gc-sections,--build-id=none)
aarch64-linux-gnu-gcc "${flags[@]}" -I"$d" "$d/init.c" -o "$work/init"
aarch64-linux-gnu-gcc "${flags[@]}" -I"$d" "$d/init.c" -o "$work/init2"
cmp "$work/init" "$work/init2"
install -m 0755 "$work/init" "$work/overlay/init"
aarch64-linux-gnu-readelf -h -l "$work/init" > "$out/init.elf.txt"
grep -q AArch64 "$out/init.elf.txt"
! grep -q INTERP "$out/init.elf.txt"
gcc -std=c11 -Wall -Wextra -Werror "$session/session-test.c" -o "$work/session-host"
aarch64-linux-gnu-gcc -static -std=c11 -Wall -Wextra -Werror "$session/session-test.c" -o "$work/session-arm"
"$work/session-host" | tee "$out/session-host.log"
qemu-aarch64 "$work/session-arm" | tee "$out/session-arm.log"
# Reuse the exact earlier working source version and published SHA from
# tools/native-shell/build-lynx.sh at 8370ef414e615023805eb10610b3da2e907855d7.
bb=busybox-1.36.1
curl --fail --location --retry 2 --max-time 120 "https://busybox.net/downloads/$bb.tar.bz2" -o "$out/$bb.tar.bz2"
echo "b8cc24c9574d809e7279c3be349795c5d5ceb6fdf19ca709f80cde50e47de314  $out/$bb.tar.bz2" | sha256sum -c -
tar -xjf "$out/$bb.tar.bz2" -C "$work"
make -s -C "$work/$bb" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig > "$out/busybox-config.log" 2>&1
sed -i -e 's/^# CONFIG_STATIC is not set/CONFIG_STATIC=y/' -e 's/^CONFIG_TC=y/# CONFIG_TC is not set/' "$work/$bb/.config"
make -s -C "$work/$bb" -j2 ARCH=arm64 busybox CROSS_COMPILE=aarch64-linux-gnu- > "$out/busybox-build.log" 2>&1
install -m 0755 "$work/$bb/busybox" "$work/overlay/bin/busybox"
ln -s busybox "$work/overlay/bin/sh"
cp "$work/$bb/.config" "$out/busybox.config"
install -m 0644 "$work/$bb/LICENSE" "$work/overlay/opt/oneli-dp/licenses/BusyBox-LICENSE"
qemu-aarch64 "$work/$bb/busybox" --list > "$out/busybox-applets.txt"
for a in sh ash setsid timeout head tail cat date sleep mkdir rmdir rm dmesg ip ls ps top free uname id; do grep -Fxq "$a" "$out/busybox-applets.txt"; done
sudo qemu-aarch64 "$work/$bb/busybox" sh -c 'test "$(id -u)" = 0; test "$(id -g)" = 0; echo ARM64_ROOT_SHELL_PASS' | tee "$out/root-shell.log"
# Preserve the first toolkit as an independently reusable artifact. Change
# only its collector script to consume the new explicit exit marker.
python3 - "$work/overlay/opt/oneli-dp/bin/dp-capture" <<'PY'
import pathlib,sys
p=pathlib.Path(sys.argv[1]);s=p.read_text()
a='while [ "$(uptime_seconds)" -lt "$end" ]; do'
b='while [ "$(uptime_seconds)" -lt "$end" ] && [ ! -f "$RUN/exit-requested" ]; do'
assert s.count(a)==1
s=s.replace(a,b)
a='"$BB" timeout -s TERM "$((hold+2))"'
b='"$BB" timeout -s TERM -k 2 "$((hold+2))"'
assert s.count(a)==1
p.write_text(s.replace(a,b))
PY
install -m 0755 "$src/dp-exit" "$work/overlay/opt/oneli-dp/bin/dp-exit"
sh -n "$work/overlay/opt/oneli-dp/bin/dp-capture"
sh -n "$src/dp-exit"
python3 - "$work/overlay/opt/oneli-dp/bin" <<'PY'
import pathlib,shutil,subprocess,tempfile,time,sys
with tempfile.TemporaryDirectory() as temp:
    root=pathlib.Path(temp)
    bindir=root/"bin";bindir.mkdir()
    script=bindir/"dp-capture"
    shutil.copy2(pathlib.Path(sys.argv[1])/"dp-capture",script)
    (root/"sys/class/drm").mkdir(parents=True)
    cmd=[str(script),"--fixture",str(root)]
    start=time.monotonic()
    subprocess.run(cmd+["30"],check=True,timeout=7)
    (root/"run/exit-requested").touch()
    until=start+12
    while not (root/"run/finished").exists():
        assert time.monotonic()<until,"explicit capture exit timed out"
        time.sleep(.1)
    assert not (root/"run/active").exists()
    print("COLLECTOR_EXPLICIT_EXIT_PASS")
PY
mkdir "$out/generated" "$out/toolkit-evidence"
cp "$d/"{*.h,*.c,kernel.release,derive.py,expected-release.txt} "$out/generated/"
cp "$work/toolkit/"{manifest.json,fixtures.log,environment.txt,SHA256SUMS} "$out/toolkit-evidence/"
cp "$session/session-test.c" "$session/build.sh" "$out/"
python3 - "$work/overlay" "$out/manifest.json" <<'PY'
import hashlib,json,pathlib,stat,sys
root=pathlib.Path(sys.argv[1])
entries=[]
for p in sorted(root.rglob("*")):
    e={"path":str(p.relative_to(root)),"uid":0,"gid":0,"mode":format(stat.S_IMODE(p.lstat().st_mode),"04o")}
    if p.is_symlink():
        e.update(type="symlink",target=p.readlink().as_posix())
    elif p.is_file():
        e.update(type="file",bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    else:
        assert p.is_dir()
        e["type"]="directory"
    entries.append(e)
manifest={"schema":"oneli-dp-base-consumer-v1","release":"7.3.0-rc6-uartdiag-gc16cf8c8efab",
          "kernel_commit":"c16cf8c8efab18142f931a9f703bf5281098691a","producer_artifact":17033697085,
          "prior_acm_artifact":17042305850,"toolkit_artifact":17092742436,
          "session_ms":570000,"cleanup_ms":597000,"recovery_ms":600000,
          "requires_dp_kernel_rebinding":True,"entries":entries}
pathlib.Path(sys.argv[2]).write_text(json.dumps(manifest,indent=2)+"\n")
for e in entries:
    if e.get("type")=="file":print(e["sha256"],e["bytes"],e["path"])
PY
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime=@1791676800 -C "$work/overlay" -cf "$out/consumer-overlay.tar" bin init oneli-descriptor-modules opt
tar -tvf "$out/consumer-overlay.tar" > "$out/archive-layout.txt"
cd "$out"
find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
sha256sum -c SHA256SUMS
cat SHA256SUMS
