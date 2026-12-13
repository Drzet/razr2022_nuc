#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Round 53: compile and independently check nonbootable memory fragments.

The old 2048 MiB virt profile cannot cover the high pools. This *new
synthetic profile* keeps R51 pool constraints, fixed exclusions and high-bank
geometry, adds low loader backing, and requires a separately resolved future
kernel config. No QEMU run, allocator simulation, board DT or boot image.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess as sp
import tempfile

from run import dt

HERE=Path(__file__).resolve().parent
K="87a3382fb72119e68536469e615ea9bc8d94f3e0"
DTC="2d10aa2afe35527728db30b35ec491ecb6959e5c"
QEMU="1600b9f46b1bd08b00fe86c46ef6dbb48cbe10d6"
R51="f676b2d28632733a1296c0cd5356b059bacb86c1"
M=1<<20
RAM=(0x40000000,0x113800000)
BOOT=(0x40000000,0x60000000)
LOW=(0x40000000,0xef000000)
HIGH=(0x110000000,0x113800000)
ALT=(0x100000000,0x102800000)
COMPETE=(0x110000000,0x112800000)
DUP=(0x80000000,0x80600000)
PARTIAL=(0x85100000,0x85300000)
BASE="round47-native-base-v1"
OVERLAY="round47-pvt-c000-v1"
ROOT={"/":{"#address-cells":struct.pack(">I",2),"#size-cells":struct.pack(">I",2),
           "compatible":b"test,oneli-reservation-fixture\0",
           "oneli,native-base":BASE.encode()+b"\0","oneli,native-overlay":OVERLAY.encode()+b"\0"},
      "/reserved-memory":{"#address-cells":struct.pack(">I",2),"#size-cells":struct.pack(">I",2),
                          "ranges":b""}}
CASES={"baseline":([LOW,HIGH],[]),
       "alternate-fit":([LOW,ALT,HIGH],[COMPETE,DUP]),
       "no-alternate-fit":([LOW,HIGH],[COMPETE,DUP]),
       "partial-overlap":([LOW,ALT,HIGH],[COMPETE,PARTIAL])}

def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pair(a,b):return struct.pack(">QQ",a,b-a)
def u64(n):return struct.pack(">Q",n)
def overlaps(a,b):return a[0]<b[1] and b[0]<a[1]
def contains(a,b):return a[0]<=b[0]<b[1]<=a[1]
def fixed_name(n,a):return n+"@"+format(a,"x")

def load(path):
    raw=path.read_bytes()
    need(blob(raw)==R51,"R51 producer identity")
    d=json.loads(raw)
    need(d["kernel"]==K and d["runtime_ownership"] is None and not d["actual_cma_execution"],
         "R51 scope")
    fixed=[(n,int(a,16),int(a,16)+int(z,16),nm) for n,a,z,nm in d["fixed_spans"]]
    pools=[(n,z,a,int(s,16),int(e,16),r,default,nm) for n,z,a,s,e,r,default,nm in d["pool_constraints"]]
    need(len(fixed)==42 and sum(x[3] for x in fixed)==41,"fixed count/attributes")
    need(len(pools)==14 and sum(x[1] for x in pools)==468*M and sum(x[6] for x in pools)==1,
         "pool identity")
    need(d["synthetic_banks"]==[["0x80000000","0xef000000"],["0x110000000","0x113800000"],["0x100000000","0x102800000"]]
         and [int(x,16) for x in d["header"]]==list(COMPETE),"R51 high-bank geometry")
    return fixed,pools

