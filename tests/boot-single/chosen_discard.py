#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Production discard policy vs exact reporting projection; synthetic values only."""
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
from chosen_discard_fixture import (WORDS,LONGS,STRINGS,FIXED,TAGS,STORAGE,SIGS,txt,root,storage,tags,full,project,values)
from loader_candidate import padded
def edit(*fs):
    return lambda n:[f(n) for f in fs]
def child(p,props):
    return lambda n:n.update({p:props.copy()})
def change(p,k,v):
    return lambda n:n[p].update({k:v})
def delete(p,k):
    return lambda n:n[p].pop(k)
def dup(p,k):
    return lambda n:n.update({p:Duplicate(n[p],k)})
def observed(n):
    # Preserve generated placement/seeds, not owner data.
    n[CH]={"bootargs":b"x"*764+b"\0","stdout-path":string("/soc/qcom,qup_uart@99c000:115200n8"),
           "phandle":cells(123),"mmi,bootconfig":txt(1287),
           **{k:n[CH][k] for k in ("linux,initrd-start","linux,initrd-end","kaslr-seed")}}
    full(n)
    assert len(n[CH])==30 and values(n)==998
add("baseline",0,status=1)
add("observed-shape",0,observed,status=1)
def assert_max(n):
    assert values(n)==2592
add("all-max",0,lambda n:(full(n,True),assert_max(n)),status=1)
add("all-min",0,edit(lambda n:n[CH].update({**root(),**{k:txt(2) for k in STRINGS if k not in FIXED}}),
    child(STORAGE,{"type":string("UFS"),"size":string("0GB"),"manufacturer":txt(2),"product":txt(2),"firmware":txt(2)}),
    child(SIGS,{"0":b"\0"})),status=1)
for k,v in root().items():
    add("individual-"+k,0,setc(**{k:v}),status=1)
    for name,w in (("empty",b""),("short",v[:-1]),("long",v+b"x")):
        # Variable strings can accept shorter *valid* text; v[:-1] is unterminated.
        add(k+"-"+name,2,setc(**{k:w}))
    if k in STRINGS:
        for name,w in (("embedded",b"\0"+v[1:]),("control",b"\x1f"+v[1:]),
                       ("high",b"\x80"+v[1:]),("unterminated",v[:-1]+b"x")):
            add(k+"-"+name,2,setc(**{k:w}))
        if k not in FIXED:
            add(k+"-min",0,setc(**{k:txt(2)}),status=1)
    add(k+"-duplicate",1,edit(setc(**{k:v}),dup(CH,k)))
for k in ("linux,serialno","linux,serial-fixture-placeholder","linux,serialother",
          "mmi,unknown","mmi,factory-cable","mmi,bare_board","mmi,esd","mmi,battery"):
    add("unknown-"+k,2,setc(**{k:cells(1)}))
add("storage-only",0,child(STORAGE,storage()),status=1)
for k,v in storage().items():
    add("storage-missing-"+k,1,edit(child(STORAGE,storage()),delete(STORAGE,k)))
    add("storage-duplicate-"+k,1,edit(child(STORAGE,storage()),dup(STORAGE,k)))
    add("storage-unterminated-"+k,1,edit(child(STORAGE,storage()),change(STORAGE,k,v[:-1]+b"x")))
    add("storage-embedded-"+k,1,edit(child(STORAGE,storage()),change(STORAGE,k,b"\0"+v[1:])))
for k,cap in (("manufacturer",9),("product",17),("firmware",5)):
    add("storage-long-"+k,1,edit(child(STORAGE,storage()),change(STORAGE,k,txt(cap+1))))
for v in ("EMMC","UKNOWN","ufs","UFSx"):
    add("storage-type-"+v,1,edit(child(STORAGE,storage()),change(STORAGE,"type",string(v))))
for v in ("-1GB","01GB","4294967296GB","1GBx","1 GB","GB","12345678901GB"):
    add("storage-size-"+v,1,edit(child(STORAGE,storage()),change(STORAGE,"size",string(v))))
for count in (1,2,18):
    add("tags-prefix-"+str(count),0,child(SIGS,tags(count=count)),status=1)
add("tags-reversed",0,child(SIGS,dict(reversed(list(tags().items())))),status=1)
add("storage-reversed",0,child(STORAGE,dict(reversed(list(storage().items())))),status=1)
for name,props in (("empty",{}),("no-zero",{"1":txt(2)}),("zero-nonempty",{"0":txt(2)}),
                   ("gap",{"0":b"\0","2":txt(2)}),("B",{**tags(),"B":txt(2)}),
                   ("bad-name",{"0":b"\0","01":txt(2)}),("empty-value",{"0":b"\0","1":b""}),
                   ("empty-nonzero",{"0":b"\0","1":b"\0"}),("large",{"0":b"\0","1":txt(139)}),
                   ("unterminated",{"0":b"\0","1":b"x"*138}),("embedded",{"0":b"\0","1":b"x\0x\0"}),
                   ("control",{"0":b"\0","1":b"\x1f\0"})):
    add("tags-"+name,1,child(SIGS,props))
add("tags-duplicate",1,edit(child(SIGS,tags()),dup(SIGS,"0")))
for p,props in ((STORAGE,storage()),(SIGS,tags())):
    for k in ("compatible","reg","phandle","status","name","ranges","interrupts"):
        add(p+"-authority-"+k,1,edit(child(p,props),change(p,k,b"x")))
    add(p+"-nested",1,edit(child(p,props),child(p+"/nested",{})))
    add(p+"-unit-alias",1,child(p+"@0",props))
    add(p+"-hidden-offline",0,edit(child(p,props),child(p+"/hidden",{"compatible":string("qcom,mem-offline")})),status=9,reason=4)
