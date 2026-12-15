#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare exact LED baseline and RNG-512 candidate on synthetic fixtures."""
import copy
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from native_run import (evidence,recovered_fixture,make_fdt,dt,cells,num,string,
                        RM,CH,MEM,IMAGE,SOURCE,PAGE,CAP,HEADER,INITRD,digest)
from loader_candidate import Duplicate, REGION, TEXT, TYPE

kernel,stock,report,template,original,probe=(Path(x).resolve() for x in sys.argv[1:])
rows,_=evidence(stock,kernel)
base,_=recovered_fixture(rows,report)
base["/ddr-regions"]["region0"]=REGION
base[CH]["mmi,bootconfig"]=TEXT
base[MEM]["ddr_device_type"]=TYPE
template_raw=template.read_bytes()
assert digest(template_raw)=="a1aa0efbb7502860d7b52b111cd960923ea6d02045ebef13491c0ee6458d8174"
template_nodes={p:dict(x.props) for p,x in dt["parse_fdt"](template_raw).items()}
cases=[]
def add(name,site,edit=lambda n:None,status=6,reason=0,template_edit=None,source=SOURCE,extent=None,capacity=CAP-16):
    n=copy.deepcopy(base);edit(n)
    t=template_raw
    if template_edit:
        tn=copy.deepcopy(template_nodes);template_edit(tn);t=make_fdt(tn)
    cases.append((name,site,status,reason,n,t,source,extent,capacity))
def setc(**kw):
    return lambda n:n[CH].update(kw)
def drop(k):
    return lambda n:n[CH].pop(k)
add("combined-valid",0,status=1)
add("chosen-duplicate",1,lambda n:n.update({CH:Duplicate(n[CH],"bootargs")}))
add("chosen-65-properties",1,lambda n:n[CH].update({f"fixture{i}":b"" for i in range(65)}))
add("chosen-child",1,lambda n:n.update({CH+"/fixture":{}}))
add("unknown-key",2,setc(**{"fixture,unknown":b""}))
for name,p in [("empty",b""),("one-NUL",b"\0"),("unterminated",b"text"),("embedded-NUL",b"x\0y\0"),
               ("CR",b"x\r\0"),("nonascii",b"x\x80\0"),("oversize",b"x"*4096+b"\0")]:
    add("mmi-"+name,3,setc(**{"mmi,bootconfig":p}))
add("mmi-absent",0,drop("mmi,bootconfig"),status=1)
add("mmi-limit",0,setc(**{"mmi,bootconfig":b"x"*4095+b"\0"}),status=1)
add("mmi-tab-LF",0,setc(**{"mmi,bootconfig":b"x\t=\ny\n\0"}),status=1)
add("bootargs-absent",4,drop("bootargs"))
for name,p in [("empty",b""),("one-NUL",b"\0"),("unterminated",b"x"),("embedded-NUL",b"x\0y\0"),
               ("oversize",b"x"*2048+b"\0")]:
    add("bootargs-"+name,4,setc(bootargs=p))
for name,p in [("double-quote",b'x="y"\0'),("single-quote",b"x='y'\0"),("backslash",b"x=\\y\0"),
               ("LF",b"x\ny\0"),("CR",b"x\ry\0"),("control",b"x\x01y\0")]:
    add("bootargs-"+name,5,setc(bootargs=p))
for i,k in enumerate(("mem=","memmap=","initrd=","cma=","crashkernel=","elfcorehdr=","acpi=","efi=",
                      "rodata=off","arm64_sw.rodataoff=","hugetlb_cma=","movablecore=","kernelcore=")):
    add("forbidden-prefix-"+str(i),6,setc(bootargs=string("fixture=1 "+k+"1")))
