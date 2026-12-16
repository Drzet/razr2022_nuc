#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline qualification of the separate native ACM session, no handset access."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import zipfile
# Reuse accepted TLMM producer and static ELF checks only, not its test suite.
import qualify_oneli_tlmm_indicator as prior

SOURCE="6873a8ed3a188432f2f0a279f6788e09a9c5fc61"
BASE="51e1183bbf256dd0cb42e9ccdc7ed93d1300272c"
PRIOR_ARTIFACT=17037911594
PRIOR_ZIP="36380981b2cd510d59878cf42c82ef4ef17396e8a91e5f03ad4b9b1d35a3df7f"
PRIOR_INIT="c7fa95efa23328009d22bb9c31b9b233d0cc3d1878936d4fa5ded98076dda0fe"
PRIOR_REPORT="371e41ee3469e073dd051fa10fd54407d0de543a7a842c22cf94a6634539a08b"
PRIOR_BINDING="aa47a8d3948527a2459bd78993c2ca471fc721b1c4f20b1db04b8ee70003b31e"
PRODUCT="ONELI_NATIVE_ACM_SESSION_V1"
MARKER="N1_NATIVE_ACM_DESCRIPTOR_V1"
PROFILE="N1_NATIVE_ACM_SESSION_V1"
p=prior.p
require=p.require
sha=prior.sha
CC=prior.CC
CFLAGS=prior.CFLAGS
LDFLAGS=prior.LDFLAGS
SPECS=prior.SPECS

def run(tree,cmd,timeout=90):
    return sp.check_output(cmd,cwd=tree,timeout=timeout,
        env=dict(os.environ,LC_ALL="C",PYTHONDONTWRITEBYTECODE="1"))

def write_json(path,data):
    path.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")

def prior_inputs(path,out):
    require(path.stat().st_size==386855 and sha(path.read_bytes())==PRIOR_ZIP,"accepted consumer ZIP")
    with zipfile.ZipFile(path) as z:
        require(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,"ZIP CRC / unique members")
        for name,digest in (("init",PRIOR_INIT),("qualification-report.json",PRIOR_REPORT),
                            ("owner-binding.json",PRIOR_BINDING)):
            require(sha(z.read(name))==digest,"accepted member "+name)
        report=json.loads(z.read("qualification-report.json"))
        binding=json.loads(z.read("owner-binding.json"))
        require(report["status"]=="PASS" and report["release"]==p.RELEASE and
            report["producer"]==p.PRODUCER_ID and binding["init_sha256"]==PRIOR_INIT and
            binding["producer_sha256"]==p.FIXED["producer_sha256"],"accepted baseline contract")
        modules=out/"modules";modules.mkdir()
        for name,pin in p.MODULES.items():
            data=z.read("modules/"+name)
            p.check_module(name,data)
            (modules/name).write_bytes(data)
        (out/"producer-audit.json").write_bytes(z.read("producer-audit.json"))
        return report

def fixtures(tree,out):
    src=tree/"tests/userspace/native-acm-test.c"
    evidence={}
    for mode,cc,flags,runner in (
        ("host","cc",["-O2"],[]),
        ("sanitizer","cc",["-O1","-g","-fno-pie","-no-pie","-fsanitize=address,undefined","-fno-omit-frame-pointer"],[]),
        ("arm64",CC,["-O2","-static"],["qemu-aarch64"])):
        exe=out/("fixture-"+mode)
        run(tree,[cc,"-std=c11","-Wall","-Wextra","-Werror",*flags,str(src),"-o",str(exe)])
        log=run(tree,[*runner,str(exe)],timeout=30)
        require(log.count(b"PASS ")==4 and b"NATIVE_ACM_FIXTURE_PASS\n" in log,"new behavior fixture "+mode)
        (out/(mode+".log")).write_bytes(log)
        evidence[mode]={"groups":4,"log_sha256":sha(log)}
        exe.unlink()
    return evidence

