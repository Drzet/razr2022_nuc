#!/bin/sh
# Boot an arm64 Image in QEMU at the handset's modelled placement with a
# private source FDT (sanitized stock /sys/firmware/fdt + 512-byte rng-seed,
# bootargs + "earlycon=pl011,0x9000000 keep_bootcon ignore_loglevel").
# Usage: run.sh Image src.dtb   (RAM is a sparse shared file; ~40 MB used)
set -e
aarch64-linux-gnu-gcc -nostdlib -Ttext=0xa7e00000 -o stub.elf "$(dirname "$0")/stub.S"
aarch64-linux-gnu-objcopy -O binary -j .text stub.elf stub.bin
truncate -s 37G ram.img
timeout 120 qemu-system-aarch64 \
  -M virt,gic-version=3,virtualization=off,secure=off,memory-backend=ram0 \
  -object memory-backend-file,id=ram0,size=37G,mem-path=ram.img,share=on,prealloc=off \
  -cpu max -m 37G -nographic -no-reboot -monitor none -serial file:serial.log \
  -device loader,file="$1",addr=0xa8000000,force-raw=on \
  -device loader,file="$2",addr=0xb7036000,force-raw=on \
  -device loader,file=stub.bin,addr=0xa7e00000,cpu-num=0,force-raw=on \
  -d int,guest_errors,unimp -D qemu.log || true
