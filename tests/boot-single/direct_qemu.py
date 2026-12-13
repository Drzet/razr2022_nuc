#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Real QEMU direct kernel entry and strict policy integration.
Reuse the R38 loader/GDB method, R53 verified memory fragments and R51
contract. No physical device, board image, or allocator model.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import os
import shutil
import shlex
import socket
import struct
import subprocess as sp
import sys
import time

import round53_fixtures as R
from native_run import make_fdt
from run import dt,intervals

HERE=Path(__file__).resolve().parent
MACHINE=["-machine","virt-8.2,dtb-randomness=off","-cpu","cortex-a57",
         "-m","3384","-smp","2","-accel","tcg","-nodefaults",
         "-nographic","-monitor","none","-serial","stdio","-no-reboot"]
CMD="console=ttyAMA0 earlycon=pl011,0x9000000 rdinit=/init nokaslr panic=-1"
CASES=["baseline","alternate-fit","no-alternate-fit","partial-overlap",
       "registration-fail","activation-fail"]
STOPS={"no-alternate-fit":("allocation","demura_heap_region",-12),
       "partial-overlap":("partial-overlap","header",-22),
       "registration-fail":("registration","linux,cma",-5),
       "activation-fail":("activation","linux,cma",-22)}
RM="/reserved-memory"
MEM="/memory@40000000"
PAGE=4096
BLOCK=2<<20
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def load_nodes(raw):
    return {p:dict(n.props) for p,n in dt["parse_fdt"](raw).items()}
def fnv(raw):
    h=14695981039346656037
    for b in raw:h=((h^b)*1099511628211)&((1<<64)-1)
    return f"{h:016x}"
def up(a,n):return (a+n-1)&~(n-1)
def read_u64(v):
    need(len(v)==8,"u64")
    return struct.unpack(">Q",v)[0]
def read_raw(raw):
    total=struct.unpack_from(">I",raw,4)[0]
    need(40<=total<=len(raw)<=BLOCK,"loader backing")
    return raw[:total]
def place(image,initrd):
    raw=image.read_bytes()
    need(raw[56:60]==b"ARM\x64","ARM64 Image header")
    off,size=struct.unpack_from("<QQ",raw,8)
    need(size>=len(raw) and size%PAGE==0,"Image runtime footprint")
    entry=R.RAM[0]+off+(BLOCK if off<PAGE else 0)
    start=up(max(R.RAM[0]+128*R.M,entry+size),PAGE)
    end=start+initrd.stat().st_size
    source=up(end,BLOCK)
    need(R.BOOT[0]<=entry<entry+size<=start<end<=source and
         end%PAGE==0 and source+BLOCK<=R.BOOT[1],"loader envelope")
    return {"entry":entry,"image_size":size,"initrd_start":start,"initrd_end":end,"source":source}
def verify_loader(raw,p):
    t=load_nodes(raw)
    need(R.decode_header(raw)==[],"unexpected loader header reservations")
    need(intervals(t[MEM]["reg"])==[R.RAM],"actual contiguous backing")
    need(RM not in t and all(not n.startswith(RM+"/") for n in t),"loader RM")
    ch=t["/chosen"]
    need(read_u64(ch["linux,initrd-start"])==p["initrd_start"] and
         read_u64(ch["linux,initrd-end"])==p["initrd_end"] and
         ch["bootargs"]==CMD.encode()+b"\0","actual loader chosen")
    need(not any(x in ch for x in ("kaslr-seed","rng-seed","linux,usable-memory-range","linux,kho-fdt")),
         "loader overrides")
    need(not any(k.startswith("oneli,") or k=="test,oneli-direct-case" for k in t["/"]),
         "loader fixture markers")
    return t
def fixture_name(case):
    return "alternate-fit" if case.endswith("-fail") else case