def inspect(tree,obj,exe,base_report,dest):
    data=exe.read_bytes()
    base=prior.load(tree,"accepted_elf_verifier","tests/userspace/calibration-n1-verify.py")
    base.elf_gate(data)
    elf=run(tree,[prior.READELF,"-h","-l","-d",str(exe)]).decode()
    require(not re.search(r"\b(?:INTERP|NEEDED|DYNAMIC)\b",elf),"static ELF only")
    imports_text=run(tree,[prior.NM,"-u",str(obj)]).decode()
    imports={line.split()[-1] for line in imports_text.splitlines() if line.strip()}
    old=set(base_report["output"]["imports"])
    new=imports-old
    permitted={"mknodat","unlinkat","tcgetattr","tcsetattr","cfmakeraw","klogctl","__mknodat","gnu_dev_makedev"}
    require(new<=permitted and {"tcgetattr","tcsetattr","cfmakeraw","klogctl","unlinkat"}<=imports and
        bool({"mknodat","__mknodat"}&imports),"exact additional ACM imports: "+repr(sorted(new)))
    defined=run(tree,[prior.NM,"--defined-only",str(exe)]).decode()
    require(not re.search(r" [TtWw] (?:_*(?:popen|posix_spawn|posix_spawnp|spawni|execve|execvpe|execv|execvp|execl|execlp|execle)(?:64|\.[^\s]+)?|_IO_(?:new_|old_)?proc_open)$",defined,re.M),
        "no arbitrary process launcher")
    relocs=run(tree,[prior.READELF,"-rW",str(obj)]).decode()
    require(all(g in relocs for g in base.GUARDS),"stack guard relocations")
    require(not any(s in data for s in (b"/bin/sh",b"/dev/block",b"/dev/mem",b"/proc/kmsg",
        b"ONELI_NATIVE_PRIVATE_026dc943_V1",b"N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1")),
        "no stale descriptor or storage/shell paths")
    require(all(x in data for x in (PROFILE.encode(),b"BEGIN DMESG",b"port_num",b"/sys/class/tty/ttyGS%u/dev",
        b"OK exit;",b"flash_fault",b"50000\n")),"session/LED markers")
    q=dict(init_bytes=len(data),init_sha256=sha(data),descriptor_marker=MARKER,
           descriptor_product=PRODUCT,descriptor_vid="0x1209",descriptor_pid="0x0001")
    p.check_init(data,q)
    require(q["init_sha256"]!=PRIOR_INIT,"distinct interactive ELF")
    for name,value in (("elf.txt",elf),("imports.txt",imports_text),("defined.txt",defined),("relocs.txt",relocs)):
        (dest/name).write_text(value)
    return dict(bytes=len(data),sha256=sha(data),imports=sorted(imports),
        new_imports=sorted(new),removed_imports=sorted(old-imports),static_elf="PASS",
        markers="PASS",negative_symbols="PASS",stack_guard_relocations="PASS")

