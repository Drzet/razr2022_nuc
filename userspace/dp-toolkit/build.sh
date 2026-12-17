#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
export LC_ALL=C
src="$(cd "$(dirname "$0")" && pwd)"
out="$(realpath -m "$1")"
test ! -e "$out"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/host" "$work/arm" "$work/rebuild" "$out" "$work/overlay/opt/oneli-dp/"{bin,licenses}
flags=(-std=c11 -O2 -Wall -Wextra -Werror -fno-ident -fno-pie -static -no-pie -Wl,--build-id=none)
for name in dp-edid dp-pattern; do
    gcc -I/usr/include/libdrm -I/usr/include/drm "${flags[@]}" "$src/$name.c" -o "$work/host/$name"
    for target in arm rebuild; do
        aarch64-linux-gnu-gcc -I/usr/include/libdrm "${flags[@]}" "$src/$name.c" -o "$work/$target/$name"
    done
    cmp "$work/arm/$name" "$work/rebuild/$name"
    aarch64-linux-gnu-readelf -h -l "$work/arm/$name" > "$out/$name.elf.txt"
    grep -q 'AArch64' "$out/$name.elf.txt"
    ! grep -q INTERP "$out/$name.elf.txt"
    install -m 0755 "$work/arm/$name" "$work/overlay/opt/oneli-dp/bin/"
done
sh -n "$src/dp-capture"
sh -n "$src/dp-report"
python3 "$src/test.py" "$work/host" "$work/arm" | tee "$out/fixtures.log"
install -m 0755 "$src/dp-capture" "$src/dp-report" "$work/overlay/opt/oneli-dp/bin/"
install -m 0644 /usr/share/common-licenses/GPL-2 "$work/overlay/opt/oneli-dp/licenses/GPL-2"
# Exact source, test and command records retained alongside the binary overlay.
mkdir "$out/source"
cp "$src/"{*.c,*.py,*.sh,dp-capture,dp-report} "$out/source/"
{
    git rev-parse HEAD
    aarch64-linux-gnu-gcc --version
    qemu-aarch64 --version
    dpkg-query -W gcc-aarch64-linux-gnu gcc-13-aarch64-linux-gnu libc6-dev-arm64-cross binutils-aarch64-linux-gnu libdrm-dev busybox-static qemu-user
    sha256sum /usr/include/libdrm/{drm.h,drm_mode.h}
} > "$out/environment.txt"
python3 - "$work/overlay" "$out/manifest.json" <<'PY'
import hashlib,json,pathlib,stat,sys
root=pathlib.Path(sys.argv[1])
entries=[]
for p in sorted(root.rglob("*")):
    e={"path":str(p.relative_to(root)),"uid":0,"gid":0,"mode":format(stat.S_IMODE(p.stat().st_mode),"04o")}
    if p.is_file():
        e.update(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    else:
        assert p.is_dir()
        e["type"]="directory"
    entries.append(e)
pathlib.Path(sys.argv[2]).write_text(json.dumps({"schema":"oneli-dp-toolkit-overlay-v1","kernel_binding":None,"requires_existing_qualified_shell":True,"entries":entries},indent=2)+"\n")
PY
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime=@1791676800 -C "$work/overlay" -cf "$out/dp-toolkit.tar" opt
tar -tvf "$out/dp-toolkit.tar" > "$out/archive-layout.txt"
cd "$out"
find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
sha256sum -c SHA256SUMS
cat SHA256SUMS
