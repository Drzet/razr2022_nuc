#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Candidate PI entry controls using actual ARM64 virt/GDB loader method.

Fallback boots retain virt peripherals; selected control stops at PI return.
No claim that QEMU emulates Motorola hardware. No private input or RAM dump
retained. All metadata and memory geometry for selected control are synthetic.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import socket
import struct
import subprocess as sp
import sys
import time

from native_run import (make_fdt, dt, cells, string, num, evidence,
                        recovered_fixture, CH, MEM, RM, CAP, PAGE, oracle)

from chosen_discard_fixture import full, project, STORAGE, SIGS
from loader_candidate import padded

DDR="/ddr-regions"
ENTRY=0x40200000
BLOCK=0x200000
CMD="console=ttyAMA0,115200 earlycon=pl011,0x9000000 rdinit=/init nokaslr panic=-1 loglevel=7"
CASES={"identity":(4,0),"bad-ddr":(9,3),"active-offline":(9,4),
       "bad-chosen":(6,0),"bad-key":(6,0),"bad-console":(6,0),"bad-type":(5,0),
       "bad-child":(6,0),"bad-root-meta":(6,0),"selected":(1,0),"selected-meta":(1,0),"selected-rng512":(1,0),"bad-rng513":(6,0)}
SITES={"bad-chosen":3,"bad-key":2,"bad-console":7,"bad-child":1,"bad-root-meta":2,"bad-rng513":11}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(raw):
    return {p:dict(n.props) for p,n in dt["parse_fdt"](raw).items()}


def loader(raw):
    assert len(raw)==BLOCK
    magic,total,st,ss,rs,ver,last,boot,szs,szt=struct.unpack_from(">10I",raw)
    assert magic==0xd00dfeed and 40<=total<=BLOCK and ver==17 and last==16
    assert struct.unpack_from(">QQ",raw,rs)==(0,0)
    return raw[:total]


def inject(a):
    original=loader(a.raw.read_bytes())
    nodes=load(original)
    assert nodes["/"]["compatible"]==string("linux,dummy-virt")
    assert nodes["/"]["#address-cells"]==cells(2) and nodes["/"]["#size-cells"]==cells(2)
    assert nodes[CH]["bootargs"]==string(CMD)
    assert not any(p in nodes for p in (RM,DDR,"/mem-offline"))
    if a.case!="identity":
        nodes["/"]["compatible"]+=string("moto,oneli")
        nodes["/"]["qcom,board-id"]=cells(0x45,0xc000)
        nodes["/"]["qcom,msm-id"]=cells(530,0x10000)
        nodes[RM]={"#address-cells":cells(2),"#size-cells":cells(2),"ranges":b""}
        nodes[DDR]={"region0":num(0x40000000,0x2000000,0,0,2)}
        if a.case=="bad-ddr":
            nodes[DDR]["region0"]=b"x"
        elif a.case=="active-offline":
            nodes["/mem-offline"]={}
        elif a.case in ("bad-chosen","bad-key","bad-console","bad-type","bad-child","bad-root-meta","bad-rng513"):
            nodes[CH]={k:v for k,v in nodes[CH].items()
                       if k in ("bootargs","linux,initrd-start","linux,initrd-end")}
            nodes[CH]["mmi,bootconfig"]=b"unterminated" if a.case=="bad-chosen" else string("androidboot.device=fixture")
            if a.case=="bad-rng513": nodes[CH]["rng-seed"]=bytes((i*73+19)%256 for i in range(513))
            if a.case=="bad-key": nodes[CH]["fixture,unknown"]=b""
            if a.case=="bad-console": nodes[CH]["linux,stdout-path"]=string("serial0")
            if a.case in ("bad-child","bad-root-meta"):
                full(nodes)
                nodes[CH]["mmi,battid"]=b"x"
                if a.case=="bad-child": nodes[STORAGE].pop("type")
            mem=[p for p,n in nodes.items() if n.get("device_type")==string("memory")]
            assert len(mem)==1
            props=nodes.pop(mem[0])
            nodes[MEM]=props
            nodes[MEM]["ddr_device_type"]=cells(9)
        elif a.case in ("selected","selected-meta","selected-rng512"):
            # 4 GiB virt RAM backs every generated effective bank. Do not
            # execute the selected Oneli peripheral graph on virt hardware.
            mem=[n for n in nodes.values() if n.get("device_type")==string("memory")]
            assert len(mem)==1 and mem[0]["reg"]==num(0x40000000,0x100000000)
            rows,_=evidence(a.stock,a.kernel)
            selected,_=recovered_fixture(rows,a.report)
            selected[MEM]["reg"]=num(0x40000000,0xaf000000,0x100000000,0x40000000)
            selected[RM+"/ramoops_mem"].update({"record-size":cells(0x20000),"console-size":cells(0x40000)})
            for k in ("linux,initrd-start","linux,initrd-end"):
                selected[CH][k]=nodes[CH][k]
            selected[DDR]=nodes[DDR]
            selected[CH]["mmi,bootconfig"]=string("androidboot.device=fixture")
            selected[MEM]["ddr_device_type"]=cells(8)
            nodes=selected
            if a.case=="selected-meta": full(nodes,True)
            if a.case=="selected-rng512": nodes[CH]["rng-seed"]=bytes((i*73+19)%256 for i in range(512))
    raw=make_fdt(nodes)
    assert len(raw)<BLOCK and load(raw)==nodes
    a.input.write_bytes(raw)
    a.loader.write_bytes(original)


