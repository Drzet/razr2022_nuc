#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Sanitized stock-A names in synthetic fixtures; never a live tree replay."""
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
assert digest(template_raw)=="4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065"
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
# Names from the sanitized stock-A report only. All values here are
# invented inert fixtures, not observed schema, data or live arguments.
# The second masked serial key is deliberately represented by a synthetic
# placeholder, not a guessed actual name. linux,serialno is report-listed.
EXTRA=(
    "mmi,displayport","mmi,ecompass","mmi,fps","mmi,nfc","mmi,uwb",
    "mmi,battid","mmi,display_auto_detect","mmi,display_auto_detect_s",
    "mmi,panel_ver","mmi,panel_ver_s","mmi,panel_id","mmi,panel_id_s",
    "mmi,panel_name","mmi,panel_name_s","mmi,msm_hw","mmi,prod_id",
    "linux,serialno","linux,serial-fixture-placeholder","linux,hwrev",
    "mmi,chipid","mmi,boot_seq","mmi,mbmversion","mmi,powerup_reason",
)
STORAGE=CH+"/mmi,storage"
SIGS=CH+"/mmi,bl_sigs"
STOCK_CONSOLE=string("/soc/qcom,qup_uart@99c000:115200n8")
def control(n):
    n[CH].update({"stdout-path":STOCK_CONSOLE,"bootargs":string("console=null")})
    n[CH].pop("rng-seed",None)
def storage(n):
    n[STORAGE]={k:b"" for k in ("firmware","product","manufacturer","size","type")}
def signatures(n):
    # Punctuation is intentionally tested through libfdt structural checks,
    # not a dtc source-name lint bypass or an actual signature payload.
    n[SIGS]={k:(b"\0" if k=="0" else b"") for k in "A@?>=<;:9876543210"}
def keys(n):
    n[CH].update({k:b"" for k in EXTRA})
def edit(*funcs):
    return lambda n:[f(n) for f in funcs]
def remove(path):
    return lambda n:n.pop(path)
def remove_keys(n):
    for k in EXTRA:n[CH].pop(k)
add("baseline",0,status=1)
add("stock-stdout-path-only",0,setc(**{"stdout-path":STOCK_CONSOLE}),status=1)
add("plain-console-null-only",0,setc(bootargs=string("console=null")),status=1)
add("stock-console-controls-no-rng",0,control,status=1)
add("storage-empty-child",1,edit(control,lambda n:n.update({STORAGE:{}})))
add("storage-property-shape",1,edit(control,storage))
add("signatures-empty-child",1,edit(control,lambda n:n.update({SIGS:{}})))
add("signatures-punctuation-shape",1,edit(control,signatures))
add("both-children-only",1,edit(control,storage,signatures))
for i,k in enumerate(EXTRA):
    add("extra-key-"+str(i),2,edit(control,setc(**{k:b""})))
add("reported-extra-key-set-only",2,edit(control,keys))
add("storage-before-extra-keys",1,edit(control,storage,keys))
add("signatures-before-extra-keys",1,edit(control,signatures,keys))
add("both-children-before-extra-keys",1,edit(control,storage,signatures,keys))
add("remove-storage-still-site1",1,edit(control,storage,signatures,keys,remove(STORAGE)))
add("remove-signatures-still-site1",1,edit(control,storage,signatures,keys,remove(SIGS)))
add("remove-both-children-site2",2,edit(control,storage,signatures,keys,remove(STORAGE),remove(SIGS)))
add("remove-extra-keys-still-site1",1,edit(control,storage,signatures,keys,remove_keys))
add("remove-both-families-selected",0,edit(control,storage,signatures,keys,remove(STORAGE),remove(SIGS),remove_keys),status=1)
add("keys-before-malformed-bootargs",2,edit(control,keys,setc(bootargs=b"")))
add("children-before-keys-and-bad-bootargs",1,edit(control,storage,signatures,keys,setc(bootargs=b"")))
add("console-control-negative-forbidden-token",6,edit(control,setc(bootargs=string("console=null mem=1"))))
add("console-control-negative-linux-stdout",7,edit(control,setc(**{"linux,stdout-path":STOCK_CONSOLE})))
add("console-control-negative-other-stdout",8,edit(control,setc(**{"stdout-path":string("serial1:115200n8")})))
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
            line=sp.check_output([str(exe)]+args,text=True,env=env).strip()
            expected=f"reason={reason} "+(f"site={site} " if exe==probe else "")+f"status={status} valid=1"
            assert line==expected,(name,line,expected)
            assert fw.read_bytes()==raw and t.read_bytes()==template_data
            assert out.exists()==(status==1)
            results.append(out.read_bytes() if out.exists() else None)
        assert results[0]==results[1],name
        if status==1: selected+=1
        if site:seen.add(site)
        print(f"PASS {name}: {status}/1/{reason} site={site}"+(f" output={digest(results[0])}" if status==1 else ""),flush=True)
assert seen=={1,2,6,7,8}
print(f"PASS {len(cases)} previous/reporting controls; {selected} exact selected outputs; stock shape precedence",flush=True)
