#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Same-VM QEMU virt warm-reset persistence test, not Motorola hardware."""
import json, subprocess as sp, sys, time
from pathlib import Path
from native_run import dt,make_fdt,num,cells,string,RM
image,initrd,out=map(Path,sys.argv[1:])
out.mkdir()
raw=out/"virt.dtb"; custom=out/"ramoops.dtb"; log=out/"serial.log"
cmd=["qemu-system-aarch64","-cpu","cortex-a57","-m","1024","-smp","2",
     "-accel","tcg","-nodefaults","-nographic","-monitor","none","-serial","stdio",
     "-kernel",str(image),"-initrd",str(initrd),
     "-append","console=ttyAMA0,115200 rdinit=/init nokaslr panic=1 loglevel=7"]
sp.run(cmd+["-machine","virt-8.2,dtb-randomness=off,dumpdtb="+str(raw)],check=True,timeout=30)
nodes={p:dict(n.props) for p,n in dt["parse_fdt"](raw.read_bytes()).items()}
assert RM not in nodes and nodes["/"]["#address-cells"]==cells(2) and nodes["/"]["#size-cells"]==cells(2)
nodes[RM]={"#address-cells":cells(2),"#size-cells":cells(2),"ranges":b""}
nodes[RM+"/ramoops@7d000000"]={"compatible":string("ramoops"),"reg":num(0x7d000000,0x60000),
                                "no-map":b"","record-size":cells(0x20000),"console-size":cells(0x40000)}
custom.write_bytes(make_fdt(nodes))
result="unavailable"
with log.open("wb") as f:
    guest=sp.Popen(cmd+["-machine","virt-8.2,dtb-randomness=off","-dtb",str(custom)],stdout=f,stderr=sp.STDOUT)
    try:
        end=time.monotonic()+180
        while time.monotonic()<end:
            data=log.read_bytes()
            if b"RAMOOPS_QEMU_SECOND console=1 panic=1" in data:
                assert guest.wait(timeout=30)==0
                result="console_and_panic_persisted"
                break
            if b"RAMOOPS_QEMU_SECOND" in data:
                result="partial_persistence"
                break
            if b"RAMOOPS_QEMU_FAIL" in data:
                result="fixture_failed"
                break
            if data.count(b"RAMOOPS_QEMU_FIRST\r\n")+data.count(b"RAMOOPS_QEMU_FIRST\n")>1:
                result="reset_without_recovered_marker"
                break
            if guest.poll() is not None:
                result="guest_exited_without_witness"
                break
            time.sleep(0.2)
    finally:
        if guest.poll() is None:guest.kill();guest.wait()
data=log.read_bytes()
first=b"RAMOOPS_QEMU_FIRST" in data
panic=b"Kernel panic" in data and b"Attempted to kill init" in data
report=dict(result=result,first_pid1=first,synthetic_panic_observed=panic,
            same_qemu_vm=True,physical_retention_validated=False)
(out/"result.json").write_text(json.dumps(report,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
# A failure before the intended panic is not persistence evidence.
assert first and panic,"QEMU ramoops console/panic test did not reach its intended reset"
if result=="console_and_panic_persisted":print("PASS emulated warm-reset console and panic records")
else:print("HOLD physical/emulated persistence not fully demonstrated:",result)
