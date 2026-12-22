#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Fetch the redistributable firmware by pinned linux-firmware tag and hash, with
# its licence texts. Nothing from the phone, nothing goes into Git.
#   stage-firmware.sh DEST     DEST/gpufw and DEST/btfw for the release ramdisk,
#                              DEST/nfa765 for deb-wifi-b (NFA=), DEST/firmware-notices
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); D=${1:?DEST}; mkdir -p "$D"; D=$(cd "$D" && pwd)
U=https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
git init -q "$T"
tag() { git -C "$T" fetch -q --depth 1 --filter=blob:none origin "refs/tags/$1"; }
get() { mkdir -p "$(dirname "$3")"; git -C "$T" show "FETCH_HEAD:$2" > "$3"; echo "$1  $3" | sha256sum -c -; }
note() { mkdir -p "$D/firmware-notices/$1"; for f in WHENCE "${@:2}"; do git -C "$T" show "FETCH_HEAD:$f" > "$D/firmware-notices/$1/${f##*/}"; done; }
git -C "$T" remote add origin "$U"; git -C "$T" config remote.origin.promisor true; git -C "$T" config remote.origin.partialclonefilter blob:none
tag 20261124
[ "$(git -C "$T" rev-parse 'FETCH_HEAD^{commit}')" = c46910a4cbd8332ac45205424c5383dfbcb99ac5 ] || { echo "STOP: tag 20261124 moved"; exit 1; }
while read -r h p _; do case $p in
  qcom/*) get "$h" "$p" "$D/gpufw/${p##*/}";; qca/*) get "$h" "$p" "$D/btfw/${p##*/}";; esac
done < <(grep -v '^#' "$here/firmware.list")
note 20261124 LICENSES/LICENSE.qcom LICENSES/NOTICE.qcom LICENSES/LICENSE.QualcommAtheros_ath10k LICENSES/NOTICE.qca
# Profile B was qualified with the August 2025 pair. Upstream replaced it in tag
# 20260410 and again in December 2026, so a current checkout is refused by deb-wifi-b.
tag 20250917
n=ath11k/WCN6855/hw2.0/nfa765
get cac34489268cbb4735c445160c98583e5d741fd00c440331b9e0663bc2eafec4 $n/amss.bin "$D/nfa765/amss.bin"
get 9be43a8d9dc9454a629d65368df7ccd532d8768a0ac1fd935f57bcd37cbefecd $n/m3.bin "$D/nfa765/m3.bin"
note 20250917 $n/Notice.txt
