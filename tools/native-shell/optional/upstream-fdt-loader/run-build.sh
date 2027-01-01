#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
cd "$(dirname "$0")"
export LD_LIBRARY_PATH="$PWD/sysroot/usr/lib/x86_64-linux-gnu:$PWD/sysroot/lib/x86_64-linux-gnu"
export PATH="$PWD/sysroot/usr/bin:$PATH"
export DTC="$PWD/sysroot/usr/bin/dtc"
python3 prepare.py
cc="$PWD/sysroot/usr/bin/aarch64-linux-gnu-gcc"
ld="$PWD/sysroot/usr/bin/aarch64-linux-gnu-ld"
objcopy="$PWD/sysroot/usr/bin/aarch64-linux-gnu-objcopy"
flags=(-Os -ffreestanding -fno-builtin -fno-stack-protector -fno-pic -fno-pie -mgeneral-regs-only -mstrict-align -ffunction-sections -fdata-sections -I src -I src/dtc/libfdt)
mkdir -p obj
"$cc" "${flags[@]}" -c src/shim.c -o obj/shim.o
"$cc" "${flags[@]}" -c src/entry.S -o obj/entry.o
for f in fdt fdt_ro fdt_rw fdt_wip fdt_addresses fdt_check fdt_sw fdt_empty_tree fdt_strerror; do "$cc" "${flags[@]}" -c src/dtc/libfdt/$f.c -o obj/$f.o; done
size=$(python3 -c 'import struct; print(struct.unpack_from("<Q",open("debian-installer-linux","rb").read(64),16)[0])')
"$ld" -T src/link.ld --gc-sections --defsym INNER_SIZE="$size" obj/*.o -o shim.elf
"$objcopy" -O binary shim.elf prefix.bin
python3 - <<'PY'
from pathlib import Path
import struct
p=Path('prefix.bin').read_bytes(); k=Path('debian-installer-linux').read_bytes()
off=2<<20; size=struct.unpack_from('<Q',k,16)[0]
assert len(p)<off and len(k)<=size and p[56:60]==k[56:60]==b'ARMd'
assert struct.unpack_from('<Q',p,16)[0]==off+size
out=p.ljust(off,b'\0')+k.ljust(size,b'\0'); assert out[off:off+len(k)]==k
Path('wrapped.Image').write_bytes(out)
PY
sha256sum debian-installer-linux wrapped.Image
