#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Fetch the redistributable GPU and Bluetooth firmware for the release ramdisk
# from one pinned linux-firmware commit, with its licence texts.
#   stage-firmware.sh DEST       DEST/gpufw, DEST/btfw, DEST/firmware-notices
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); D=${1:?DEST}
TAG=${FW_TAG:-20261111}
U=https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
git init -q "$T"
git -C "$T" fetch -q --depth 1 --filter=blob:none "$U" "refs/tags/$TAG"
echo "linux-firmware $TAG $(git -C "$T" rev-parse 'FETCH_HEAD^{commit}')"
g() { mkdir -p "$(dirname "$2")"; git -C "$T" show "FETCH_HEAD:$1" > "$2"; }
g qcom/gmu_gen70000.bin "$D/gpufw/gmu_gen70000.bin"
for f in hpbtfw21.tlv hpnv21g.bin hpnv21.bin; do g "qca/$f" "$D/btfw/$f"; done
g WHENCE "$D/firmware-notices/WHENCE"
for f in "$D"/gpufw/* "$D"/btfw/*; do sha256sum "$f"; done