def geometry(fixed,pools):
    # Explicit, *not an allocator model*: an independent disjoint witness
    # for possible placement, and a necessary high-bank capacity bound.
    need((RAM[1]-RAM[0])//M==3384 and RAM[1]-RAM[0]==3384*M,"backing extent")
    need(contains(LOW,BOOT) and LOW[1]<ALT[0]<ALT[1]<HIGH[0],"bank layout")
    fixed_spans=[(a,b) for _,a,b,_ in fixed]
    need(all(contains(LOW,x) and not overlaps(x,BOOT) for x in fixed_spans),"fixed backing")
    need(all(not overlaps(a,b) for i,a in enumerate(fixed_spans) for b in fixed_spans[i+1:]),
         "fixed overlap")
    high=[p for p in pools if p[3]>=2**32]
    low=[p for p in pools if p[3]<2**32]
    need([p[0] for p in high]==["va_md_mem_region","demura_heap_region"]
         and sum(p[1] for p in high)==56*M and sum(p[1] for p in low)==412*M,"pool windows")
    need(COMPETE[0]==HIGH[0] and HIGH[1]-COMPETE[1]==16*M and ALT[1]-ALT[0]==40*M,
         "high capacity differential")
    need(any((a,b)==DUP and nm for _,a,b,nm in fixed),"exact NOMAP duplicate")
    # Partial spans tail of cdsp_secure_heap and following hole.
    need(any(overlaps(PARTIAL,x) and not contains(x,PARTIAL) for x in fixed_spans),
         "partial overlap geometry")
    # At least one page is uncovered even by the entire fixed union.
    need(any(not any(a<=p<b for a,b in fixed_spans) for p in range(*PARTIAL,4096)),"partial uncovered span")
    out={}
    for case,(banks,headers) in CASES.items():
        need(all(contains(RAM,x) for x in banks) and all(contains(banks[0],x) for x in fixed_spans),
             "backing geometry")
        need(all(any(contains(x,h) for x in banks) for h in headers),"header backing")
        need(all(not overlaps(a,b) for i,a in enumerate(banks) for b in banks[i+1:]),"bank overlap")
        witness={}
        if case in ("baseline","alternate-fit"):
            cursor=BOOT[1]
            for p in pools:
                n,z,a,s,e,r,d,nm=p
                if n=="va_md_mem_region":start=COMPETE[1]
                elif n=="demura_heap_region":start=ALT[0] if case=="alternate-fit" else COMPETE[0]
                else:start=cursor;cursor+=z
                span=(start,start+z)
                need(start%max(a,2*M)==0 and contains((s,e),span) and
                     any(contains(bank,span) for bank in banks) and
                     not overlaps(span,BOOT) and all(not overlaps(span,x) for x in fixed_spans+headers+list(witness.values()))
                     and (span[1]<=2**32 or span[0]>=2**32),"witness "+n)
                witness[n]=span
            need(len(witness)==14,"witness count")
        out[case]={"banks":[[hex(a),hex(b)] for a,b in banks],
                   "headers":[[hex(a),hex(b)] for a,b in headers],
                   "geometric_witness":{n:[hex(a),hex(b)] for n,(a,b) in witness.items()},
                   "high_required_bytes":56*M,
                   "high_available_bytes":sum(b-a for a,b in banks if a>=2**32)-(40*M if COMPETE in headers else 0)}
    need(out["no-alternate-fit"]["high_available_bytes"]==16*M,"necessary no-fit")
    return out

def cells(*n):return "<"+" ".join(f"0x{x:08x}" for v in n for x in (v>>32,v&0xffffffff))+">"
def generate(case,fixed,pools):
    banks,headers=CASES[case]
    lines=["/dts-v1/;"]+[f"/memreserve/ {a:#x} {b-a:#x};" for a,b in headers]
    lines+=["/ {",' compatible = "test,oneli-reservation-fixture";',
            ' #address-cells = <2>; #size-cells = <2>;',
            f' oneli,native-base = "{BASE}";',f' oneli,native-overlay = "{OVERLAY}";',
            ' memory@40000000 { device_type = "memory"; reg = '+cells(*[v for a,b in banks for v in (a,b-a)])+'; };',
            ' reserved-memory { #address-cells = <2>; #size-cells = <2>; ranges;']
    for n,a,b,nm in fixed:
        lines.append("  "+fixed_name(n,a)+" { reg = "+cells(a,b-a)+";"+(" no-map;" if nm else "")+" };")
    for n,z,a,s,e,r,d,nm in pools:
        need(r and not nm,"producer pool flags")
        lines+=["  "+n+' { compatible = "shared-dma-pool"; reusable; size = '+cells(z)+";",
                 "   alloc-ranges = "+cells(s,e-s)+";"]
        if a:lines.append("   alignment = "+cells(a)+";")
        if d:lines.append("   linux,cma-default;")
        lines.append("  };")
    lines+=[" };","};"]
    return "\n".join(lines)+"\n"

def decode_header(raw):
    need(40<=len(raw)<=2*M,"FDT size")
    magic,total,so,st,ro,ver,last,_,sl,sz=struct.unpack_from(">10I",raw)
    need(magic==0xd00dfeed and total==len(raw) and ver==17 and last==16,"FDT header")
    need(ro>=40 and ro%8==0 and so%4==0 and ro+16<=so<=so+sz<=st<=st+sl<=total,"FDT section bounds")
    headers=[]
    for p in range(ro,so-15,16):
        a,z=struct.unpack_from(">QQ",raw,p)
        if a==0 and z==0:
            need(not any(raw[p+16:so]),"header padding")
            return headers
        need(z and a+z<=2**64-1,"header range")
        headers.append((a,a+z))
    raise ValueError("header terminator")

def check_dtb(path,case,fixed,pools,tools):
    raw=path.read_bytes()
    banks,headers=CASES[case]
    need(decode_header(raw)==headers,"header entries")
    # Existing independent byte parser; libfdt fdtget cross-checks child
    # order and property lists so duplicate collapsed keys cannot pass.
    nodes=dt["parse_fdt"](raw)
    expected={p:dict(v) for p,v in ROOT.items()}
    expected["/memory@40000000"]={"device_type":b"memory\0","reg":b"".join(pair(a,b) for a,b in banks)}
    order=[]
    for n,a,b,nm in fixed:
        name=fixed_name(n,a); order.append(name)
        expected["/reserved-memory/"+name]={"reg":pair(a,b)}
        if nm:expected["/reserved-memory/"+name]["no-map"]=b""
    for n,z,a,s,e,r,d,nm in pools:
        order.append(n)
        props={"compatible":b"shared-dma-pool\0","reusable":b"","size":u64(z),"alloc-ranges":pair(s,e)}
        if a:props["alignment"]=u64(a)
        if d:props["linux,cma-default"]=b""
        expected["/reserved-memory/"+n]=props
    need(set(nodes)==set(expected),"unexpected topology")
    def get(*args):
        return sp.check_output([str(tools/"fdtget"),*args],text=True,stderr=sp.STDOUT).splitlines()
    need(get("-l",str(path),"/reserved-memory")==order,"fixed/pool child order")
    need(get("-l",str(path),"/")==["memory@40000000","reserved-memory"],"root child order")
    for name,p in expected.items():
        actual=nodes[name].props
        need(actual==p,"property mismatch "+name)
        keys=get("-p",str(path),name)
        need(len(keys)==len(p) and set(keys)==set(p),"duplicate/missing property "+name)
        need(get("-l",str(path),name)==(order if name=="/reserved-memory" else
             ["memory@40000000","reserved-memory"] if name=="/" else []),"unexpected children "+name)
    return {"dtb_sha256":sha(raw),"bytes":len(raw),"nodes":len(nodes),
            "header_entries":len(headers),"fixed":len(fixed),"pools":len(pools),"readback":"pass"}

def compile_dts(tools,src,dst):
    sp.run([str(tools/"dtc"),"-q","-I","dts","-O","dtb","-o",str(dst),str(src)],check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tools",type=Path,required=True)
    p.add_argument("--producer",type=Path,default=HERE/"round51-results.json")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    tools=a.tools.resolve()
    need(sp.check_output(["git","-C",str(tools),"rev-parse","HEAD"],text=True).strip()==DTC,"dtc pin")
    fixed,pools=load(a.producer)
    geo=geometry(fixed,pools)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    results={};neg=[]
    for case in CASES:
        src=out/(case+".dts");dst=out/(case+".dtb")
        src.write_text(generate(case,fixed,pools));compile_dts(tools,src,dst)
        results[case]=dict(geo[case],**check_dtb(dst,case,fixed,pools,tools),dts_sha256=sha(src.read_bytes()))
    with tempfile.TemporaryDirectory(prefix="round53-") as name:
        w=Path(name)
        original=(out/"alternate-fit.dts").read_text()
        # Compile genuine altered trees; require the independent checker
        # to reject them, not just dtc errors.
        mutations=[
            ("lost-header",original.replace("/memreserve/ 0x110000000 0x2800000;\n",""),"header entries"),
            ("changed-duplicate",original.replace("/memreserve/ 0x80000000 0x600000;","/memreserve/ 0x80000000 0x500000;"),"header entries"),
            ("lost-nomap",original.replace("hyp_mem@80000000 { reg = <0x00000000 0x80000000 0x00000000 0x00600000>; no-map;","hyp_mem@80000000 { reg = <0x00000000 0x80000000 0x00000000 0x00600000>;"),"property mismatch /reserved-memory/hyp_mem"),
            ("wrong-size",original.replace("size = <0x00000000 0x01000000>;","size = <0x00000000 0x01400000>;",1),"property mismatch /reserved-memory/sp_region"),
            ("wrong-alignment",original.replace("alignment = <0x00000000 0x00400000>;","alignment = <0x00000000 0x00200000>;",1),"property mismatch /reserved-memory/sp_region"),
            ("wrong-window",original.replace("alloc-ranges = <0x00000000 0x00000000 0x00000000 0xffffffff>;","alloc-ranges = <0x00000000 0x00000000 0x00000000 0xfffffffe>;",1),"property mismatch /reserved-memory/sp_region"),
            ("missing-reusable",original.replace(" reusable;","",1),"property mismatch /reserved-memory/sp_region"),
            ("missing-default",original.replace("   linux,cma-default;\n",""),"property mismatch /reserved-memory/linux,cma"),
            ("stale-marker",original.replace(BASE,"round53-invalid"),"property mismatch /"),
            ("swapped-pool-order",original.replace("  sp_region {","  swap_temp {",1).replace("  linux,cma {","  sp_region {",1).replace("  swap_temp {","  linux,cma {",1),"fixed/pool child order"),
        ]
        for label,content,reason in mutations:
            need(content!=original,"ineffective mutation "+label)
            src=w/(label+".dts");dst=w/(label+".dtb")
            src.write_text(content);compile_dts(tools,src,dst)
            try:check_dtb(dst,"alternate-fit",fixed,pools,tools)
            except ValueError as exc:need(reason in str(exc),label+": "+str(exc))
            else:raise AssertionError("unexpected accepted mutation "+label)
            neg.append({"name":label,"expected_rejection":reason})
        for label,wrong in [("lost-alternate-bank","no-alternate-fit"),("crossed-partial-header","partial-overlap")]:
            try:check_dtb(out/(wrong+".dtb"),"alternate-fit",fixed,pools,tools)
            except ValueError as exc:
                reason="property mismatch /memory@40000000" if label=="lost-alternate-bank" else "header entries"
                need(reason in str(exc),label+": "+str(exc))
            else:raise AssertionError(label)
            neg.append({"name":label,"expected_rejection":reason})
    summary={"scope":"host encoding/geometry only; no QEMU or allocator/CMA execution",
             "kernel":K,"dtc":DTC,"qemu_source":QEMU,"round51_git_blob":R51,
             "old_virt_ram_mib":2048,"required_virt_ram_mib":3384,
             "backing":[hex(v) for v in RAM],"loader_envelope":[hex(v) for v in BOOT],
             "future_config":{"CMA":True,"DMA_CMA":True,"OF_RESERVED_MEM":True,
                              "CMA_AREAS_minimum_free":14,"effective_cma_alignment":2*M,
                              "adapter_substitution":False,"actual_config_verified":False},
             "cases":results,"mutations":neg,"passed":len(results)+len(neg),
             "fault_injection_reuse":"alternate-fit",
             "runtime_ownership":None,"kernel_execution":False}
    raw=json.dumps(summary,indent=2,sort_keys=True)+"\n"
    (out/"results.json").write_text(raw)
    print("ROUND53_JSON "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    print("ROUND53_PASS",summary["passed"])
if __name__=="__main__":main()
