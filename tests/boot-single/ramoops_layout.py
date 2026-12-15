#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exact selector transactions using the recorded stock layout, not live FDT."""
import copy, os, sys, tempfile, subprocess as sp
from pathlib import Path
from native_run import (evidence,recovered_fixture,make_fdt,dt,cells,num,string,
                        RM,CH,MEM,IMAGE,SOURCE,PAGE,CAP,HEADER,INITRD,digest)
from loader_candidate import REGION,TEXT,TYPE,Duplicate
kernel,stock,report,template,probe=map(Path,sys.argv[1:])
rows,_=evidence(stock,kernel)
base,_=recovered_fixture(rows,report)
base["/ddr-regions"]["region0"]=REGION
base[CH]["mmi,bootconfig"]=TEXT
base[MEM]["ddr_device_type"]=TYPE
S=RM+"/ramoops_mem"
N=RM+"/ramoops@ae000000"
layout={"reg":num(0xae000000,0x60000),"compatible":string("ramoops"),"no-map":b"",
        "record-size":cells(0x20000),"console-size":cells(0x40000)}
assert set(base[S])==set(layout) and base[S]["reg"]==layout["reg"] and base[S]["no-map"]==b""
# The sanitized composition retains lengths; sizes from pinned Cape overlay.
base[S]=dict(layout)
seed=bytes((i*73+19)%256 for i in range(512))
base[CH]["rng-seed"]=seed
template_raw=template.read_bytes()
tn={p:dict(x.props) for p,x in dt["parse_fdt"](template_raw).items()}
if N not in tn:
    # Host cheap gate uses retained RNG512 template plus exact new node.
    tn[N]=dict(layout); template_raw=make_fdt(tn)
else:assert tn[N]==layout
cases=[]
def add(name,status=1,reason=0,site=0,edit=lambda n:None,te=None,image=IMAGE,source=SOURCE,header=None):
    n=copy.deepcopy(base);edit(n)
    t=copy.deepcopy(tn)
    if te:te(t)
    cases.append((name,status,reason,site,n,make_fdt(t) if te else template_raw,image,source,[HEADER] if header is None else header))
def patch(**kw):return lambda n:n[S].update(kw)
def drop(key):return lambda n:n[S].pop(key)
add("stock-derived-rng512")
add("rng513",6,site=11,edit=lambda n:n[CH].update({"rng-seed":seed+b"x"}))
add("rng256",edit=lambda n:n[CH].update({"rng-seed":seed[:256]}))
add("rng-empty",6,site=11,edit=lambda n:n[CH].update({"rng-seed":b""}))
add("rng-absent",edit=lambda n:n[CH].pop("rng-seed"))
add("optional-zero-values",edit=patch(**{x:cells(0) for x in ("mem-type","ecc-size","pmsg-size","ftrace-size")}))
for key,value in (("record-size",cells(0x10000)),("console-size",cells(0x20000)),("record-size",b""),
                  ("record-size",num(0x20000)),("console-size",cells(0)),("mem-type",cells(2)),
                  ("ecc-size",cells(16)),("pmsg-size",cells(4096)),("ftrace-size",cells(4096)),
                  ("no-map",cells(0)),("reg",num(0xae010000,0x60000)),("reg",num(0xae000000,0x40000))):
    # malformed no-map is rejected before the specific ramoops layout gate.
    add("bad-"+key+"-"+str(len(value))+"-"+value.hex(),8 if key=="no-map" else 9,
        reason=0 if key=="no-map" else 10,edit=patch(**{key:value}))
for key in ("record-size","console-size","no-map"):
    add("missing-"+key,9,10,edit=drop(key))
add("missing-stock",9,10,edit=lambda n:n.pop(S))
add("disabled-stock",9,10,edit=patch(status=string("disabled")))
add("wrong-name",9,10,edit=lambda n:n.update({S+"@ae000000":n.pop(S)}))
add("wrong-compatible",8,edit=lambda n:n.update({S:{"reg":layout["reg"],"no-map":b"","compatible":string("fixture,wrong")}}))
add("duplicate-stock",8,edit=lambda n:n.update({S+"-copy":dict(n[S])}))
add("duplicate-property",8,edit=lambda n:n.update({S:Duplicate(n[S],"record-size")}))
add("overlap-stock",8,edit=lambda n:n.update({RM+"/extra@ae010000":{"reg":num(0xae010000,0x1000),"no-map":b""}}))
add("header-alias",8,header=[HEADER,(0xae000000,0xae060000)])
add("image-overlap",7,image=(0xae000000,0xae060000))
add("source-overlap",7,source=0xae000000)
add("template-missing",12,te=lambda n:n.pop(N))
add("template-bad-console",12,te=lambda n:n[N].update({"console-size":cells(0x20000)}))
add("template-bad-address",12,te=lambda n:n[N].update({"reg":num(0xae010000,0x60000)}))
add("unrelated-chosen",6,site=2,edit=lambda n:n[CH].update({"fixture,unknown":b""}))
env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",UBSAN_OPTIONS="halt_on_error=1")
with tempfile.TemporaryDirectory(prefix="ramoops-layout-") as tmp:
    root=Path(tmp);f=root/"source";t=root/"template";out=root/"output"
    for name,status,reason,site,n,tr,img,src,header in cases:
        raw=make_fdt(n,header);f.write_bytes(raw);t.write_bytes(tr);out.unlink(missing_ok=True)
        args=[str(probe),str(t),str(f),str(out),str(status),"1",hex(img[0]),hex(img[1]),hex(src),
              hex(src+((len(raw)+PAGE-1)&~(PAGE-1))),str(CAP-16),str(CAP),str(len(raw)),str(reason)]
        line=sp.check_output(args,text=True,env=env).strip()
        assert line==f"reason={reason} site={site} status={status} valid=1",(name,line)
        assert f.read_bytes()==raw and t.read_bytes()==tr and out.exists()==(status==1)
        if status==1:
            result=dt["parse_fdt"](out.read_bytes())
            matches=[(p,x.props) for p,x in result.items() if p.startswith(RM+"/") and x.props.get("reg")==layout["reg"]]
            assert matches==[(N,layout)] and S not in result
            assert result[CH].props.get("rng-seed")==n[CH].get("rng-seed")
        print("PASS",name,line)
print("PASS",len(cases),"ramoops exact overlap and transaction controls")
