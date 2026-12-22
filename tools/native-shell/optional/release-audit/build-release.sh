#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Release image from a clean host, repository inputs only. Never flashes.
#   build-release.sh [NAME]       NAME defaults to oneli-a1; result in ./out
# A fresh NAME per release keeps the old and new module sets side by side on the
# phone, so the way back needs only boot_a. build-combined.sh is used unchanged.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); N=$(cd "$here/../.." && pwd); NAME=${1:-oneli-a1}
[[ "$NAME" =~ ^[a-z0-9.-]+$ ]] || { echo "STOP: bad name"; exit 2; }
[ ! -e ~/oneli ] || { echo "STOP: ~/oneli exists. A release needs a clean host, stale firmware there would be packed"; exit 1; }
[ ! -e out ] || { echo "STOP: ./out exists"; exit 1; }
[ -z "$(git -C "$N" status --porcelain -- .)" ] || { echo "STOP: checkout has local changes"; exit 1; }
mkdir -p out ~/oneli
bash "$here/producer/stage-producer.sh" --config-only ~/oneli/dp-art2
bash "$here/stage-firmware.sh" ~/oneli
export LC_ALL=C TZ=UTC KBUILD_BUILD_USER=oneli KBUILD_BUILD_HOST=release
SOURCE_DATE_EPOCH=$(git -C "$N" log -1 --format=%ct); export SOURCE_DATE_EPOCH
KBUILD_BUILD_TIMESTAMP=$(date -u -d "@$SOURCE_DATE_EPOCH"); export KBUILD_BUILD_TIMESTAMP
export RELEASE=1 BASE=union TRIM=1 EXTRA_PATCHES="" EXTRA_CONFIG="CONFIG_LOCALVERSION=\"-$NAME\""
unset DEBIAN_TAR RD_COMP KCOMMIT PATCHES
bash "$N/build-combined.sh"
W=~/oneli/shell; IMG=$(ls "$W"/oneli-shell-*.img); TAR=$(ls "$W"/modules-*.tar)
cp "$IMG" "$TAR" "${TAR%.tar}.id" out/
cp ~/oneli/linux-ncm/out/.config out/kernel.config
cp -r ~/oneli/firmware-notices out/
git -C "$N" rev-parse HEAD > out/source-commit
aarch64-linux-gnu-gcc --version 2>/dev/null | head -1 > out/compiler || gcc --version | head -1 > out/compiler
rc=0; python3 "$here/check-release.py" image "$IMG" "$TAR" --init "$W/init" --manifest out/manifest.json | tee out/check.txt || rc=$?
(cd out; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
[ -z "${GITHUB_ACTIONS:-}" ] || echo "::notice::release image $(sha256sum "$IMG" | cut -c1-64), modules $(sha256sum "$TAR" | cut -c1-64), stamp $(cat "${TAR%.tar}.id"), $(tail -1 out/check.txt)"
exit $rc
