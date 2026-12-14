#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Boot exact N1 native Image on synthetic virt hardware; exercise fallback."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess as sp

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("image","initrd","out"):
        p.add_argument(name,type=lambda x:Path(x).resolve())
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    # Reuse accepted direct-QEMU machine model; no Oneli hardware emulation.
    opts=["qemu-system-aarch64","-cpu","cortex-a57","-smp","2","-m","1024",
          "-accel","tcg","-nodefaults","-nographic","-monitor","none","-serial","stdio",
          "-no-reboot","-kernel",str(a.image),"-initrd",str(a.initrd),
          "-append","console=ttyAMA0,115200 earlycon=pl011,0x9000000 rdinit=/init nokaslr panic=-1 loglevel=7"]
    machine="virt-8.2,dtb-randomness=off"
    loader=a.out/"loader.dtb"
    dump=opts+["-machine",machine+",dumpdtb="+str(loader)]
    (a.out/"loader.command").write_text(repr(dump)+"\n")
    with (a.out/"loader.log").open("wb") as log:
        sp.run(dump,stdout=log,stderr=sp.STDOUT,check=True,timeout=30)
    def run(*args):return sp.check_output(args,text=True)
    cases=(("identity-fallback",4,0),("ddr-keys-fallback",9,3),("mem-offline-fallback",9,4))
    for name,status,reason in cases:
        dtb=a.out/(name+".dtb");dtb.write_bytes(loader.read_bytes())
        if status==9:
            compat=run("fdtget","-t","s",str(dtb),"/","compatible").strip().split()
            sp.run(["fdtput","-t","s",str(dtb),"/","compatible",*compat,"moto,oneli"],check=True)
            for prop,values in (("qcom,board-id",["45","c000"]),("qcom,msm-id",["212","10000"])):
                sp.run(["fdtput","-t","x",str(dtb),"/",prop,*values],check=True)
            root=run("fdtget","-l",str(dtb),"/").splitlines()
            if "reserved-memory" not in root:
                sp.run(["fdtput","-c",str(dtb),"/reserved-memory"],check=True)
                for prop in ("#address-cells","#size-cells"):
                    sp.run(["fdtput","-t","x",str(dtb),"/reserved-memory",prop,"2"],check=True)
                sp.run(["fdtput",str(dtb),"/reserved-memory","ranges"],check=True)
            node="/ddr-regions" if reason==3 else "/mem-offline"
            sp.run(["fdtput","-c",str(dtb),node],check=True)
            if reason==3:sp.run(["fdtput",str(dtb),node,"fixture"],check=True)
        cmd=opts+["-machine",machine,"-dtb",str(dtb)]
        (a.out/(name+".command")).write_text(repr(cmd)+"\n")
        with (a.out/(name+".log")).open("wb") as log:
            result=sp.run(cmd,stdout=log,stderr=sp.STDOUT,timeout=180)
        raw=(a.out/(name+".log")).read_bytes().replace(b"\r",b"")
        witness=f"N1 PID1 status={status} valid=1 reason={reason} pstore=unavailable".encode()
        assert result.returncode==0 and raw.count(witness)==1 and b"N1 PID1 FAIL" not in raw, name
        assert f"oneli-fdt: v1 {status} 1".encode() in raw,name
        assert f"oneli-fdt-reason: v1 {status} 1 {reason}".encode() in raw,name
        print("PASS QEMU",name,witness.decode(),"DTB",hashlib.sha256(dtb.read_bytes()).hexdigest(),flush=True)

if __name__=="__main__":main()