add("bootargs-limit",0,setc(bootargs=b"x"*2047+b"\0"),status=1)
add("bootargs-tabs",0,setc(bootargs=string("fixture=1\tfixture2=2")),status=1)
add("nokaslr",0,setc(bootargs=string("nokaslr")),status=1)
add("linux-stdout-path",7,setc(**{"linux,stdout-path":string("serial0")}))
add("stdout-invalid",8,setc(**{"stdout-path":string("serial1:115200n8")}))
add("stdout-empty",8,setc(**{"stdout-path":b""}))
add("stdout-alias-bad",8,lambda n:(n[CH].update({"stdout-path":string("serial0:115200n8")}),n["/aliases"].update(serial0=string("/bad"))))
add("stdout-alias-missing",8,lambda n:(n[CH].update({"stdout-path":string("serial0:115200n8")}),n.pop("/aliases")))
add("stdout-alias-valid",0,setc(**{"stdout-path":string("serial0:115200n8")}),status=1)
add("stdout-absent",0,drop("stdout-path"),status=1)
add("template-console",9,template_edit=lambda n:n[CH].update({"stdout-path":string("bad")}))
add("template-alias",9,template_edit=lambda n:n["/aliases"].update(serial0=string("/bad")))
add("kaslr-width",10,setc(**{"kaslr-seed":cells(1)}))
add("kaslr-absent",0,drop("kaslr-seed"),status=1)
add("rng-empty",11,setc(**{"rng-seed":b""}))
# Nonuniform, deterministic synthetic bytes, including NUL and high bytes.
def seed(length):
    return bytes((i*73+19)%256 for i in range(length))
add("rng-one",0,setc(**{"rng-seed":seed(1)}),status=1)
add("rng-old-max",0,setc(**{"rng-seed":seed(256)}),status=1)
add("rng-257",0,setc(**{"rng-seed":seed(257)}),status=1)
add("rng-max",0,setc(**{"rng-seed":seed(512)}),status=1)
add("rng-oversize",11,setc(**{"rng-seed":seed(513)}))
add("rng-max-initrd-failure",12,lambda n:(n[CH].update({"rng-seed":seed(512)}),n[CH].pop("linux,initrd-end")))
add("rng-max-nokaslr",0,setc(**{"rng-seed":seed(512),"bootargs":string("nokaslr")}),status=1)
add("rng-oversize-before-initrd",11,lambda n:(n[CH].update({"rng-seed":seed(513)}),n[CH].pop("linux,initrd-end")))
add("rng-absent",0,drop("rng-seed"),status=1)
for k in ("linux,initrd-start","linux,initrd-end"):
    add(k+"-absent",12,drop(k))
    add(k+"-width",12,setc(**{k:b"x"*12}))