def merged(loader,fragment,case,p):
    t=verify_loader(loader,p)
    f=load_nodes(fragment)
    t[MEM]=f[MEM]
    t["/"].update({x:f["/"][x] for x in ("oneli,native-base","oneli,native-overlay")})
    t["/"]["test,oneli-direct-case"]=case.encode()+b"\0"
    for n,v in f.items():
        if n==RM or n.startswith(RM+"/"):t[n]=v
    output=make_fdt(t,R.decode_header(fragment))
    # Independent byte-parser readback, verify exact nonmemory topology and
    # original child order of the fragment; no guessed loader addresses.
    actual=load_nodes(output)
    need(actual==t and R.decode_header(output)==R.decode_header(fragment),"merged byte readback")
    need([n for n in actual if n.startswith(RM+"/")]==[n for n in f if n.startswith(RM+"/")],"pool/fixed order")
    need(len(output)<=BLOCK,"DTB backing")
    return output
def inject(raw,fragment,case,placement,loader,out):
    p=json.loads(placement.read_text())
    actual=read_raw(raw.read_bytes())
    expected=loader.read_bytes()
    need(load_nodes(actual)==load_nodes(expected) and R.decode_header(actual)==R.decode_header(expected),
         "actual loader differs from verified dump")
    out.write_bytes(merged(actual,fragment.read_bytes(),case,p))

def config(path):
    t=path.read_text()
    for k in ("ARM64_ONELI_DIRECT_QEMU","ARM64_4K_PAGES","CMA","DMA_CMA",
              "OF_RESERVED_MEM","OF_EARLY_FLATTREE","SERIAL_AMBA_PL011_CONSOLE",
              "SERIAL_EARLYCON","BLK_DEV_INITRD","BINFMT_ELF","SYSFS"):
        need(f"CONFIG_{k}=y\n" in t,"missing config "+k)
    for k in ("ARM64_ONELI_FDT_TEST","EFI","ACPI","XEN","KEXEC_HANDOVER",
              "HUGETLB_PAGE_SIZE_VARIABLE","CMDLINE_FORCE","CMDLINE_EXTEND","BOOT_CONFIG"):
        need(f"CONFIG_{k}=y\n" not in t,"forbidden config "+k)
    need("CONFIG_PAGE_BLOCK_MAX_ORDER=9\n" in t and "CONFIG_CMA_AREAS=16\n" in t,
         "CMA capacity/alignment config")

def records(log,word,pattern):
    return re.findall(r"DQ "+word+" "+pattern,log)
def panic_records(log):
    # Linux repeats the panic message in its closing banner. Count the
    # actual panic, not the echo, and reject mismatched/extra messages.
    pat=r"stage=(\S+) name=(\S+) err=(-?\d+)"
    starts=re.findall(r"^(?:\[[^\n]*?\]\s*)?Kernel panic - not syncing: DQ STOP "+pat+r"\s*$",log,re.M)
    echoes=re.findall(r"^(?:\[[^\n]*?\]\s*)?---\[ end Kernel panic - not syncing: DQ STOP "+pat+r" \]---\s*$",log,re.M)
    need(len(starts)<=1 and len(echoes)<=1 and (not echoes or echoes==starts)
         and records(log,"STOP",pat)==starts+echoes,"ambiguous panic witnesses")
    return starts