def serial_witness(raw,status,reason,site,release):
    raw=raw.replace(b"\r",b"")
    witness=f"N1 PID1 status={status} valid=1 reason={reason} site={site} pstore=unavailable".encode()
    assert raw.count(witness)==1 and b"N1 PID1 FAIL" not in raw and b"Kernel panic" not in raw
    assert raw.count(f"oneli-fdt: v1 {status} 1".encode())==1
    assert raw.count(f"oneli-fdt-reason: v1 {status} 1 {reason}".encode())==1
    assert raw.count(f"oneli-fdt-site: v1 {status} 1 {site}".encode())==1
    assert b"Linux version "+release.encode()+b" " in raw and b"reboot: Power down" in raw
    return witness.decode()


def run(a):
    a.out.mkdir(parents=True,exist_ok=False)
    image=a.image.read_bytes()
    release=a.release.read_text().strip()
    assert image[56:60]==b"ARM\x64" and release.encode() in image
    syms={}
    for line in a.system_map.read_text().splitlines():
        v,t,n=line.split(maxsplit=2)
        syms[n]=int(v,16)
    physical=lambda n:ENTRY+syms[n]-syms["_text"]
    results=[]
    for case,(status,reason) in CASES.items():
        selected=status==1
        site=SITES.get(case,0)
        d=a.out/case
        d.mkdir()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        cmd=["qemu-system-aarch64","-machine","virt-8.2,dtb-randomness=off",
             "-cpu","cortex-a57","-m","4096" if selected else "1024","-smp","2",
             "-accel","tcg","-nodefaults","-nographic","-monitor","none","-serial","stdio",
             "-no-reboot","-kernel",str(a.image),"-initrd",str(a.initrd),"-append",CMD,
             "-S","-gdb",f"tcp:127.0.0.1:{port}"]
        (d/"qemu-command.json").write_text(json.dumps(cmd)+"\n")
        raw,inp,readback,old,after,output=[d/x for x in ("raw.bin","input.dtb","readback.bin","loader.dtb","after.bin","output.bin")]
        inject_cmd=shlex.join([sys.executable,str(Path(__file__).resolve()),"inject",case,str(raw),str(inp),str(old),
                               str(a.kernel),str(a.stock),str(a.report)])
        expected=physical("__pi_oneli_fdt_output") if selected else None
        pointer=f"{expected:#x}" if selected else "$src"
        selected_dump=f"dump binary memory {output} $x0 $x0+{CAP-16:#x}" if selected else ""
        # 'kill' stops the selected guest at the early return, not detach/resume.
        terminate="kill" if selected else "detach"
        script=d/"entry.gdb"
        script.write_text(f"""set pagination off
set confirm off
set architecture aarch64
set remotetimeout 10
set tcp auto-retry on
target remote 127.0.0.1:{port}
hbreak *{ENTRY:#x}
continue
printf "ENTRY pc=%lx x0=%lx x1=%lx x2=%lx x3=%lx\\n",$pc,$x0,$x1,$x2,$x3
if $pc != {ENTRY:#x} || $x1 || $x2 || $x3 || $x0 < 0x40000000 || ($x0 & 0x1fffff) || $x0+{BLOCK:#x} > {0x140000000 if selected else 0x80000000:#x}
 quit 1
end
set $src=$x0
dump binary memory {raw} $src $src+{BLOCK:#x}
shell {inject_cmd}
restore {inp} binary $src
dump binary memory {readback} $src $src+{BLOCK:#x}
delete breakpoints
hbreak *{physical("__pi_oneli_fdt_test_select"):#x}
continue
printf "SELECT pc=%lx fdt=%lx mapped_end=%lx\\n",$pc,$x0,$x1
if $x0 != $src || $x1 != $src+{BLOCK:#x}
 quit 1
end
delete breakpoints
hbreak *$x30
continue
printf "SELECT_RETURN pc=%lx fdt=%lx\\n",$pc,$x0
if $x0 != {pointer}
 quit 1
end
set $s=*(unsigned long long*){physical("__pi_oneli_fdt_output_end")-16:#x}
set $v=*(unsigned long long*){physical("__pi_oneli_fdt_output_end")-8:#x}
set $r=*(unsigned long long*){physical("__pi_oneli_fdt_reason"):#x}
set $f=*(unsigned long long*){physical("__pi_oneli_fdt_site"):#x}
printf "PI status=%lx valid=%lx reason=%lx site=%lx\\n",$s,$v,$r,$f
if $s != {status} || $v != 1 || $r != {reason} || $f != {site}
 quit 1
end
dump binary memory {after} $src $src+{BLOCK:#x}
{selected_dump}
delete breakpoints
{terminate}
quit
""")
        guest=None
        try:
            with (d/"serial.log").open("wb") as serial:
                guest=sp.Popen(cmd,stdout=serial,stderr=sp.STDOUT)
                time.sleep(1)
                with (d/"gdb.log").open("wb") as log:
                    sp.run(["gdb-multiarch","--batch","-nx","-x",str(script)],stdout=log,stderr=sp.STDOUT,check=True,timeout=90)
                gdb=(d/"gdb.log").read_text()
                match=re.search(r"ENTRY pc=40200000 x0=([0-9a-f]+) x1=0 x2=0 x3=0",gdb)
                assert match
                source=int(match.group(1),16)
                assert f"PI status={status:x} valid=1 reason={reason:x} site={site:x}" in gdb
                payload=inp.read_bytes()
                original=raw.read_bytes()
                actual=readback.read_bytes()
                retired=after.read_bytes()
                assert len(original)==len(actual)==len(retired)==BLOCK
                assert actual[:len(payload)]==payload and actual[len(payload):]==original[len(payload):]
                assert old.read_bytes()==loader(original)
                row={"case":case,"status":status,"valid":1,"reason":reason,"site":site,
                     "source":hex(source),"input_sha256":sha(payload),"exact_x0_readback":True}
                if selected:
                    # Compare actual early selector output with host execution
                    # on the same original FDT and actual placement.
                    got=output.read_bytes()
                    total=struct.unpack_from(">I",got,4)[0]
                    assert 40<=total<=CAP-16
                    got=got[:total]
                    expected_path=d/"host.dtb"
                    args=[str(a.probe),str(a.template),str(inp),str(expected_path),"1","1",
                          hex(ENTRY),hex(physical("_end")),hex(source),
                          hex(source+((len(payload)+PAGE-1)&~(PAGE-1))),str(CAP-16),str(CAP),str(len(payload)),"0"]
                    sp.run(args,check=True,timeout=30)
                    assert got==expected_path.read_bytes(),"actual selected/host output"
                    expected_path.unlink()
                    n=load(payload)
                    if case=="selected-meta":
                        clean=d/"projection.dtb"
                        clean.write_bytes(padded(make_fdt(project(load(payload))),len(payload)))
                        refargs=[str(a.reference),args[1],str(clean),*args[3:]]
                        sp.run(refargs,check=True,timeout=30)
                        assert got==expected_path.read_bytes(),"exact reporting projection"
                        expected_path.unlink();clean.unlink()
                    expected_bytes=payload
                    for k in ("kaslr-seed","rng-seed"):
                        value=n[CH][k]
                        assert expected_bytes.count(value)==1
                        expected_bytes=expected_bytes.replace(value,bytes(len(value)),1)
                    assert retired==expected_bytes+actual[len(payload):],"seed retirement only"
                    chosen=load(got)
                    assert DDR not in chosen and "mmi,bootconfig" not in chosen[CH] and "ddr_device_type" not in chosen[MEM]
                    assert chosen[MEM]["reg"]==n[MEM]["reg"]
                    assert chosen[CH]["bootargs"]==n[CH]["bootargs"]
                    assert chosen[CH]["rng-seed"]==n[CH]["rng-seed"],"complete seed copy before retirement"
                    if case=="selected-rng512":
                        assert len(chosen[CH]["rng-seed"])==512
                        row["rng_bytes_preserved"]=512
                    logram=chosen[RM+"/ramoops@ae000000"]
                    assert logram=={"compatible":string("ramoops"),"reg":num(0xae000000,0x60000),"no-map":b"","record-size":cells(0x20000),"console-size":cells(0x40000)}
                    assert RM+"/ramoops_mem" not in chosen
                    assert sum(p.startswith(RM+"/") and v.get("reg")==logram["reg"] for p,v in chosen.items())==1
                    row["native_ramoops_once"]=True
                    assert STORAGE not in chosen and SIGS not in chosen
                    assert set(chosen[CH])<=set(project({CH:dict(n[CH])})[CH])|{"stdout-path"}
                    # QEMU is stopped by GDB kill; no late native execution.
                    guest.wait(timeout=30)
                    row.update(selected_early_only=True,output_sha256=sha(got),seed_retirement_exact=True)
                    witness="selected PI return; stopped before native initialization"
                else:
                    assert retired==actual,"fallback source unchanged"
                    assert guest.wait(timeout=60)==0
                    witness=serial_witness((d/"serial.log").read_bytes(),status,reason,site,release)
                    row.update(selected_early_only=False,guest_rc=0,source_unchanged=True)
                row["serial_sha256"]=sha((d/"serial.log").read_bytes())
                results.append(row)
                (a.out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
                print("PASS QEMU",case,witness,flush=True)
        finally:
            if guest is not None and guest.poll() is None:
                guest.kill()
                guest.wait()
            for f in (raw,readback,after,output):
                f.unlink(missing_ok=True)
    assert len(results)==len(CASES)
    print("PASS ramoops candidate representative same-boot fallback and selected early returns",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    i=sub.add_parser("inject")
    i.add_argument("case",choices=CASES)
    for x in ("raw","input","loader","kernel","stock","report"):
        i.add_argument(x,type=Path)
    r=sub.add_parser("run")
    for x in ("image","initrd","system_map","release","kernel","stock","report","template","probe","reference","out"):
        r.add_argument(x,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    if a.cmd=="inject":
        inject(a)
    else:
        run(a)
