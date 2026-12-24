#!/bin/bash
# Test only: boot the emulator kernel in QEMU. See docs/handoffs/oneli-camera.md.
#   run.sh IMAGE [WORKDIR]     expects oneli-cam-emul.c built into IMAGE
set -euo pipefail
IMG=$(realpath "$1"); W=${2:-/tmp/oneli-cam-emul}; H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$W"; cd "$W"
Q="qemu-system-aarch64 -machine virt -cpu cortex-a57 -smp 2 -m 1024 -nographic -no-reboot -nic none"
$Q -machine virt,dumpdtb=virt.dtb
dtc -q -I dtb -O dts virt.dtb > virt.dts
# An init that only waits: the test runs in the kernel and powers off itself
printf '#include <unistd.h>\nint main(void){for(;;)pause();}\n' > init.c
${CROSS_COMPILE:-aarch64-linux-gnu-}gcc -static -o init init.c
echo init | cpio -o -H newc --quiet > initrd
rc=0
# Names of the CAMSS resources come from oneli's own device tree
props() { python3 -I - "$1" <<'P'
import re, sys
t = open(sys.argv[1]).read(); n = t[t.index("isp@acb7000 {"):]
g = lambda k: re.search(k + r' = "(.*?)";', n)[1].split("\\0")
q = lambda l: ", ".join(f'"{x}"' for x in l)
r, c, i = g("reg-names"), g("clock-names"), g("interrupt-names")
print("reg = " + ", ".join(f"<0 {0x7c000000 + k * 0x10000:#x} 0 0x10000>" for k in range(len(r))) + f"; reg-names = {q(r)}; "
      "clocks = " + ", ".join("<&hw 3>" for _ in c) + f"; clock-names = {q(c)}; "
      "interrupts = " + ", ".join(f"<0 {100 + k} 1>" for k in range(len(i))) + f"; interrupt-names = {q(i)};")
P
}
one() { # name, cpp flags, kernel arguments
  { cat virt.dts; cpp -P -undef -x assembler-with-cpp $2 "$H/emul.dtsi" | grep -v '^#'; } > "$1.dts"
  dtc -q -I dts -O dtb -o "$1.dtb" "$1.dts"
  timeout 300 $Q -kernel "$IMG" -dtb "$1.dtb" -initrd initrd -append "console=ttyAMA0 panic=-1 $3" > "$1.log" 2>&1 || true
  printf '%-12s %s\n' "$1" "$(grep -ao 'RESULT.*' "$1.log" | head -1)"
  grep -aE 'T: FAIL|BUG|WARNING:|KASAN|Kernel panic|possible .* detected' "$1.log" && rc=1
  grep -aq 'RESULT PASSED' "$1.log" || rc=1
}
one uw "" "emul_dump=1"
one uw-nolens "" "lens_nack=1"
one both "-DFRONT" ""
one all "-DFRONT -DMAIN" ""
one all-nolens "-DFRONT -DMAIN" "lens_nack=1"
if [ -n "${DTS:-}" ]; then
  P=$(props "$DTS")
  cam() { local FR=${3--DFRONT}; P="$P" python3 -Ic 'import os, sys; print(open(sys.argv[1]).read().replace("CAMSS_PROPS", os.environ["P"]))' "$H/emul.dtsi" > "$W/camss.dtsi"; H2=$H; H=$W/h; mkdir -p "$H"; cp "$W/camss.dtsi" "$H/emul.dtsi"; one "$1" "-DCAMSS $FR -DMAIN" "mem=960M $2"; H=$H2; }
  cam camss-all "emul_expect=1:ov50a,2:ov32c4c,4:hi1336"
  cam camss-rear "emul_expect=1:ov50a,4:hi1336" ""
  cam camss-gone "main_nack=1 emul_expect=none"
  cam camss-mask "main_nack=1 qcom_camss.csiphy_ports=0x14 emul_expect=2:ov32c4c,4:hi1336"
  cam camss-nolens "lens_nack=1 emul_expect=1:ov50a,2:ov32c4c,4:hi1336"
fi
exit $rc
