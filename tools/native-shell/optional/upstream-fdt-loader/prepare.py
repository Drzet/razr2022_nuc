# SPDX-License-Identifier: GPL-2.0-or-later
import os,re,struct,subprocess
from pathlib import Path
from template_alias import ensure_serial0
dtc=os.environ['DTC']
d=subprocess.check_output([dtc,'-I','dtb','-O','dts','virt.dtb'],text=True)
d=d.replace('memory@40000000','memory@a0000000').replace('reg = <0x00 0x40000000 0x00 0x80000000>;','reg = <0 0 0 0>;')
try:
    d=ensure_serial0(d)
except ValueError as err:
    raise SystemExit(str(err)) from err
d=re.sub(r'\bchosen \{[^}]*\};','chosen { stdout-path = "serial0:115200n8"; };',d)
d=d.replace("/ {","/ {\n shim-proof = \"selected-native-template\";",1)
d=d[:d.rfind('};')]+'''reserved-memory { #address-cells = <2>; #size-cells = <2>; ranges;
ramoops@ae000000 { compatible = "ramoops"; reg = <0 0xae000000 0 0x60000>; no-map; record-size = <0x20000>; console-size = <0x40000>; };
memory@80000000 { reg = <0 0x80000000 0 0x600000>; no-map; }; };
};'''
Path('template.dts').write_text(d)
for stem in ['stock','template']: subprocess.run([dtc,'-I','dts','-O','dtb','-o',stem+'.dtb',stem+'.dts'],check=True)
# Build initramfs with untouched static AArch64 BusyBox.
def cpio_entry(f,name,data,mode,ino):
    b=name.encode()+b'\0'; h=b'070701'+b''.join(f'{i:08x}'.encode() for i in [ino,mode,0,0,1,0,len(data),0,0,0,0,len(b),0])
    f.write(h+b+b'\0'*((-len(h)-len(b))%4)); f.write(data+b'\0'*((-len(data))%4))
init=b'''#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
echo "INITRD REACHED"
echo "KERNEL: $(/bin/busybox uname -m)"
base=/sys/firmware/devicetree/base
if [ "$(/bin/busybox tr -d '\\000' < "$base/shim-proof")" = selected-native-template ]; then echo "WITNESS TEMPLATE PASS"; else echo "WITNESS TEMPLATE FAIL"; fi
echo "CHOSEN: $(/bin/busybox cat /proc/cmdline)"
for f in "$base"/reserved-memory/firmware@*; do echo "RESERVE: $f"; /bin/busybox od -An -tx1 "$f/reg"; done
if [ -e "$base/reserved-memory/trial-cma/size" ]; then echo "WITNESS CMA PASS"; fi
/bin/busybox poweroff -f
'''
with open('initrd.cpio','wb') as f:
    for i,(name,data,mode) in enumerate([('bin',b'',0o40755),('proc',b'',0o40755),('sys',b'',0o40755),('bin/busybox',Path('sysroot/usr/bin/busybox').read_bytes(),0o100755),('init',init,0o100755),('TRAILER!!!',b'',0)],1):cpio_entry(f,name,data,mode,i)
