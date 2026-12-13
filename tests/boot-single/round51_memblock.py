#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Round 51: real pinned memblock, original OF helper bodies, modeled setup.

No compiled kernel/DTB, physical memory access, old suite invocation, or
firmware input. Source-derived memory-only projection of R49, not its USB graph.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

HERE=Path(__file__).resolve().parent
K="87a3382fb72119e68536469e615ea9bc8d94f3e0"
MAIN="da9d43da7a9eae1c9c61cef172a2d265946c81f1"
PVT="daf106300b923a55f9d7c03cde0af7c2508e44c1"
R49="78bd1295eda135fed5465f59b36b85b41157536c"
M=1<<20
PAGE=4096
MIN=2*M
# Low bank and synthetic Image/FDT placement reuse R41's fixture envelope;
# initrd relocated to low RAM for this specific synthetic high-bank test.
BANKS=[(0x80000000,0xef000000),(0x110000000,0x113800000),
       (0x100000000,0x102800000)] # third bank only in alternate case
PLACEMENTS=[("image",0xa8000000,0xaa800000),
            ("fdt-backing",0xab000000,0xab200000),
            ("initrd",0xab400000,0xab600000)]
HEADER=(0x110000000,0x112800000) # exact 40MiB competitor for demura
NAMES=("sp_region","linux,cma","va_md_mem_region","user_contig_region",
       "qseecom_region","non_secure_display_region","demura_heap_region",
       "qseecom_ta_region","cnss_wlan_region","audio_cma_region",
       "adsp_heap_region","sdsp_region","cdsp_eva_region","mem_dump_region")
SIZES=(16,32,16,16,20,164,40,32,32,28,12,8,4,48)

def need(x,msg):
    if not x: raise ValueError(msg)

def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pinned_json(p,d):
    b=p.read_bytes()
    need(blob(b)==d,"wrong pinned input "+str(p))
    return json.loads(b)

def read_source(k,p,pins):
    b=(k/p).read_bytes()
    need(sp.check_output(["git","-C",str(k),"show","HEAD:"+p])==b,
         "source differs from pinned checkout: "+p)
    pins[p]=sha(b)
    return b.decode()

def block(s,start):
    """Extract a brace-delimited section of the pinned, reviewed source."""
    a=s.index("{",start); level=1
    for i in range(a+1,len(s)):
        if s[i]=="{":level+=1
        if s[i]=="}":
            level-=1
            if not level:return s[start:i+1]
    raise ValueError("unclosed source block")

def functions(s,names):
    # These pinned functions contain no braces in string literals/comments
    # that unbalance the lexical brace walk. No function rewriting.
    out=[]
    for n in names:
        m=re.search(r"^(?:static )?(?:int|void) __init "+n+r"\(",s,re.M)
        need(m is not None,"missing pinned function "+n)
        out.append(block(s,m.start()))
    return "\n\n".join(out)+"\n"

def cells64(x):
    need(len(x)==2 and all(type(v)==int and 0<=v<=0xffffffff for v in x),"cell pair")
    return (x[0]<<32)|x[1]

