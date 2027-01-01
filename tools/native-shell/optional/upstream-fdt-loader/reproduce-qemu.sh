#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
cd "$(dirname "$0")"
# sysroot is a locally extracted Debian amd64 cross-tools/QEMU tree, as README describes.
export LD_LIBRARY_PATH="$PWD/sysroot/usr/lib/x86_64-linux-gnu:$PWD/sysroot/lib/x86_64-linux-gnu"
Q="$PWD/sysroot/usr/bin/qemu-system-aarch64"
echo '0c57da85c644612106cba32d3528151c73b752ad72eb0f20b898f677406e5e65  debian-installer-linux' | sha256sum -c -
"$Q" -L "$PWD/sysroot/usr/share/qemu" -machine virt,dumpdtb=virt.dtb -cpu cortex-a57 -m 2G -display none -nodefaults
bash run-build.sh > build-final.log 2>&1
opts=(-L "$PWD/sysroot/usr/share/qemu" -machine virt -cpu cortex-a57 -m 2G -smp 1 -nodefaults -display none -serial stdio -monitor none -no-reboot -kernel wrapped.Image -initrd initrd.cpio -append 'console=ttyAMA0 rdinit=/init nokaslr panic=-1')
timeout 30 "$Q" "${opts[@]}" -dtb stock.dtb > positive-seed.log 2>&1
for witness in 'STATUS 0000000000000001' 'WITNESS SEED TRANSFER PASS' 'WITNESS OLD SEED RETIRED PASS' 'SHIM JUMP' 'INITRD REACHED' 'WITNESS TEMPLATE PASS' 'WITNESS CMA PASS' 'reboot: Power down' 'map non-reusable firmware@40200000' 'map non-reusable firmware@48200000'; do grep -F "$witness" positive-seed.log; done
cp stock.dtb wrong-board.dtb
sysroot/usr/bin/fdtput -t x wrong-board.dtb / qcom,board-id 45 c001
rc=0; timeout 4 "$Q" "${opts[@]}" -dtb wrong-board.dtb > wrong-board.log 2>&1 || rc=$?
test "$rc" -eq 124
grep -F 'STATUS 0000000000000004' wrong-board.log
if grep -q 'SHIM JUMP\|Booting Linux\|INITRD REACHED' wrong-board.log; then exit 1; fi
sysroot/usr/bin/aarch64-linux-gnu-readelf -r shim.elf
sha256sum src/oneli-fdt-test.h src/oneli-fdt-status.h debian-installer-linux wrapped.Image
