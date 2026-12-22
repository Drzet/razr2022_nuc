#!/bin/bash
# Test only: boot the emulator kernel in QEMU. See docs/handoffs/oneli-camera.md.
#   run.sh IMAGE [WORKDIR]     expects oneli-cam-emul.c built into IMAGE
set -euo pipefail
IMG=$(realpath "$1"); W=${2:-/tmp/oneli-cam-emul}; H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$W"; cd "$W"
Q="qemu-system-aarch64 -machine virt -cpu cortex-a57 -smp 2 -m 1024 -nographic -no-reboot"
$Q -machine virt,dumpdtb=virt.dtb >/dev/null 2>&1
dtc -q -I dtb -O dts virt.dtb > virt.dts
# An init that only waits: the test runs in the kernel and powers off itself
printf '#include <unistd.h>\nint main(void){for(;;)pause();}\n' > init.c
${CROSS_COMPILE:-aarch64-linux-gnu-}gcc -static -o init init.c
echo init | cpio -o -H newc --quiet > initrd
rc=0
one() { # name, cpp flags, kernel arguments
  { cat virt.dts; cpp -P -undef -x assembler-with-cpp $2 "$H/emul.dtsi" | grep -v '^#'; } > "$1.dts"
  dtc -q -I dts -O dtb -o "$1.dtb" "$1.dts"
  timeout 300 $Q -kernel "$IMG" -dtb "$1.dtb" -initrd initrd -append "console=ttyAMA0 panic=-1 $3" > "$1.log" 2>&1 || true
  printf '%-10s %s\n' "$1" "$(grep -ao 'RESULT.*' "$1.log" | head -1)"
  grep -aE 'T: FAIL|BUG|WARNING:|KASAN|Kernel panic|possible .* detected' "$1.log" && rc=1
  grep -aq 'RESULT PASSED' "$1.log" || rc=1
}
one uw "" "emul_dump=1"
one uw-nolens "" "lens_nack=1"
one both "-DFRONT" ""
exit $rc