def verify(case,log,raw,p,rc,terminated):
    fixed,pools=R.load(HERE/"round51-results.json")
    banks,headers=R.CASES[fixture_name(case)]
    stop=panic_records(log)
    alloc=records(log,"ALLOC",r"name=(\S+) base=([0-9a-f]+) size=([0-9a-f]+) align=([0-9a-f]+)")
    reg=records(log,"REGISTER",r"name=(\S+) base=([0-9a-f]+) size=([0-9a-f]+) default=([01])")
    active=records(log,"ACTIVE",r"name=(\S+) base=([0-9a-f]+) size=([0-9a-f]+)")
    fixedlog=records(log,"FIXED",r"phase=(\S+) name=(\S+) base=([0-9a-f]+) size=([0-9a-f]+) nomap=([01])")
    hlog=records(log,"HEADER",r"base=([0-9a-f]+) size=([0-9a-f]+)")
    pre=records(log,"PREFLIGHT",r"case=(\S+) x0=([0-9a-f]+) fixed=42 pools=14 cma_min=(\d+) slots=(\d+)")
    positive=case not in STOPS
    if positive:
        need(not stop and rc==0 and not terminated,"positive exit")
        need("DQ ACTIVATION PASS count=14" in log and "DQ POSTMAP PASS" in log,"postactivation")
        pid=records(log,"PID1",r"PASS bytes=(\d+) hash=([0-9a-f]+)")
        need(pid==[(str(len(raw)),fnv(raw))],"late FDT identity")
    else:
        stage,name,err=STOPS[case]
        need(stop==[(stage,name,str(err))],"wrong/no terminal stop: "+str(stop))
        need("DQ PID1 PASS" not in log and "DQ ACTIVATION PASS" not in log,"unexpected success after stop")
    need("OVERLAP DETECTED!" not in log and "could not be activated" not in log,
         "unexpected cleanup")
    if case=="partial-overlap":
        need(not alloc and not reg and not active and not fixedlog and not hlog,"partial mutation")
    else:
        need(pre==[(case,format(p["source"],"x"),"2097152","16")],"actual preflight identity")
        need([(int(a,16),int(a,16)+int(z,16)) for a,z in hlog]==headers,"actual header entries")
        expected_fixed=[(R.fixed_name(n,a),format(a,"x"),format(b-a,"x"),str(int(nm))) for n,a,b,nm in fixed]
        need([x[1:] for x in fixedlog if x[0]=="early"]==expected_fixed,"early fixed coverage")
        if positive or case=="activation-fail":
            need([x[1:] for x in fixedlog if x[0]=="post-map"]==expected_fixed,"post-map fixed coverage")
        else:need(not any(x[0]=="post-map" for x in fixedlog),"early stop reached mapping")
    counts={"baseline":(14,14,14),"alternate-fit":(14,14,14),
            "no-alternate-fit":(6,6,0),"partial-overlap":(0,0,0),
            "registration-fail":(2,1,0),"activation-fail":(14,14,1)}
    need((len(alloc),len(reg),len(active))==counts[case],"actual stage counts "+str((len(alloc),len(reg),len(active))))
    occupied=[(a,b) for _,a,b,_ in fixed]+headers+[(p["entry"],p["entry"]+p["image_size"]),
        (p["initrd_start"],p["initrd_end"]),(p["source"],p["source"]+BLOCK)]
    spans={}
    for i,(name,base,size,align) in enumerate(alloc):
        n,z,a,s,e,_,default,_=pools[i]
        base,size,align=int(base,16),int(size,16),int(align,16)
        span=(base,base+size)
        need(name==n and size==z and align==max(a,2*R.M) and base%align==0 and
             R.contains((s,e),span) and any(R.contains(b,span) for b in banks) and
             all(not R.overlaps(span,x) for x in occupied),"actual interval "+name)
        occupied.append(span);spans[name]=[hex(base),hex(size)]
        if i<len(reg):
            need(reg[i]==(name,format(base,"x"),format(size,"x"),str(int(default))),"actual registration "+name)
        if i<len(active):
            need(active[i]==(name,format(base,"x"),format(size,"x")),"actual activation "+name)
    if positive:
        need(spans["demura_heap_region"][0]==hex(R.ALT[0] if case=="alternate-fit" else R.COMPETE[0]),
             "decisive high pool location")
    return {"case":case,"outcome":"success" if positive else "intentional-stop","stop":stop,
            "allocations":len(alloc),"registrations":len(reg),"activations":len(active),
            "spans":spans,"input_sha256":sha(raw),"serial_sha256":sha(log.encode()),
            "host_terminated_after_stop":terminated,"qemu_exit":rc}