add("initrd-order",13,setc(**{"linux,initrd-start":num(INITRD[1])}))
add("initrd-past-limit",13,setc(**{"linux,initrd-end":num((1<<48)+PAGE)}))
add("initrd-window",14,setc(**{"linux,initrd-start":num(1<<36),"linux,initrd-end":num((1<<36)+PAGE)}))
# Shape/whitelist/helpers/console/seed/initrd first failure precedence.
add("shape-before-keys",1,lambda n:(n[CH].update({"unknown":b""}),n.update({CH+"/child":{}})))
add("keys-before-mmi",2,setc(**{"unknown":b"","mmi,bootconfig":b""}))
add("mmi-before-args",3,setc(**{"mmi,bootconfig":b"","bootargs":b""}))
add("args-shape-before-syntax",4,setc(bootargs=b"'x"))
add("syntax-before-prefix-same-token",5,setc(bootargs=string('mem="1"')))
add("prefix-before-later-syntax",6,setc(bootargs=string('mem=1 x="y"')))
add("syntax-before-later-prefix",5,setc(bootargs=string('x="y" mem=1')))
add("args-before-console",6,setc(**{"bootargs":string("mem=1"),"linux,stdout-path":b""}))
add("linux-console-before-stdout",7,setc(**{"linux,stdout-path":b"","stdout-path":b""}))
add("stdout-before-template",8,setc(**{"stdout-path":b""}),template_edit=lambda n:n[CH].update({"stdout-path":b""}))
add("template-before-seed",9,setc(**{"kaslr-seed":b""}),template_edit=lambda n:n["/aliases"].update(serial0=b""))
add("kaslr-before-rng",10,setc(**{"kaslr-seed":b"","rng-seed":b""}))
add("rng-before-initrd",11,lambda n:(n[CH].update({"rng-seed":b""}),n[CH].pop("linux,initrd-end")))
add("initrd-shape-before-range",12,setc(**{"linux,initrd-start":num(1<<48),"linux,initrd-end":b""}))
# Earlier/later status gates must not leak a CHOSEN site.
add("missing-chosen-earlier-R1",0,lambda n:n.pop(CH),status=9,reason=1)
add("chosen-alias-earlier-R1",0,lambda n:n.update({"/chosen@0":{}}),status=9,reason=1)
add("identity-before-chosen",0,lambda n:(n["/"].update({"qcom,board-id":cells(0,0)}),n[CH].update(bootargs=b"")),status=4)
add("R3-before-chosen",0,lambda n:(n["/ddr-regions"].update(region0=b"x"),n[CH].update(bootargs=b"")),status=9,reason=3)
add("R4-before-chosen",0,lambda n:(n.update({"/mem-offline":{}}),n[CH].update(bootargs=b"")),status=9,reason=4)
add("R5-before-chosen",0,lambda n:(n.update({"/firmware":{},"/firmware/efi":{}}),n[CH].update(bootargs=b"")),status=9,reason=5)
add("chosen-before-memory",4,lambda n:(n[CH].update(bootargs=b""),n[MEM].pop("reg")))
add("usable-range-shape-MEMORY",0,setc(**{"linux,usable-memory-range":cells(1)}),status=5)
add("usable-range-outside-MEMORY",0,setc(**{"linux,usable-memory-range":num(0xf0000000,PAGE)}),status=5)
add("memory-later",0,lambda n:n[MEM].pop("reg"),status=5)
add("placement-later",0,status=7,source=IMAGE[0])
add("reservation-later",0,lambda n:n.update({RM+"/fixture-conflict":{"reg":num(IMAGE[0],PAGE)}}),status=8)
add("dynamic-later",0,lambda n:n[RM+"/mem_dump_region"].update({"alloc-ranges":num(0x100800000,0x200000)}),status=10)
add("space-later",0,status=11,capacity=4096)
env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
seen=set(); selected=0
with tempfile.TemporaryDirectory(prefix="chosen-host-") as tmp:
    d=Path(tmp);fw=d/"source";t=d/"template";out=d/"out"
    for name,site,status,reason,n,template_data,source,extent,capacity in cases:
        raw=make_fdt(n,[HEADER]);fw.write_bytes(raw);t.write_bytes(template_data)
        end=source+((len(raw)+PAGE-1)&~(PAGE-1))
        args=[str(t),str(fw),str(out),str(status),"1",hex(IMAGE[0]),hex(IMAGE[1]),
              hex(source),hex(end),str(capacity),str(CAP),str(len(raw) if extent is None else extent),str(reason)]
        results=[]
        for exe in (original,probe):
            out.unlink(missing_ok=True)
            changed=name in ("rng-257","rng-max","rng-max-initrd-failure","rng-max-nokaslr")
            old=exe==original and changed
            expected_status,expected_site=(6,11) if old else (status,site)
            argv=args.copy();argv[3]=str(expected_status)
            line=sp.check_output([str(exe)]+argv,text=True,env=env).strip()
            expected=f"reason={reason} site={expected_site} status={expected_status} valid=1"
            assert line==expected,(name,line,expected)
            assert fw.read_bytes()==raw and t.read_bytes()==template_data
            assert out.exists()==(expected_status==1)
            result=out.read_bytes() if out.exists() else None
            if result is not None:
                chosen=dt["parse_fdt"](result)[CH].props
                assert chosen.get("rng-seed")==n[CH].get("rng-seed"),(name,"complete RNG bytes")
                if name in ("nokaslr","rng-max-nokaslr"):
                    assert "kaslr-seed" not in chosen,(name,"nokaslr")
                else:
                    assert chosen.get("kaslr-seed")==n[CH].get("kaslr-seed"),(name,"KASLR bytes")
            results.append(result)
        if name not in ("rng-257","rng-max","rng-max-initrd-failure","rng-max-nokaslr"):
            assert results[0]==results[1],name
        else:
            assert results[0] is None,name
        if status==1: selected+=1
        if site:seen.add(site)
        print(f"PASS {name}: {status}/1/{reason} site={site}"+(f" output={digest(results[1])}" if status==1 else ""),flush=True)
assert seen==set(range(1,15))
print(f"PASS {len(cases)} LED baseline/candidate controls; {selected} selected outputs; exact complete RNG/KASLR copy, retirement and all 14 sites",flush=True)
