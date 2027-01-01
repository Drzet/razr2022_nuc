#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Emulator-only execution test; never packages or operates a handset."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent
IMAGE_SHA="0c57da85c644612106cba32d3528151c73b752ad72eb0f20b898f677406e5e65"

def require(ok,msg):
    if not ok: raise ValueError(msg)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(args,env,cwd):
    return subprocess.run([str(a) for a in args],env=env,cwd=cwd,check=True)

def test(args):
    sysroot=Path(args.sysroot).resolve()
    adapter=Path(args.adapter).resolve()
    image=Path(args.image).resolve()
    work=Path(args.work).resolve()
    require(sha(image)==IMAGE_SHA,"public Debian test Image hash changed")
    work.mkdir(parents=True,exist_ok=False)
    tools=sysroot/"usr/bin"; q=tools/"qemu-system-aarch64"
    cross=str(tools/"aarch64-linux-gnu-")
    env=dict(os.environ,LD_LIBRARY_PATH=str(sysroot/"usr/lib/x86_64-linux-gnu")+":"+str(sysroot/"lib/x86_64-linux-gnu"),
             PATH=str(tools)+":"+os.environ["PATH"],DTC=str(tools/"dtc"))
    for mode,el,psci in [("el1-hvc",1,"hvc"),("el2-smc",2,"smc"),("el1-smc",1,"smc")]:
        if args.mode and mode!=args.mode: continue
        cwd=work/mode; cwd.mkdir()
        machine="virt" if psci=="hvc" else "virt,virtualization=on"
        opts=[str(q),"-L",str(sysroot/"usr/share/qemu"),"-machine",machine,
              "-cpu","cortex-a57","-m","2G","-smp","1","-nodefaults","-display","none"]
        dump=opts.copy(); dump[dump.index("-machine")+1]=machine+",dumpdtb=virt.dtb"
        run(dump,env,cwd)
        shutil.copyfile(adapter/"stock.dts",cwd/"stock.dts")
        (cwd/"sysroot").symlink_to(sysroot)
        run([sys.executable,adapter/"prepare.py"],env,cwd)
        method=subprocess.check_output([tools/"fdtget",cwd/"template.dtb","/psci","method"],
                                       text=True,env=env).strip()
        require(method==psci,"virtual platform PSCI conduit mismatch")
        size=struct.unpack_from("<Q",image.read_bytes()[:64],16)[0]
        c={"profile":"emulator","load_base":0xa8000000,"image_max_end":0xadfff000,
           "fdt_allow_start":0xadfff000,"fdt_allow_end":0xb8000000,"kernel_pa_bits":48,
           "cma_alignment":0x200000,"entry_el":el,"psci":psci,
           "image_sha256":sha(image),"template_sha256":sha(cwd/"template.dtb"),
           "backing_assumption_acknowledged":True}
        (cwd/"contract.json").write_text(json.dumps(c))
        for cache in (0,1,None):
            out=cwd/f"prefix-{cache}"
            trampoline_cache=1 if cache is None else cache
            build=[sys.executable,SOURCE/"build-prefix.py","--image",image,"--template",cwd/"template.dtb",
                 "--contract",cwd/"contract.json","--adapter",adapter,"--out",out,"--cross",cross]
            if cache is not None: build.extend(["--expect-cache",cache])
            run(build,env,cwd)
            run([cross+"objcopy","-O","binary",out/"prefix.elf",out/"prefix.bin"],env,cwd)
            pref=(out/"prefix.bin").read_bytes(); payload=image.read_bytes()
            require(len(pref)<2<<20,"prefix exceeds offset")
            wrapped=pref.ljust(2<<20,b"\0")+payload.ljust(size,b"\0")
            require(wrapped[2<<20:(2<<20)+len(payload)]==payload,"inner bytes changed")
            (out/"wrapped.Image").write_bytes(wrapped)
            cases=["positive"] if cache!=1 else ["positive","wrong-board","bad-pointer","bad-args","collision",
                     "positive-alt-tree","past-end-tree"]
            for case in cases:
                trial=out/case; trial.mkdir()
                source={"positive-alt-tree":0xb4000000,"past-end-tree":0xb7f00000}.get(case,0xb0000000)
                raw=trial/"trampoline.Image"
                obj=trial/"trampoline.o"
                run([cross+"gcc","-c","-x","assembler-with-cpp",f"-DCACHE_ON={trampoline_cache}",
                     f"-DBAD_POINTER={int(case=='bad-pointer')}",f"-DBAD_ARGS={int(case=='bad-args')}",
                     f"-DDROP_EL1={int(mode=='el1-smc')}",f"-DMOVE_FDT={source}",
                     HERE/"trampoline.S","-o",obj],env,cwd)
                run([cross+"objcopy","-O","binary",obj,raw],env,cwd)
                dtb=trial/"input.dtb"
                shutil.copyfile(cwd/"stock.dtb",dtb)
                if case=="wrong-board":
                    run([tools/"fdtput","-t","x",dtb,"/","qcom,board-id","45","c001"],env,cwd)
                if case=="collision":
                    run([tools/"fdtput","-c",dtb,"/reserved-memory/blocker@a8400000"],env,cwd)
                    run([tools/"fdtput","-t","x",dtb,"/reserved-memory/blocker@a8400000","reg","0","a8400000","0","100000"],env,cwd)
                    run([tools/"fdtput","-t","x",dtb,"/reserved-memory/blocker@a8400000","no-map"],env,cwd)
                log=trial/"serial.log"
                cmd=[*opts,"-serial","file:"+str(log),"-monitor","none","-qmp","stdio","-no-reboot",
                     "-kernel",str(raw),"-device",f"loader,file={out/'wrapped.Image'},addr=0xa8000000,force-raw=on",
                     "-initrd",str(cwd/"initrd.cpio"),"-append","console=ttyAMA0 rdinit=/init nokaslr panic=-1",
                     "-dtb",str(dtb)]
                proc=subprocess.run(cmd,input='{"execute":"qmp_capabilities"}\n',stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE,text=True,env=env,cwd=cwd,timeout=40)
                (trial/"qmp.log").write_text(proc.stdout)
                events=[]
                for line in proc.stdout.splitlines():
                    try: events.append(json.loads(line))
                    except json.JSONDecodeError: pass
                shutdown=[e.get("data",{}).get("reason") for e in events if e.get("event")=="SHUTDOWN"]
                serial=log.read_text(errors="replace") if log.exists() else ""
                require(proc.returncode==0,"QEMU did not terminate normally")
                if case.startswith("positive"):
                    for marker in ("INITRD REACHED","WITNESS TEMPLATE PASS","WITNESS CMA PASS",
                                   "reboot: Power down","CHOSEN: console=ttyAMA0 rdinit=/init nokaslr panic=-1","map non-reusable firmware@a8000000",
                                   f"map non-reusable firmware@{source:x}"):
                        require(marker in serial,f"virtual boot missing witness: {marker}")
                    require("guest-shutdown" in shutdown,"positive did not power down")
                else:
                    require("guest-reset" in shutdown,"negative did not request PSCI guest reset")
                    require("Booting Linux" not in serial and "INITRD REACHED" not in serial,
                            "negative reached inner kernel")
                print(f"PASS {mode} C={trampoline_cache} {case}{' (no test-state assertion)' if cache is None else ''}: {shutdown[-1]}",flush=True)
    print("PASS: unchanged Linux booted in both cache states; all negative cases restarted via PSCI.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sysroot",required=True);p.add_argument("--image",required=True)
    p.add_argument("--adapter",required=True);p.add_argument("--work",required=True)
    p.add_argument("--mode",choices=("el1-hvc","el2-smc","el1-smc"))
    try:test(p.parse_args())
    except (ValueError,OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
        raise SystemExit("STOP: "+str(e)) from e
if __name__=="__main__": main()
