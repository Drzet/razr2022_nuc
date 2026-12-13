#!/usr/bin/env python3
"""Conservative adapter stack bound, based on linked AArch64 instructions.

Use sized ELF FUNC symbols, not objdump display names. Resolve assembly
aliases by address, follow direct call/tail edges and reject indirect control
flow, recursion, unknown targets and missing C frame evidence. Zero frames
are proved from linked SP-free leaf/tail-wrapper code, not assumed.
The unchanged baseline's other early_map_kernel calls are outside the
adapter subtotal; the early_map_kernel frame itself is charged in full.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import subprocess as sp

CROSS=os.environ.get("CROSS_COMPILE","aarch64-linux-gnu-")
def need(ok,msg):
    if not ok: raise ValueError(msg)
def tool(name,*args):
    return sp.check_output([CROSS+name,*map(str,args)],text=True)
def parse_symbols(raw):
    entries=defaultdict(list)
    owners={}
    source=None
    for line in raw.splitlines():
        file=re.match(r"\s*\d+:\s+[0-9a-f]+\s+\d+\s+FILE\s+LOCAL\s+\S+\s+ABS\s+(\S+)",line)
        if file:
            source=file[1]
            continue
        m=re.match(r"\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+FUNC\s+(\S+)\s+\S+\s+(\d+)\s+(\S+)",line)
        if m and int(m[2]):
            addr,name=int(m[1],16),m[5]
            entries[addr].append((name,int(m[2])))
            # GNU ld keeps local symbols grouped by their STT_FILE.
            # PI objcopy prefixes both names, and the PI Makefile maps
            # libfdt source objects to lib-*.su.
            if m[3]=="LOCAL" and name.startswith("__pi_") and source and source.startswith("__pi_") and source.endswith(".c"):
                stem=source.removeprefix("__pi_").removesuffix(".c")
                if stem in ("fdt","fdt_ro","fdt_rw","fdt_wip","fdt_addresses"):
                    stem="lib-"+stem
                key=(addr,name)
                owner=stem+".su"
                need(key not in owners or owners[key]==owner,"ambiguous ELF source owner "+name)
                owners[key]=owner
    return entries,owners

def symbols(vmlinux):
    return parse_symbols(tool("readelf","-Ws",vmlinux))
def frames(build):
    records=defaultdict(list)
    for folder in (build/"arch/arm64/kernel/pi",build/"arch/arm64/lib"):
        for p in sorted(folder.glob("*.su")):
            for line in p.read_text().splitlines():
                parts=line.split("\t")
                if len(parts)!=3:continue
                name=parts[0].rsplit(":",1)[-1]
                records[name].append((int(parts[1]),parts[2],p.name))
    return records
def instructions(code):
    result={}
    for line in code.splitlines():
        m=re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+([a-z0-9_.]+)\s*(.*?)\s*$",line)
        if m:
            result[int(m[1],16)]=(m[2],m[3].split("//",1)[0].strip())
    return result
def analyze_body(start,size,code):
    ins=instructions(code)
    end=start+size
    need(start in ins,"missing code at "+hex(start))
    # Examine only reachable instructions. Branches inside a symbol are
    # control flow, not recursive calls (BL inside is always rejected).
    todo=[start];seen=set();edges=set();sp_used=False;returns=0;calls=0
    while todo:
        pc=todo.pop()
        if pc in seen:continue
        need(pc in ins and start<=pc<end,"fell outside function "+hex(pc))
        seen.add(pc)
        op,args=ins[pc]
        need(op not in (".inst",".word","udf","brk","hlt","svc","hvc","smc","eret","drps"),
             "unrecognized/trapping instruction "+op+" "+hex(pc))
        # AArch64 SP is explicitly printed as sp/wsp by GNU objdump.
        sp_used |= bool(re.search(r"\b(?:sp|wsp)\b",args))
        if op in ("ret","retaa","retab"):
            need(not args or args=="x30","nonstandard return "+args)
            returns+=1
            continue
        need(not (op in ("br","blr") or op.startswith(("bra","blra"))),"indirect branch "+hex(pc))
        if op=="bl" or op=="b" or op.startswith("b.") or op in ("cbz","cbnz","tbz","tbnz"):
            # Last operand is numeric address followed by optional symbol.
            target_text=args.rsplit(",",1)[-1].strip()
            m=re.match(r"^([0-9a-f]+)(?:\s|$)",target_text)
            need(m,"unparsed branch "+hex(pc)+" "+args)
            target=int(m[1],16)
            if op=="bl":
                need(not start<=target<end,"local/recursive BL "+hex(pc))
                calls+=1;edges.add(target);todo.append(pc+4)
            elif start<=target<end:
                todo.append(target)
                if op!="b":todo.append(pc+4)
            else:
                edges.add(target)
                if op!="b":todo.append(pc+4)
            continue
        todo.append(pc+4)
    need(returns or edges,"no proven return or tail edge "+hex(start))
    return edges,sp_used,calls,len(seen)

def resolve_frames(names, records, owners=None):
    """Match exact names, then GCC .su clone names without numeric suffix.
    Never borrow from a different numbered clone or ambiguous source record.
    """
    found=set()
    for name in names:
        local=name.removeprefix("__pi_")
        keys=[local]
        match=re.fullmatch(r"(.+\.(?:isra|constprop|part))\.\d+(\.cold)?",local)
        if match:
            keys.append(match[1]+(match[2] or ""))
            keys.append(match[1].rsplit(".",1)[0])
        owner=(owners or {}).get(name)
        for key in keys:
            candidates=[rec for rec in records.get(key,[]) if not owner or rec[2]==owner]
            if candidates:
                need(len(candidates)==1,"ambiguous frame record "+local)
                found.update(candidates)
                break
    need(len(found)<=1,"ambiguous alias frame records "+str(names))
    return sorted(found)

class Analyzer:
    def __init__(self,syms,records,read,owners=None):
        self.syms=syms;self.records=records;self.read=read;self.owners=owners or {}
        self.done={};self.active=set()
    def walk(self,start):
        need(start not in self.active,"recursive call closure "+hex(start))
        if start in self.done:return self.done[start]["bound"]
        need(start in self.syms,"target is not a sized ELF function "+hex(start))
        aliases=self.syms[start]
        sizes={s for _,s in aliases}
        need(len(sizes)==1,"inconsistent function alias sizes "+str(aliases))
        size=sizes.pop()
        names=[n for n,_ in aliases]
        rec=resolve_frames(names,self.records,{n:self.owners.get((start,n)) for n in names})
        code=self.read(start,size)
        edges,sp_used,calls,visited=analyze_body(start,size,code)
        if rec:
            need(all(kind in ("static","dynamic,bounded") for _,kind,_ in rec),
                 "unbounded stack frame "+str(names))
            frame=max(n for n,_,_ in rec)
            need(frame>0 or not sp_used,"zero compiler frame with SP reference "+str(names))
            proof="GCC -fstack-usage"
        else:
            # No compiler records is acceptable ONLY for actual SP-free
            # leaf/assembly tail-wrapper instructions. No BL to other code.
            need(not sp_used and not calls,"missing frame record "+str(names))
            frame=0;proof="linked SP-free leaf/tail wrapper"
        self.active.add(start)
        child=max((self.walk(x) for x in sorted(edges)),default=0)
        self.active.remove(start)
        self.done[start]={"address":hex(start),"aliases":names,"size":size,"frame":frame,
            "proof":proof,"records":sorted(set(rec)),"targets":[hex(x) for x in sorted(edges)],
            "instructions":visited,"bound":frame+child}
        return frame+child
def selftest():
    def code(rows):return "\n".join(f"{p:x}: d503201f {i}" for p,i in rows)
    # Same-address memcpy aliases resolve without name allowlisting.
    s={0x100:[("__pi_root",12)],0x200:[("__memcpy",8),("__pi_memcpy",8)],
       0x300:[("__pi_memcpy_generic",4)]}
    r={"root":[(32,"static","root.su")]}
    c={0x100:code([(0x100,"stp x29, x30, [sp, #-32]!"),(0x104,"bl 200 <__memcpy>"),(0x108,"ret")]),
       0x200:code([(0x200,"b 300 <__pi_memcpy_generic>"),(0x204,"ret")]),
       0x300:code([(0x300,"ret")])}
    def run():return Analyzer(s,r,lambda a,z:c[a]).walk(0x100)
    need(run()==32,"alias/tail control")
    def fails(edit,why):
        old=c[0x300];c[0x300]=code([(0x300,edit)])
        try:
            run()
        except ValueError as e:need(why in str(e),str(e))
        else:raise ValueError("expected failure "+why)
        finally:c[0x300]=old
    fails("br x0","indirect branch")
    fails("b 100 <__pi_root>","recursive")
    fails("b 400","not a sized ELF function")
    fails("str x0, [sp]","fell outside function")
    c[0x300]=code([(0x300,"ret x0")])
    try:run()
    except ValueError as e:need("nonstandard return" in str(e),str(e))
    else:raise ValueError("missing return control")
    c[0x300]=code([(0x300,"ret")])
    c[0x200]=code([(0x200,"stp x0, x1, [sp, #-16]!"),(0x204,"ret")])
    try:run()
    except ValueError as e:need("missing frame record" in str(e),str(e))
    else:raise ValueError("missing frame control")
    # Actual R41 GCC record: adapt.constprop, linked adapt.constprop.0.
    clone=[(432,"static","oneli-fdt-test.su")]
    need(resolve_frames(["__pi_adapt.constprop.0"],{"adapt.constprop":clone})==clone,"clone resolution")
    need(resolve_frames(["__pi_adapt.constprop.0"],{"adapt.constprop.1":clone})==[],"unrelated clone")
    need(resolve_frames(["__pi_adapt.constprop.0"],{"adapt.constprop.0":clone,"adapt.constprop":[(16,"static","other.su")]})==clone,"exact clone precedence")
    try:resolve_frames(["__pi_adapt.constprop.0"],{"adapt.constprop":clone+[(16,"static","other.su")]})
    except ValueError as e:need("ambiguous frame" in str(e),str(e))
    else:raise ValueError("ambiguous clone accepted")
    # Actual R41 duplicate fdt32_ld symbols belong to distinct PI objects.
    sample="""1: 0000000000000000 0 FILE LOCAL DEFAULT ABS __pi_fdt.c