def pools(report):
    rows=[n for n in report["reserved_memory"][1:] if "size" in n["cells"] and "reg" not in n["cells"]]
    result=[]
    for n in rows:
        c=n["cells"]
        name=n["path"].split("/")[-1]
        size=cells64(c["size"])
        align=cells64(c["alignment"]) if "alignment" in c else 0
        start,length=cells64(c["alloc-ranges"][:2]),cells64(c["alloc-ranges"][2:])
        default="linux,cma-default" in n["properties"]
        need(n["status"]=="okay" and n["compatible"]==["shared-dma-pool"] and
             n["reusable"] and not n["no_map"] and len(c["alloc-ranges"])==4 and
             set(c)<= {"size","alignment","alloc-ranges","phandle"} and
             length>0 and start+length<=2**64-1,"pool grammar "+name)
        need(size%MIN==0 and (align==0 or align&(align-1)==0),"pool alignment "+name)
        result.append((name,size,align,start,start+length,True,default,False))
    need(tuple(x[0] for x in result)==NAMES and tuple(x[1]//M for x in result)==SIZES
         and sum(x[1] for x in result)==468*M,"pool identity/order")
    for n,z,a,s,e,_,d,_ in result:
        expected=(0x100000000,0xffffffffffffffff) if n in ("va_md_mem_region","demura_heap_region") else (0,0x1ffffffff) if n=="mem_dump_region" else (0,0xffffffff)
        need((s,e)==expected and a==(0 if n=="va_md_mem_region" else 4*M) and d==(n=="linux,cma"),
             "pool window/alignment/default "+n)
    return result

def source_fixed(k,pins,report,producer):
    # Exact pinned DTS memory projection. No DTB download or compilation.
    # Inherited SM8450 nodes minus 3 deleted labels, then oneli replacements,
    # then R48/R49 three added reservation-only spans.
    def parse(s,marker):
        b=block(s,s.index(marker))
        b=re.sub(r"/\*.*?\*/|//[^\n]*","",b,flags=re.S)
        rows=[]
        for m in re.finditer(r"^\s*(\w+):\s+memory@[0-9a-f]+\s*\{([^{}]*)\};",b,re.M):
            label,body=m.groups()
            reg=re.search(r"\breg\s*=\s*<([^>]+)>;",body)
            need(reg is not None,"missing static reg "+label)
            v=[int(x,0) for x in reg[1].split()]
            need(len(v)==4 and "status" not in body,"static source shape")
            rows.append((label,cells64(v[:2]),cells64(v[2:]),"no-map;" in body))
        return rows
    prefix="arch/arm64/boot/dts/qcom/"
    soc=read_source(k,prefix+"sm8450.dtsi",pins)
    mid=read_source(k,prefix+"sm8475.dtsi",pins)
    board=read_source(k,prefix+"sm8475-motorola-oneli.dts",pins)
    need("reserved-memory" not in mid,"unexpected SM8475 reservation override")
    inherited=parse(soc,"reserved_memory: reserved-memory {")
    drop={"adsp_mem","video_mem","rmtfs_mem"}
    need(len(inherited)==40 and all("/delete-node/ &"+n+";" in board for n in drop),
         "inherited static source shape")
    rows=[x for x in inherited if x[0] not in drop]+parse(board,"reserved-memory {")
    need(len(rows)==39 and len({x[0] for x in rows})==39,"native source count")
    for name in ("splash_region","mmi_annotate_mem_region","ramoops_mem"):
        n,=[n for n in report["reserved_memory"] if n["path"]=="/reserved-memory/"+name]
        reg=n["cells"]["reg"]
        rows.append((name,cells64(reg[:2]),cells64(reg[2:]),n["no_map"]))
    need(len(rows)==producer["serialized"]["static_ranges"]==42,"R49 source projection count")
    return rows

def overlap(a,b):return a[0]<b[1] and b[0]<a[1]
def union(spans):
    out=[]
    for a,b in sorted(spans):
        need(a<b,"empty interval")
        if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(out[-1][1],b))
        else:out.append((a,b))
    return out
def contained(a,spans):return any(x<=a[0]<a[1]<=y for x,y in union(spans))
def no_overlap(spans):return all(not overlap(a,b) for i,a in enumerate(spans) for b in spans[i+1:])

def gen_inputs(fixed,pools):
    def hx(x):return hex(x)+"ULL"
    def frow(r):
        n,a,z,nm=r
        return '{"%s",%s,%s,%d},'%(n,hx(a),hx(z),nm)
    def prow(r):
        n,z,a,s,e,reuse,d,nm=r
        return '{"%s",%s,%s,%s,%s,%d,%d,%d},'%(n,hx(z),hx(a),hx(s),hx(e),reuse,d,nm)
    return ("static const struct fixed fixed[]={\n"+"\n".join(map(frow,fixed))+
            "\n};\nstatic const struct pool pools[]={\n"+"\n".join(map(prow,pools))+
            "\n};\nstatic const struct fixed banks[]={\n"+
            "\n".join(frow(("bank",a,b-a,False)) for a,b in BANKS)+
            "\n};\nstatic const struct fixed placements[]={\n"+
            "\n".join(frow((n,a,b-a,False)) for n,a,b in PLACEMENTS)+
            "\n};\nstatic const phys_addr_t header_base="+hx(HEADER[0])+
            ",header_size="+hx(HEADER[1]-HEADER[0])+";\n")

