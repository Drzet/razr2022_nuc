#!/bin/bash
# Build the oneli native RAM shell boot image on Lynx (WSL Ubuntu).
# Inputs: the TLMM producer artifact (exact kernel + modules that blinked),
# pinned BusyBox source.
# Output: ~/oneli/shell/oneli-shell.img
set -euo pipefail
KCOMMIT=c16cf8c8efab18142f931a9f703bf5281098691a
ART=${ART:?set ART to the unzipped TLMM producer artifact directory (contains release/)}
BB=busybox-1.36.1
BB_SHA=b8cc24c9574d809e7279c3be349795c5d5ceb6fdf19ca709f80cde50e47de314
HERE=$(cd "$(dirname "$0")" && pwd)
W=~/oneli/shell; mkdir -p "$W"; cd "$W"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
sudo apt-get install -y -q gcc-aarch64-linux-gnu libc6-dev-arm64-cross make gcc lz4 bzip2 zstd kmod python3 curl >/dev/null

echo "== kernel artifact"
[ -d "$ART/release" ] && ART="$ART/release"   # zip layout vs gh run download layout
[ -f "$ART/Image" ] || { echo "no Image in $ART"; exit 1; }
(cd "$ART" && sha256sum -c SHA256SUMS >/dev/null) || { echo "artifact SHA256SUMS FAILED"; exit 1; }
echo "artifact SHA256SUMS OK"
cp "$ART/Image" Image
REL=$(cat "$ART/kernel.release"); echo "kernel release $REL"

echo "== gadget modules (exact producer modules.tar.zst)"
rm -rf mods && mkdir mods && tar --zstd -xf "$ART/modules.tar.zst" -C mods
for m in libcomposite u_serial usb_f_acm; do
  f=$(find mods -name "$m.ko*" | head -1); [ -n "$f" ] || { echo "missing $m"; exit 1; }
  case "$f" in *.zst) zstd -qdf "$f" -o "$m.ko";; *.xz) xz -dc "$f" > "$m.ko";; *) cp "$f" "$m.ko";; esac
  v=$(modinfo -F vermagic "./$m.ko" | cut -d' ' -f1); echo "$m vermagic $v"
  [ "$v" = "$REL" ] || { echo "RELEASE MISMATCH $v != $REL"; exit 1; }
done

echo "== busybox"
[ -f $BB.tar.bz2 ] || curl -fsSLO https://busybox.net/downloads/$BB.tar.bz2
echo "$BB_SHA  $BB.tar.bz2" | sha256sum -c -
[ -d $BB ] || tar xjf $BB.tar.bz2
make -s -C $BB defconfig
sed -i -e 's/^# CONFIG_STATIC is not set/CONFIG_STATIC=y/' -e 's/^CONFIG_TC=y/# CONFIG_TC is not set/' $BB/.config
make -s -C $BB -j$(nproc) busybox CROSS_COMPILE=aarch64-linux-gnu-

echo "== init"
aarch64-linux-gnu-gcc -static -O2 -Wall -Wno-format-truncation -o init "$HERE/init.c"

echo "== ramdisk"
cat > list <<L
dir /bin 0755 0 0
dir /dev 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/null 0666 0 0 c 1 3
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /etc 0755 0 0
dir /lib 0755 0 0
dir /lib/modules 0755 0 0
file /init $W/init 0755 0 0
file /bin/busybox $W/$BB/busybox 0755 0 0
slink /bin/sh busybox 0777 0 0
file /lib/modules/libcomposite.ko $W/libcomposite.ko 0644 0 0
file /lib/modules/u_serial.ko $W/u_serial.ko 0644 0 0
file /lib/modules/usb_f_acm.ko $W/usb_f_acm.ko 0644 0 0
L
[ -f gen_init_cpio.c ] || curl -fsSLo gen_init_cpio.c https://raw.githubusercontent.com/Drzet/linux/$KCOMMIT/usr/gen_init_cpio.c
gcc -O2 -o gen_init_cpio gen_init_cpio.c; GEN=./gen_init_cpio
$GEN list > ramdisk.cpio
lz4 -l -9 -f ramdisk.cpio ramdisk.lz4 >/dev/null
ls -l ramdisk.cpio ramdisk.lz4

echo "== boot image"
python3 "$HERE/pack-v4.py" Image ramdisk.lz4 oneli-shell.img
echo "DONE: $W/oneli-shell.img"
