#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Release image from a clean host, repository inputs only. Never flashes.
#   build-release.sh [NAME]       NAME defaults to oneli-a1; result in ./out
# ./out-rescue gets the lab twin with the same kernel and modules, started with
# "oneli.shell": a RAM shell with root access over USB, for recovery only.
# A fresh NAME per release keeps the old and new module sets side by side on the
# phone, so the way back needs only boot_a. build-combined.sh is used unchanged.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); N=$(cd "$here/../.." && pwd); NAME=${1:-oneli-a1}
[[ "$NAME" =~ ^[a-z0-9.-]+$ ]] || { echo "STOP: bad name"; exit 2; }
[ ! -e ~/oneli ] || { echo "STOP: ~/oneli exists. A release needs a clean host, stale firmware there would be packed"; exit 1; }
[ ! -e out ] && [ ! -e out-rescue ] || { echo "STOP: ./out or ./out-rescue exists"; exit 1; }
[ -z "$(git -C "$N" status --porcelain -- .)" ] || { echo "STOP: checkout has local changes"; exit 1; }
mkdir -p out out-rescue ~/oneli
# Fetch everything single-sourced before the long compile. build-lynx.sh keeps
# files it finds. Ubuntu's original archive is the same file as busybox.net's.
W=~/oneli/shell; mkdir -p "$W"; bb=busybox-1.36.1.tar.bz2; ok=0
for u in https://busybox.net/downloads/$bb http://archive.ubuntu.com/ubuntu/pool/main/b/busybox/busybox_1.36.1.orig.tar.bz2; do
  curl -fsSL --retry 3 --max-time 120 -o "$W/$bb" "$u" && echo "b8cc24c9574d809e7279c3be349795c5d5ceb6fdf19ca709f80cde50e47de314  $W/$bb" | sha256sum -c - && { ok=1; break; }
  echo "no usable BusyBox source from ${u%%/pool*}"
done
[ $ok = 1 ] || { echo "STOP: BusyBox source not available"; exit 1; }
K=$(sed -n 's/^export KCOMMIT=//p' "$N/build-combined.sh")
curl -fsSL --retry 5 -o "$W/gen_init_cpio.c" "https://raw.githubusercontent.com/Drzet/linux/$K/usr/gen_init_cpio.c"
bash "$here/producer/stage-producer.sh" --config-only ~/oneli/dp-art2
bash "$here/stage-firmware.sh" ~/oneli
export LC_ALL=C TZ=UTC KBUILD_BUILD_USER=oneli KBUILD_BUILD_HOST=release KBUILD_BUILD_VERSION=1
SOURCE_DATE_EPOCH=$(git -C "$N" log -1 --format=%ct); export SOURCE_DATE_EPOCH
KBUILD_BUILD_TIMESTAMP=$(date -u -d "@$SOURCE_DATE_EPOCH"); export KBUILD_BUILD_TIMESTAMP
export RELEASE=1 BASE=union TRIM=1 EXTRA_PATCHES="" EXTRA_CONFIG="CONFIG_LOCALVERSION=\"-$NAME\""
unset DEBIAN_TAR RD_COMP KCOMMIT PATCHES
bash "$N/build-combined.sh"
IMG=$(ls "$W"/oneli-shell-*.img); TAR=$(ls "$W"/modules-*.tar)
cp "$IMG" "$TAR" "${TAR%.tar}.id" out/
cp ~/oneli/linux-ncm/out/.config out/kernel.config
cp -r ~/oneli/firmware-notices out/
mkdir out/sources; cp "$W/$bb" out/sources/     # GPL source kept with the binary
git -C "$N" rev-parse HEAD > out/source-commit
aarch64-linux-gnu-gcc --version 2>/dev/null | head -1 > out/compiler || gcc --version | head -1 > out/compiler
rc=0; python3 "$here/check-release.py" image "$IMG" "$TAR" --init "$W/init" --manifest out/manifest.json | tee out/check.txt || rc=$?
(cd out; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
echo "== rescue twin"
mv "$IMG" "$W/release.img"
RELEASE=0 bash "$N/build-combined.sh"
R=$(realpath out-rescue)/oneli-rescue-$NAME.img
python3 "$N/pack-v4.py" "$W/Image" "$W/ramdisk.lz4" "$R" oneli.shell
python3 "$here/check-release.py" image "$R" "$TAR" --profile lab | tee out-rescue/check.txt || rc=$?
python3 "$here/check-release.py" pair out/oneli-shell-*.img "$TAR" "$R" "$TAR" | tee -a out-rescue/check.txt || rc=$?
(cd out-rescue; sha256sum ./*.img > SHA256SUMS; cat SHA256SUMS)
[ -z "${GITHUB_ACTIONS:-}" ] || echo "::notice::rescue twin $(cut -c1-64 out-rescue/SHA256SUMS), $(grep -E '^(PASS|FAIL):' out-rescue/check.txt | tr '\n' ' ')$(grep -c 'identical kernel' out-rescue/check.txt) identical kernel"
[ -z "${GITHUB_ACTIONS:-}" ] || echo "::notice::release image $(sha256sum "$W/release.img" | cut -c1-64), modules $(sha256sum "$TAR" | cut -c1-64), stamp $(cat "${TAR%.tar}.id"), $(tail -1 out/check.txt)"
exit $rc