class DuplicateNode(dict):
    def __init__(self,n,p):
        super().__init__(n);self.path=p
    def __iter__(self):
        return iter(list(super().__iter__())+[self.path])
for p,props in ((STORAGE,storage()),(SIGS,tags())):
    add(p+"-duplicate-node",1,child(p,props))
    row=list(cases[-1]);row[4]=DuplicateNode(row[4],p);cases[-1]=tuple(row)
add("unknown-child",1,child(CH+"/unknown",{}))
add("shape-before-key",1,edit(child(STORAGE,{}),setc(**{"unknown":b""})))
add("key-before-mmi",2,edit(full,setc(**{"mmi,battid":b"","mmi,bootconfig":b""})))
add("valid-meta-mmi",3,edit(full,setc(**{"mmi,bootconfig":b""})))
add("valid-meta-args",4,edit(full,setc(bootargs=b"")))
add("valid-meta-syntax",5,edit(full,setc(bootargs=string('x="y"'))))
add("valid-meta-forbidden",6,edit(full,setc(bootargs=string("mem=1"))))
add("valid-meta-linux-console",7,edit(full,setc(**{"linux,stdout-path":b""})))
add("valid-meta-console",8,edit(full,setc(**{"stdout-path":b""})))
add("valid-meta-template",9,full,template_edit=lambda n:n[CH].update({"stdout-path":b""}))
add("valid-meta-kaslr",10,edit(full,setc(**{"kaslr-seed":b""})))
add("valid-meta-rng",11,edit(full,setc(**{"rng-seed":b""})))
add("valid-meta-initrd-width",12,edit(full,setc(**{"linux,initrd-end":b""})))
add("valid-meta-initrd-range",13,edit(full,setc(**{"linux,initrd-end":num(INITRD[0])})))
add("valid-meta-initrd-window",14,edit(full,setc(**{"linux,initrd-start":num(1<<36),"linux,initrd-end":num((1<<36)+PAGE)})))
add("valid-meta-memory",0,edit(full,delete(MEM,"reg")),status=5)
add("valid-meta-placement",0,full,status=7,source=IMAGE[0])
add("valid-meta-reservation",0,edit(full,child(RM+"/fixture-conflict",{"reg":num(IMAGE[0],PAGE)})),status=8)
add("valid-meta-dynamic",0,edit(full,change(RM+"/mem_dump_region","alloc-ranges",num(0x100800000,0x200000))),status=10)
add("valid-meta-space",0,full,status=11,capacity=4096)
add("valid-meta-r1",0,edit(full,child("/chosen@0",{})),status=9,reason=1)
add("valid-meta-r2",0,edit(full,child("/ddr-regions/extra",{})),status=9,reason=2)
add("valid-meta-r3",0,edit(full,change("/ddr-regions","region0",b"x")),status=9,reason=3)
add("valid-meta-r4",0,edit(full,child("/mem-offline",{})),status=9,reason=4)
add("valid-meta-r5",0,edit(full,child("/firmware",{}),child("/firmware/efi",{})),status=9,reason=5)
add("valid-meta-identity",0,edit(full,change("/","qcom,board-id",cells(0,0))),status=4)
env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
seen=set(); selected=0
with tempfile.TemporaryDirectory(prefix="chosen-host-") as tmp:
    d=Path(tmp);fw=d/"source";t=d/"template";out=d/"out"
    for name,site,status,reason,n,template_data,source,extent,capacity in cases:
        raw=make_fdt(n,[HEADER]);fw.write_bytes(raw);t.write_bytes(template_data)
        end=source+((len(raw)+PAGE-1)&~(PAGE-1))
        args=[str(t),str(fw),str(out),str(status),"1",hex(IMAGE[0]),hex(IMAGE[1]),
              hex(source),hex(end),str(capacity),str(CAP),str(len(raw) if extent is None else extent),str(reason)]
        # Both candidate and reference use identical physical source extent.
        # The metadata-free reference is an oracle, never a runtime input edit.
        out.unlink(missing_ok=True)
        line=sp.check_output([str(probe)]+args,text=True,env=env).strip()
        assert line==f"reason={reason} site={site} status={status} valid=1",(name,line)
        assert fw.read_bytes()==raw and t.read_bytes()==template_data
        assert out.exists()==(status==1)
        result=out.read_bytes() if out.exists() else None
        if status==1:
            clean=make_fdt(project(copy.deepcopy(n)),[HEADER])
            # Match exact source extent by adding legal trailing padding.
            assert len(clean)<=len(raw)
            clean=padded(clean,len(raw))
            fw.write_bytes(clean)
            out.unlink()
            ref=sp.check_output([str(original)]+args,text=True,env=env).strip()
            assert ref=="reason=0 site=0 status=1 valid=1",(name,ref)
            assert fw.read_bytes()==clean and out.read_bytes()==result
            selected+=1
        if site:seen.add(site)
        print(f"PASS {name}: {status}/1/{reason} site={site}"+(f" projection={digest(result)}" if result else ""),flush=True)
assert seen==set(range(1,15))
print(f"PASS {len(cases)} discard controls; {selected} byte-identical reference projections",flush=True)
