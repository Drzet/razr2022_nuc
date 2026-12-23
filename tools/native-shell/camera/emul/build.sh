#!/bin/bash
# Test only: build and run the camera driver emulation from a kernel tree that
# has the baseline and camera patches applied. Adds the emulator to that tree.
#   build.sh KERNEL_TREE OUT_DIR
set -euo pipefail
K=$(realpath "$1"); O=$(realpath -m "$2"); H=$(cd "$(dirname "$0")" && pwd)
export ARCH=arm64 CROSS_COMPILE=${CROSS_COMPILE-aarch64-linux-gnu-}
cp "$H/oneli-cam-emul.c" "$K/drivers/media/i2c/"
grep -q oneli-cam-emul "$K/drivers/media/i2c/Makefile" || echo 'obj-y += oneli-cam-emul.o' >> "$K/drivers/media/i2c/Makefile"
mkdir -p "$O"; make -s -C "$K" O="$O" tinyconfig; cat "$H/emul.config" >> "$O/.config"
make -s -C "$K" O="$O" olddefconfig </dev/null
grep -E '^CONFIG_' "$H/emul.config" | grep -v '=n$' | while read -r l; do
  grep -qx "$l" "$O/.config" || { echo "config lost: $l"; exit 1; }; done
make -s -C "$K" O="$O" -j"$(nproc)" Image </dev/null
# oneli's own device tree supplies the receiver's resource names
make -s -C "$K" O="$O-dt" defconfig </dev/null; make -s -C "$K" O="$O-dt" qcom/sm8475-motorola-oneli.dtb </dev/null 2>/dev/null
dtc -q -I dtb -O dts "$O-dt/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dtb" > "$O/oneli.dts"
DTS=$O/oneli.dts "$H/run.sh" "$O/arch/arm64/boot/Image" "$O/run"