def run(a):
    config(a.config)
    p=place(a.image,a.initrd)
    work=a.out.resolve();work.mkdir(parents=True,exist_ok=False)
    pp=work/"placement.json";pp.write_text(json.dumps(p,indent=2)+"\n")
    loader=work/"loader.dtb"
    cmd=["qemu-system-aarch64",*MACHINE,"-kernel",str(a.image),"-initrd",str(a.initrd),"-append",CMD]
    dump=cmd[:];dump[2]+=",dumpdtb="+str(loader)
    (work/"dump-command.txt").write_text(shlex.join(dump)+"\n")
    sp.run(dump,check=True,timeout=45)
    verify_loader(loader.read_bytes(),p)
    results=[]
    prior=a.prior
    prior_cases=("baseline","alternate-fit","no-alternate-fit") if prior else ()
    if prior:
        need(json.loads((prior/"placement.json").read_text())==p and
             (prior/"loader.dtb").read_bytes()==loader.read_bytes(),"prior exact loader/placement")
        old=json.loads((prior/"results.json").read_text())
        need([x["case"] for x in old]==["baseline","alternate-fit"],"prior positive results")
    for case in CASES:
        if case in prior_cases:
            folder=work/case
            shutil.copytree(prior/case,folder)
            data=merged(loader.read_bytes(),(a.fixtures/(fixture_name(case)+".dtb")).read_bytes(),case,p)
            need(sha(data)==(folder/"input-sha256.txt").read_text().strip(),"prior x0 readback hash")
            gdb=(folder/"gdb.log").read_text()
            ent=re.findall(r"DQ ENTRY pc=([0-9a-f]+) source=([0-9a-f]+) x1=([0-9a-f]+) x2=([0-9a-f]+) x3=([0-9a-f]+)",gdb)
            need(ent==[(format(p["entry"],"x"),format(p["source"],"x"),"0","0","0")],"prior entry witness")
            log=(folder/"serial.log").read_text(errors="replace").replace("\r","")
            # Prior exhaustion case got through guest.wait and reached the
            # verifier; its exact exit code was not serialized. Do not invent it.
            rc=0 if case!="no-alternate-fit" else None
            terminated=case=="no-alternate-fit"
            if terminated:
                need(re.search(r"qemu-system-aarch64: terminating on signal 15 from pid \d+ \(python3\)",log),
                     "prior intentional termination")
            result=verify(case,log,data,p,rc,terminated)
            if not terminated:
                need(result==old[prior_cases.index(case)],"prior positive revalidation")
            result["evidence_run"]=49148594232
            result["reused_without_boot"]=True
            results.append(result)
            print("DQ CASE "+json.dumps(result,sort_keys=True),flush=True)
            (work/"results.json").write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
            continue
        folder=work/case;folder.mkdir()
        frag=a.fixtures/(fixture_name(case)+".dtb")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        qemu=[*cmd,"-S","-gdb",f"tcp:127.0.0.1:{port}"]
        (folder/"qemu-command.txt").write_text(shlex.join(qemu)+"\n")
        raw,inp,back=[folder/x for x in ("raw.bin","injected.dtb","readback.bin")]
        script=folder/"gdb.cmd"
        inject_cmd=shlex.join([sys.executable,str(Path(__file__).resolve()),"inject",
                               str(raw),str(frag),case,str(pp),str(loader),str(inp)])
        script.write_text(f"""set pagination off
set confirm off
set architecture aarch64
set remotetimeout 20
set tcp auto-retry on
target remote 127.0.0.1:{port}
hbreak *{p['entry']:#x}
continue
printf "DQ ENTRY pc=%lx source=%lx x1=%lx x2=%lx x3=%lx\\n", $pc, $x0, $x1, $x2, $x3
if $pc != {p['entry']:#x} || $x0 != {p['source']:#x} || $x1 || $x2 || $x3
 quit 1
end
dump binary memory {raw} $x0 $x0+{BLOCK:#x}
shell {inject_cmd}
restore {inp} binary $x0
dump binary memory {back} $x0 $x0+{BLOCK:#x}
delete breakpoints
detach
quit
""")
        serial=folder/"serial.log"
        terminated=False
        with serial.open("wb") as s:
            guest=sp.Popen(qemu,stdout=s,stderr=sp.STDOUT)
            try:
                time.sleep(1)
                with (folder/"gdb.log").open("wb") as g:
                    sp.run(["gdb-multiarch","--batch","-nx","-x",str(script)],stdout=g,stderr=sp.STDOUT,check=True,timeout=60)
                data=inp.read_bytes();written=back.read_bytes()
                need(written[:len(data)]==data and written[len(data):]==raw.read_bytes()[len(data):],
                     "exact x0 injection readback")
                # Preserve only exact synthetic FDT hashes, not RAM dumps.
                (folder/"input-sha256.txt").write_text(sha(data)+"\n")
                raw.unlink();back.unlink();inp.unlink()
                end=time.monotonic()+180
                while guest.poll() is None and time.monotonic()<end:
                    log=serial.read_text(errors="replace")
                    if case in STOPS and "DQ STOP stage=" in log:
                        # Kernel terminal panic is the witness. It need not
                        # reboot (PSCI may not be initialized yet).
                        guest.terminate();terminated=True;break
                    time.sleep(.2)
                if guest.poll() is None and not terminated:
                    raise TimeoutError("no terminal witness: "+case)
                rc=guest.wait(timeout=10)
            finally:
                if guest.poll() is None:guest.kill();guest.wait()
        log=serial.read_text(errors="replace").replace("\r","")
        result=verify(case,log,data,p,rc,terminated)
        result["evidence_run"]=int(os.environ["GITHUB_RUN_ID"]) if "GITHUB_RUN_ID" in os.environ else None
        result["reused_without_boot"]=False
        results.append(result)
        print("DQ CASE "+json.dumps(results[-1],sort_keys=True),flush=True)
        (work/"results.json").write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
    print("DQ MILESTONE PASS",len(results),flush=True)