def qualify(tree,archive,out):
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REPOSITORY")=="Drzet/razr2022_nuc" and
        os.getenv("GITHUB_REF")=="refs/heads/razr/userspace-native-acm","assigned hosted scope")
    require(run(tree,["git","rev-parse","HEAD"]).strip()==SOURCE.encode(),"exact source")
    changed=run(tree,["git","diff","--name-only",BASE,"HEAD"]).decode().splitlines()
    require(bool(changed) and all(x.startswith("userspace/n1-native-acm/") or x in {"tests/userspace/native-acm-test.c","scripts/qualify_oneli_native_acm.py",".github/workflows/userspace-native-acm.yml"}
        for x in changed),"preserved reference source")
    require(not run(tree,["git","status","--porcelain","--untracked-files=all"]),"clean source")
    require(sha(run(tree,[CC,"-dumpspecs"]))==SPECS,"accepted compiler specs")
    out.mkdir()
    base_report=prior_inputs(archive,out)
    evidence=fixtures(tree,out)
    run(tree,["python3","-B","userspace/n1-native-acm/derive.py"])
    src=tree/"userspace/n1-native-acm"
    source_pins={p.name:sha(p.read_bytes()) for p in sorted(src.iterdir()) if p.is_file()}
    generated=out/"source";generated.mkdir()
    for name in source_pins:(generated/name).write_bytes((src/name).read_bytes())
    results=[]
    for label in ("a","b"):
        d=out/("build-"+label);d.mkdir()
        run(tree,["python3","-B","userspace/adapter-status/configure-release.py",
            str(src/"kernel.release"),str(d)])
        require(sha((d/"expected-release.h").read_bytes())==prior.HEADER,"exact kernel release header")
        obj=d/"consumer.o";exe=d/"init"
        run(tree,[CC,*CFLAGS,"-I"+str(d),"-c",str(src/"init.c"),"-o",str(obj)])
        run(tree,[CC,*LDFLAGS,"-o",str(exe),str(obj)])
        result=inspect(tree,obj,exe,base_report,d)
        results.append(result)
    require(results[0]==results[1] and (out/"build-a/init").read_bytes()==(out/"build-b/init").read_bytes(),
        "repeat build identity")
    result=results[0]
    (out/"init").write_bytes((out/"build-a/init").read_bytes())
    (out/"init").chmod(0o755)
    (out/"contract.h").write_bytes((src/"contract.h").read_bytes())
    for name in ("elf.txt","imports.txt","defined.txt","relocs.txt"):
        (out/name).write_bytes((out/"build-a"/name).read_bytes())
    import shutil
    shutil.rmtree(out/"build-a");shutil.rmtree(out/"build-b")
    policy=dict(setup_ms=20000,session_ms=150000,cleanup_ms=177000,recovery_ms=180000,
                minimum_early_exit_ms=26000,fallback_ms=41000,retry_ms=15000,
                vocabulary=["help","ping","uname","identity","udc","dmesg","exit"],
                max_log_bytes=32768,storage="RAM only",network=False)
    report=dict(schema="oneli-native-acm-qualification-v1",status="PASS",source_commit=SOURCE,
        base_handoff=BASE,release=p.RELEASE,kernel=p.KERNEL,producer=p.PRODUCER_ID,
        producer_sha256=p.FIXED["producer_sha256"],prior_artifact=PRIOR_ARTIFACT,
        prior_report_sha256=PRIOR_REPORT,prior_init_sha256=PRIOR_INIT,source_pins=source_pins,
        test_sha256=sha((tree/"tests/userspace/native-acm-test.c").read_bytes()),
        qualification_script_sha256=sha(Path(__file__).read_bytes()),compiler_specs_sha256=SPECS,
        tools={t:run(tree,[t,"--version"]).decode() for t in (CC,"cc","qemu-aarch64")},
        cflags=list(CFLAGS),ldflags=list(LDFLAGS),repeat_builds=2,output=result,fixtures=evidence,
        policy=policy,standalone_executed=False,physical_transport_validated=False,
        scope="actual stream/timer code on PTY and fake clocks; no real UDC/ttyGS/LED/log backend execution")
    rp=out/"qualification-report.json";write_json(rp,report)
    binding=dict(schema="oneli-native-acm-consumer-binding-v1",release=p.RELEASE,kernel=p.KERNEL,
        producer=p.PRODUCER_ID,producer_sha256=p.FIXED["producer_sha256"],
        qualified_source_commit=SOURCE,base_handoff=BASE,prior_artifact=PRIOR_ARTIFACT,
        init_bytes=result["bytes"],init_sha256=result["sha256"],
        contract_sha256=sha((out/"contract.h").read_bytes()),qualification_report_sha256=sha(rp.read_bytes()),
        descriptor_vid="0x1209",descriptor_pid="0x0001",descriptor_product=PRODUCT,
        descriptor_marker=MARKER,session_marker=PROFILE,policy=policy,
        modules={name:{"bytes":n,"sha256":h} for name,(n,h) in p.MODULES.items()})
    bp=out/"owner-binding.json";write_json(bp,binding)
    summary=dict(status="NATIVE_ACM_OFFLINE_PASS",release=p.RELEASE,init_bytes=result["bytes"],
        init_sha256=result["sha256"],contract_sha256=binding["contract_sha256"],
        report_sha256=binding["qualification_report_sha256"],binding_sha256=sha(bp.read_bytes()),
        fixtures=evidence,physical_transport_validated=False)
    write_json(out/"summary.json",summary)
    print(json.dumps(summary,sort_keys=True),flush=True)

if __name__=="__main__":
    os.umask(0o077)
    sys.dont_write_bytecode=True
    qualify(*(Path(x).resolve() for x in sys.argv[1:]))
