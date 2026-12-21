#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Run from project root with a disposable kernel checkout and pinned reference.
set -euo pipefail
HERE=$PWD/tools/native-shell
K=$PWD/kernel
W=$PWD/work
CFG=$W/kernel.config
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
test -z "$(git -C "$K" status --porcelain)"
source "$HERE/iris/options.sh"
source <(sed -n '/^export /p' "$HERE/build-combined.sh")
test "$(git -C "$K" rev-parse HEAD)" = "$KCOMMIT"
test "$BASE" = union
mkdir -p evidence
echo "ac906b42d3b352e0c9ede35ed243fa94915531a9f6528cba0cbbb91b6e0c43ea  $CFG" | sha256sum -c -
echo "78a233dbbc8407c6cc8b67d92b1e66d428d5d3afdc432dec4186b84315741f13  $W/Module.symvers" | sha256sum -c -
for p in $PATCHES; do
  (cd "$HERE/patches"; sha256sum "$p") >> evidence/patches.sha256
done
# Reuse the actual patch and config section, stopping before Image/modules.
sed -n '/^for p in \$PATCHES;/,/^make .* Image modules$/p' "$HERE/build-lynx.sh" > "$W/recipe"
grep -q '^make .* Image modules$' "$W/recipe"
sed -i '$d' "$W/recipe"
source "$W/recipe"
cp "$K/out/.config" evidence/resolved.config
dt=qcom/sm8475-motorola-oneli.dtb
make -s -C "$K" O=out -j"$(nproc)" modules_prepare "$dt" drivers/clk/qcom/videocc-sm8450.o
cp "$K/out/arch/arm64/boot/dts/$dt" evidence/
# Compile only Iris. MODPOST uses the producer symbol set, not a full desktop build.
cp "$W/Module.symvers" "$K/out/"
cp -r "$K/drivers/media/platform/qcom/iris" "$W/iris"
make -C "$K" O=out M="$W/iris" -j"$(nproc)" modules
cp "$W/iris/qcom-iris.ko" evidence/
cd evidence
modinfo ./qcom-iris.ko > module.txt
grep 'qcom,sm8450-iris' module.txt
grep 'vermagic:.*-dpdiag-iris1' module.txt
aarch64-linux-gnu-readelf -h qcom-iris.ko | grep AArch64
dtb=sm8475-motorola-oneli.dtb
n=/soc@0/video-codec@aa00000
test "$(fdtget "$dtb" "$n" compatible)" = qcom,sm8450-iris
test "$(fdtget "$dtb" "$n" firmware-name)" = vpu20_4v.mbn
test "$(fdtget "$dtb" "$n" status)" = okay
test "$(fdtget -t x "$dtb" "$n" memory-region)" = "$(fdtget -t x "$dtb" /reserved-memory/memory@9fd00000 phandle)"
test "$(fdtget -t x "$dtb" /reserved-memory/memory@9fd00000 reg)" = '0 9fd00000 0 700000'
test "$(fdtget -t x "$dtb" "$n" reg)" = '0 aa00000 0 f0000'
test "$(fdtget -t x "$dtb" "$n" interrupts)" = '0 ae 4'
test "$(fdtget "$dtb" "$n" clock-names)" = 'iface core vcodec0_core'
test "$(fdtget "$dtb" "$n" power-domain-names)" = 'venus vcodec0 mxc mmcx'
test "$(fdtget "$dtb" "$n" reset-names)" = bus
test "$(fdtget "$dtb" "$n" interconnect-names)" = 'cpu-cfg video-mem'
test "$(fdtget "$dtb" /soc@0/clock-controller@aaf0000 compatible)" = qcom,sm8475-videocc
read -r a b c d e f < <(fdtget -t x "$dtb" "$n" iommus)
test "$a" = "$d"
test "$b $c $e $f" = '2180 400 2187 400'
for hz in 240000000 338000000 366000000 444000000; do
  test "$(fdtget -t u "$dtb" "$n/opp-table/opp-$hz" opp-hz)" = "0 $hz"
done
sha256sum * | tee ../manifest
mv ../manifest SHA256SUMS