def prepare(a):
    # Compile each accepted fixture once, compare exact R53 DTB hashes.
    fixed,pools=R.load(HERE/"round51-results.json")
    expected=json.loads((HERE/"round53-results.json").read_text())
    a.out.mkdir(parents=True,exist_ok=False)
    for case in R.CASES:
        src=a.out/(case+".dts");dst=a.out/(case+".dtb")
        src.write_text(R.generate(case,fixed,pools))
        R.compile_dts(a.tools.resolve(),src,dst)
        result=R.check_dtb(dst,case,fixed,pools,a.tools.resolve())
        need(result["dtb_sha256"]==expected["cases"][case]["dtb_sha256"],"accepted fixture identity")
    # Cheap independent merge and negative altered loader control, no QEMU.
    pp={"entry":0x40200000,"image_size":0x200000,"initrd_start":0x48000000,
        "initrd_end":0x48001000,"source":0x48200000}
    fake={"/":{"#address-cells":struct.pack(">I",2),"#size-cells":struct.pack(">I",2)},
          MEM:{"reg":R.pair(*R.RAM),"device_type":b"memory\0"},
          "/chosen":{"bootargs":CMD.encode()+b"\0","linux,initrd-start":R.u64(pp["initrd_start"]),
                     "linux,initrd-end":R.u64(pp["initrd_end"])},
          "/test-preserve":{"compatible":b"test,preserve\0"}}
    loader=make_fdt(fake)
    for case in CASES:
        merged(loader,(a.out/(fixture_name(case)+".dtb")).read_bytes(),case,pp)
    fake["/chosen"]["rng-seed"]=b"bad"
    try:merged(make_fdt(fake),(a.out/"baseline.dtb").read_bytes(),"baseline",pp)
    except ValueError as exc:need("loader overrides" in str(exc),"wrong negative")
    else:raise AssertionError("altered loader accepted")
    print("DQ CHEAP PASS: four pinned fixtures, six merges, one rejected loader")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    s=sub.add_parser("prepare");s.add_argument("--tools",type=Path,required=True);s.add_argument("--out",type=Path,required=True)
    s=sub.add_parser("run")
    for x in ("image","initrd","config","fixtures","out"):
        s.add_argument("--"+x,type=lambda z:Path(z).resolve(),required=True)
    s.add_argument("--prior",type=lambda z:Path(z).resolve())
    s=sub.add_parser("inject")
    for x in ("raw","fragment"):s.add_argument(x,type=Path)
    s.add_argument("case",choices=CASES)
    for x in ("placement","loader","out"):s.add_argument(x,type=Path)
    a=p.parse_args()
    if a.mode=="prepare":prepare(a)
    elif a.mode=="run":run(a)
    else:inject(a.raw,a.fragment,a.case,a.placement,a.loader,a.out)
if __name__=="__main__":main()
