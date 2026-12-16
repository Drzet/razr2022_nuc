#!/bin/bash
# Offline selector replay of a producer's exact template on the owner's
# private stock tree. Prints only status/reason/site/bytes per placement.
# Usage: replay.sh <producer.dtb> <System.map> <fdt-share.dtb> <linux-commit>
# Needs: gcc, git, fdtput (device-tree-compiler), python3. Writes to ./replay-work
set -euo pipefail
# Pinned sources: probe harness c9e5e51f0549952412a8a7de74dfce7b0342f799, libfdt fdt_check.c dtc 81891f1efd3abd9b2eeba0d3ad6afc4424767351
DTB=$1; MAP=$2; SRC=$3; COMMIT=$4
W=$PWD/replay-work; rm -rf "$W"; mkdir -p "$W/lib" "$W/inc"
R=https://raw.githubusercontent.com
for f in fdt.c fdt_ro.c fdt_rw.c fdt_wip.c fdt_sw.c fdt_strerror.c fdt_empty_tree.c fdt_addresses.c fdt_overlay.c fdt.h libfdt.h libfdt_env.h libfdt_internal.h; do
  curl -fsS -o "$W/lib/$f" "$R/Drzet/linux/$COMMIT/scripts/dtc/libfdt/$f"; done
curl -fsS -o "$W/lib/fdt_check.c" "$R/dgibson/dtc/81891f1efd3abd9b2eeba0d3ad6afc4424767351/libfdt/fdt_check.c"
for f in oneli-fdt-test.h oneli-fdt-status.h; do
  curl -fsS -o "$W/inc/$f" "$R/Drzet/linux/$COMMIT/arch/arm64/kernel/pi/$f"; done
curl -fsS -o "$W/inc/probe.c" "$R/Drzet/razr2022_nuc/c9e5e51f0549952412a8a7de74dfce7b0342f799/tests/boot-single/descriptor_selector_probe.c"
gcc -O1 -w -no-pie -I "$W/lib" -I "$W/inc" "$W/inc/probe.c" "$W"/lib/*.c -o "$W/probe"
text=$((16#$(awk '$3=="_text"{print $1}' "$MAP"))); end=$((16#$(awk '$3=="_end"{print $1}' "$MAP")))
span=$((end-text)); printf 'template sha256 %s\nimage span 0x%x\n' "$(sha256sum "$DTB"|cut -d' ' -f1)" $span
cp "$SRC" "$W/src.dtb"
fdtput -t x "$W/src.dtb" /chosen rng-seed $(for i in $(seq 128); do printf '0x5a5a5a5a '; done)
TEXT=0xa8000000; END=0xb8000000; CAP=$(( (256<<10) - 16 ))
for mb in 4 8 16 32 64 128; do
  size=$((mb<<20)); start=$((END-size)); dt=$((start-0x200000))
  cp "$W/src.dtb" "$W/sim.dtb"
  fdtput -t x "$W/sim.dtb" /chosen linux,initrd-start 0 $(printf 0x%x $start)
  fdtput -t x "$W/sim.dtb" /chosen linux,initrd-end 0 $(printf 0x%x $((start+size)))
  printf 'ramdisk %3d MiB dt 0x%x -> ' $mb $dt
  "$W/probe" replay "$DTB" "$W/sim.dtb" $TEXT $(printf 0x%x $((TEXT+span))) $(printf 0x%x $dt) $(printf 0x%x $((dt+0x200000))) $((1<<40)) $((2<<20)) $CAP | tail -1
done