def oracle(raw,fixed,pools,alternate,early,fail_setup):
    """Independent exhaustive aligned-start oracle; no memblock code called.
    Verify actual attempt direction, every interval, final reservation union
    and NOMAP union. No boot acceptance merely because allocator returned zero.
    """
    lines=[x.split() for x in raw.splitlines() if x]
    pos=0
    def take(kind):
        nonlocal pos
        need(pos<len(lines) and lines[pos][0]==kind,"trace ordering: "+kind)
        x=lines[pos][1:];pos+=1
        return x
    def h(x):return int(x,16)
    banks=BANKS if alternate else BANKS[:2]
    for a,b in banks:
        x=take("BANK")
        need([h(x[0]),h(x[1]),int(x[2])]==[a,b-a,0],"bank trace")
    mapped=[];nomap=[]
    for n,a,b in PLACEMENTS:
        x=take("PROTECT")
        need(x[0]==n and [h(x[1]),h(x[2]),int(x[3])]==[a,b-a,0],"placement trace")
        need(contained((a,b),banks),"placement outside RAM")
        mapped.append((a,b))
    def header(when):
        x=take("HEADER")
        need(x[0]==when and [h(x[1]),h(x[2]),int(x[3])]==[HEADER[0],HEADER[1]-HEADER[0],0],"header reserve")
    if early:
        header("early");mapped.append(HEADER)
    for n,a,z,nm in fixed:
        x=take("FIXED")
        need(x[0]==n and [h(x[1]),h(x[2]),int(x[3]),int(x[4])]==[a,z,nm,0],
             "fixed reservation trace "+n)
        need(contained((a,a+z),banks),"fixed outside synthetic RAM: "+n)
        (nomap if nm else mapped).append((a,a+z))
    need(no_overlap(mapped+nomap),"fixture initial overlap")
    if not early:need(not any(overlap(HEADER,s) for s in mapped+nomap),"header already covered")
    registered=[]; attempts=[]; collisions=[]; failures=[];setup_failures=[]
    for i,(name,size,declared,start,end,reuse,default,nm) in enumerate(pools):
        align=max(declared,MIN)
        x=take("REQUEST")
        need(x[:2]==[str(i),name] and list(map(h,x[2:7]))==[size,declared,align,start,end]
             and list(map(int,x[7:]))==[reuse,default,nm],"request trace "+name)
        x=take("TRY")
        direction=int(x[0])
        bottom=any(a<=start<=b for a,b in registered)
        top=any(a<=end<=b for a,b in registered)
        need(direction==int(bottom and not top),"OF direction "+name)
        need(list(map(h,x[1:5]))==[size,align,start,end],"allocator request "+name)
        actual=h(x[5])
        # Enumerate candidate aligned intervals independently. Clip window to
        # bank before enumeration; avoid huge H-window loops or overflow.
        free=[]
        for a,b in banks:
            lo=max(a,start,PAGE); hi=min(b,end)
            for addr in range((lo+align-1)//align*align,hi-size+1,align):
                if not any(overlap((addr,addr+size),s) for s in mapped+nomap):
                    free.append(addr)
        wanted=(min(free) if direction else max(free)) if free else 0
        need(actual==wanted,"allocator differs from independent oracle "+name)
        x=take("RESULT")
        rc,base,setup,release=int(x[1]),h(x[2]),int(x[3]),int(x[4])
        need(int(x[0])==i and base==actual and release==0,"result trace "+name)
        if not actual:
            need(rc==-12 and setup==1,"no-fit failure not propagated")
            failures.append(name)
        else:
            need(rc==0 and actual%align==0 and contained((actual,actual+size),banks) and
                 start<=actual<actual+size<=end,"allocated span geometry "+name)
            span=(actual,actual+size)
            if overlap(span,HEADER):collisions.append(name)
            if fail_setup and i==1:
                need(setup==-5,"missing injected setup failure")
                setup_failures.append(name)
            else:
                need(setup==0,"modeled setup status")
                registered.append(span);mapped.append(span)
        attempts.append({"name":name,"base":hex(actual),"size":size,"alignment":align,
                         "window":[hex(start),hex(end)],"direction":"bottom-up" if direction else "top-down",
                         "eligible_starts":len(free),"allocator_rc":rc,
                         "modeled_setup_rc":None if setup==1 else setup})
    header("late")
    mapped.append(HEADER)
    actual_mem=[];actual_nomap=[]
    while pos<len(lines) and lines[pos][0]=="MEMORY":
        x=take("MEMORY");a,z=h(x[0]),h(x[1])
        actual_mem.append((a,a+z))
        if int(x[2]):actual_nomap.append((a,a+z))
    actual_reserved=[]
    while pos<len(lines) and lines[pos][0]=="RESERVED":
        x=take("RESERVED");a,z=h(x[0]),h(x[1])
        actual_reserved.append((a,a+z))
    need(union(actual_mem)==union(banks),"final RAM union")
    need(union(actual_nomap)==union(nomap),"final NOMAP union")
    need(union(actual_reserved)==union(mapped),"final memblock reserved union")
    need(no_overlap(registered),"pool overlap")
    x=take("END")
    need(list(map(int,x))==[0,len(failures),len(setup_failures),len(registered)] and pos==len(lines),
         "final status")
    accepted=not(collisions or failures or setup_failures)
    return {"accepted":accepted,"header_collisions":collisions,"no_fit":failures,
            "modeled_setup_failures":setup_failures,"successful_modeled_registrations":len(registered),
            "trace_sha256":sha(raw.encode()),"attempts":attempts,
            "independent_span_checks":"pass","final_reservation_union":"pass",
            "final_nomap_union":"pass","fixed_reservation_calls":len(fixed)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("kernel","report","producer","out"):p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args(); k=a.kernel.resolve(); out=a.out.resolve()
    need(sp.check_output(["git","-C",str(k),"rev-parse","HEAD"],text=True).strip()==K,"kernel source pin")
    report=pinned_json(a.report,PVT);producer=pinned_json(a.producer,R49)
    need(producer["runtime"]["ram"] is None and producer["runtime"]["udc"] is None and
         producer["markers"]["oneli,native-base"]["bytes_hex"]=="726f756e6434372d6e61746976652d626173652d763100" and
         producer["markers"]["oneli,native-overlay"]["bytes_hex"]=="726f756e6434372d7076742d633030302d763100",
         "frozen producer contract")
    pins={}
    fixed=source_fixed(k,pins,report,producer); req=pools(report)
    of=read_source(k,"drivers/of/of_reserved_mem.c",pins)
    fdt=read_source(k,"drivers/of/fdt.c",pins)
    read_source(k,"mm/memblock.c",pins)
    read_source(k,"tools/testing/memblock/Makefile",pins)
    read_source(k,"kernel/dma/contiguous.c",pins)
    need("fdt_scan_reserved_mem();" in fdt and
         "memblock_reserve(base, size);" in functions(fdt,["early_init_fdt_scan_reserved_mem"]),
         "pinned ordering boundary")
    out.mkdir(parents=True,exist_ok=False)
    cases={}
    with tempfile.TemporaryDirectory(prefix="round51-host-") as d:
        w=Path(d); sim=k/"tools/testing/memblock"
        shutil.copyfile(HERE/"round51_memblock.c",w/"round51_memblock.c")
        generated={"round51_inputs.inc":gen_inputs(fixed,req),
                   "round51_of.inc":functions(of,["early_init_dt_alloc_reserved_memory_arch",
                                                  "early_init_dt_reserve_memory","__reserved_mem_alloc_in_range"]),
                   "round51_scan.inc":functions(fdt,["early_init_fdt_scan_reserved_mem"])}
        for name,data in generated.items():(w/name).write_text(data)
        obj=str(w/"round51_memblock.o")
        # Use original simulator Makefile flags and object dependencies.
        # Build ONLY host objects, never main.o, old test objects or kernel.
        objects=["memblock.o","lib/slab.o","mmzone.o","slab.o","cmdline.o","tests/common.o"]
        sp.run(["make","-C",str(sim),"-j2",*objects,obj,"OFILES="+" ".join(objects+[obj])],check=True)
        exe=w/"round51"
        sp.run(["cc","-fsanitize=address","-fsanitize=undefined","-no-pie","-o",str(exe),obj,
                *[str(sim/o) for o in objects]],check=True)
        for alt,early,fail in [(False,False,False),(False,True,False),
                               (True,False,False),(True,True,False),(True,True,True)]:
            label=("alternate" if alt else "competing")+"-"+("early" if early else "late")+("-setup-fail" if fail else "")
            raw=sp.check_output([str(exe),"alternate" if alt else "competing",
                                 "early" if early else "late","setup-fail" if fail else "normal"],
                                text=True,timeout=30)
            (out/(label+".trace")).write_text(raw)
            cases[label]=oracle(raw,fixed,req,alt,early,fail)
        gen_hash={n:sha(s.encode()) for n,s in generated.items()}
    for label in ("competing-late","alternate-late"):
        c=cases[label]
        need(not c["accepted"] and c["header_collisions"]==["demura_heap_region"] and not c["no_fit"]
             and c["successful_modeled_registrations"]==14,"late conflict "+label)
    c=cases["competing-early"]
    need(not c["accepted"] and not c["header_collisions"] and c["no_fit"]==["demura_heap_region"]
         and c["successful_modeled_registrations"]==13,"early no-fit")
    c=cases["alternate-early"]
    need(c["accepted"] and c["successful_modeled_registrations"]==14 and
         c["attempts"][6]["base"]==hex(BANKS[2][0]),"alternate fit")
    c=cases["alternate-early-setup-fail"]
    need(not c["accepted"] and c["modeled_setup_failures"]==["linux,cma"] and
         not c["header_collisions"] and not c["no_fit"],"setup failure must reject")
    summary={"scope":"actual pinned memblock + extracted original OF ordering/reserve/range functions; modeled FDT and CMA setup; no live values",
             "kernel":K,"coordinator":MAIN,"pvt3_git_blob":PVT,"round49_git_blob":R49,
             "source_sha256":pins,"generated_include_sha256":gen_hash,
             "synthetic_banks":[[hex(a),hex(b)] for a,b in BANKS],
             "alternate_only_bank":2,"header":[hex(x) for x in HEADER],
             "placements":[[n,hex(a),hex(b)] for n,a,b in PLACEMENTS],
             "static_source_projection":len(fixed),"fixed_spans":[[n,hex(a),hex(z),nm] for n,a,z,nm in fixed],
             "pool_constraints":[[n,z,a,hex(s),hex(e),r,d,m] for n,z,a,s,e,r,d,m in req],
             "pool_bytes_total":sum(p[1] for p in req),"cases":cases,
             "actual_cma_execution":False,"actual_fdt_decode":False,"runtime_ownership":None,
             "decision":"require pre-allocation protection plus fail-closed gate; hardware hold"}
    data=json.dumps(summary,indent=2,sort_keys=True)+"\n"
    (out/"results.json").write_text(data)
    # Compact durable evidence emitted to CI log, full raw trace files retained.
    print("ROUND51_JSON "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    print("ROUND51_PASS 5 differentials, 70 requests; actual memblock, modeled setup")
if __name__=="__main__":main()
