#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
# QEMU ONLY. Input: local scratch copy of upstream-fdt-loader after reproduce-qemu.sh.
src=$(cd "$(dirname "$0")" && pwd)
test "$#" -eq 1 || { echo "Supply the tested emulator loader scratch path."; exit 1; }
cd "$1"
test -f stock.dtb && test -f initrd.cpio && test -f wrapped.Image || { echo "Run reproduce-qemu.sh in the loader scratch copy first."; exit 1; }
echo '04343bb4a8664b0d48f4b11ec626cf2d483fbacfeb393e5a0b2ab72498682d69  wrapped.Image' | sha256sum -c -
export LD_LIBRARY_PATH="$PWD/sysroot/usr/lib/x86_64-linux-gnu:$PWD/sysroot/lib/x86_64-linux-gnu"
sysroot/usr/bin/aarch64-linux-gnu-gcc -c -x assembler-with-cpp "$src/high-entry.S" -o high-entry.o
sysroot/usr/bin/aarch64-linux-gnu-objcopy -O binary high-entry.o high-entry.Image
Q="$PWD/sysroot/usr/bin/qemu-system-aarch64"
opts=(-L "$PWD/sysroot/usr/share/qemu" -machine virt -cpu cortex-a57 -m 2G -smp 1 -nodefaults -display none -serial stdio -monitor none -no-reboot -kernel high-entry.Image -device loader,file=wrapped.Image,addr=0xa8000000,force-raw=on -initrd initrd.cpio -append 'console=ttyAMA0 rdinit=/init nokaslr panic=-1')
timeout 30 "$Q" "${opts[@]}" -dtb stock.dtb > high-entry.log 2>&1
for w in 'BASE 00000000a8000000' 'STATUS 0000000000000001' 'WITNESS SEED TRANSFER PASS' 'WITNESS OLD SEED RETIRED PASS' 'SHIM JUMP' 'INITRD REACHED' 'WITNESS TEMPLATE PASS' 'WITNESS CMA PASS' 'reboot: Power down' 'map non-reusable firmware@a8000000' 'map non-reusable firmware@48200000'; do grep -Fq "$w" high-entry.log; done
cp stock.dtb high-collision.dtb
sysroot/usr/bin/fdtput -c high-collision.dtb /reserved-memory/blocker@a8400000
sysroot/usr/bin/fdtput -t x high-collision.dtb /reserved-memory/blocker@a8400000 reg 0 a8400000 0 100000
sysroot/usr/bin/fdtput -t x high-collision.dtb /reserved-memory/blocker@a8400000 no-map
rc=0; timeout 4 "$Q" "${opts[@]}" -dtb high-collision.dtb > high-collision.log 2>&1 || rc=$?
test "$rc" = 124
grep -Fq 'STATUS 0000000000000008' high-collision.log
if grep -Eq 'SHIM JUMP|INITRD REACHED|Booting Linux' high-collision.log; then exit 1; fi
printf '%s\n' 'PASS: relocated emulator kernel reached initrd and powered down; collision rejected before kernel entry.'