2: 0000000000000100 12 FUNC LOCAL DEFAULT 16 __pi_fdt32_ld
3: 0000000000000000 0 FILE LOCAL DEFAULT ABS __pi_fdt_ro.c
4: 0000000000000200 12 FUNC LOCAL DEFAULT 16 __pi_fdt32_ld
"""
    entries,owners=parse_symbols(sample)
    dup={"fdt32_ld":[(0,"static","lib-fdt.su"),(0,"static","lib-fdt_ro.su")]}
    for addr,source in ((0x100,"lib-fdt.su"),(0x200,"lib-fdt_ro.su")):
        need(entries[addr]==[("__pi_fdt32_ld",12)],"ELF local function identity")
        need(resolve_frames(["__pi_fdt32_ld"],dup,{"__pi_fdt32_ld":owners[(addr,"__pi_fdt32_ld")]})==[(0,"static",source)],"ELF owner mapping")
    try:resolve_frames(["__pi_fdt32_ld"],dup)
    except ValueError as e:need("ambiguous frame" in str(e),str(e))
    else:raise ValueError("ambiguous ownerless frame accepted")
    need(resolve_frames(["__pi_fdt32_ld"],dup,{"__pi_fdt32_ld":"wrong.su"})==[],"wrong owner accepted")
    print("PASS stack analyzer alias/tail, rejection, clone and ELF owner controls")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("build",type=Path,nargs="?")
    p.add_argument("--evidence",type=Path)
    p.add_argument("--selftest",action="store_true")
    a=p.parse_args()
    if a.selftest:selftest();return
    need(a.build and a.evidence,"build and evidence required")
    base=a.build;v=base/"vmlinux";syms,owners=symbols(v);records=frames(base)
    byname={name:addr for addr,ls in syms.items() for name,_ in ls}
    a.evidence.mkdir(exist_ok=True,parents=True)
    dis=a.evidence/"stack-disassembly.txt"
    def read(addr,size):
        code=tool("objdump","-d",f"--start-address={addr:#x}",f"--stop-address={addr+size:#x}",v)
        with dis.open("a") as f:f.write(code)
        return code
    # Check actual caller frame, not other unchanged baseline branches.
    caller=byname["__pi_early_map_kernel"]
    caller_records=records.get("early_map_kernel",[])
    need(caller_records and all(t=="static" for _,t,_ in caller_records),"missing caller frame")
    caller_frame=max(n for n,_,_ in caller_records)
    need(caller_frame>0,"caller frame")
    roots=["__pi_oneli_fdt_test_can_map","__pi_oneli_fdt_test_select","__pi_oneli_fdt_test_input_valid"]
    code=read(caller,max(z for _,z in syms[caller]))
    # Caller actually reaches each root and the link checker separately
    # verifies ordering, saved pointer and boot-stack initialization.
    for name in roots:
        need(any(op=="bl" and re.match(r"^"+f"{byname[name]:x}"+r"(?:\s|$)",arg)
                 for op,arg in instructions(code).values()),"missing call "+name)
    analyzer=Analyzer(syms,records,read,owners)
    root_bounds={name:analyzer.walk(byname[name]) for name in roots}
    names={n:int(x,16) for x,_,n in re.findall(r"^([0-9a-f]+) (\w) (\S+)$",tool("nm","-n",v),re.M)}
    capacity=names["early_init_stack"]-names["__pi_init_pg_end"]
    bound=caller_frame+max(root_bounds.values())
    result={"scope":"changed adapter closure including full early_map_kernel caller frame",
            "caller_frame":caller_frame,"roots":root_bounds,"bound":bound,"capacity":capacity,
            "functions":list(analyzer.done.values())}
    (a.evidence/"stack-analysis.json").write_text(json.dumps(result,indent=2)+"\n")
    print("native adapter conservative static subtotal",bound,"/",capacity,"bytes")
    need(capacity==4096 and bound<=capacity,"early stack overflow budget")
if __name__=="__main__":main()
