#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""UART combined indicator qualification, ordinary retained CI artifacts.

Use an exact fresh Userspace 5 worktree, public producer-audited modules,
and the accepted cross compiler. No real USB, handset, mount or standalone
PID1 execution. Full enabled wrapped fixture runs only with fake workers.
The result is a candidate owner binding, not approval for packing or boot.
"""
import argparse
import hashlib
import importlib.util
import json
import io
import tarfile
import zipfile
import struct
import os
from pathlib import Path
import re
import stat
import subprocess as sp
import sys
from types import SimpleNamespace

import package_oneli_rng512_combined as p

# Reuse the previously accepted byte/ELF/module inspection functions with
# the independently audited new producer constants. No packaging invocation.
p.RELEASE="7.3.0-rc6-uartdiag-gc16cf8c8efab"
p.KERNEL="c16cf8c8efab18142f931a9f703bf5281098691a"
p.PRODUCER_ID=17033697085
p.MODULES={
    "libcomposite.ko":(90752,"665b6bf89ac5a087b2cec5abf918a429accdf490c918e6ba98116a1e6a2b3d80"),
    "u_serial.ko":(25496,"c36dd490233eee01a90c25ad7b263f769b8eae3ca19b0942a3e66d756bd8a0a8"),
    "usb_f_acm.ko":(16520,"1feedd12761c66a8a7af0dab2f8df16cd21a352a73b1fd8cb6a8d5519ffba724")}
p.FIXED=dict(schema="oneli-uart-indicator-owner-binding-v1",release=p.RELEASE,kernel=p.KERNEL,
             producer_sha256="1a5213640604018e86a851ca18a2ce5a4657320124105ace8e1e6accf9c9ad86",
             bound_handoff="5c593dfaf177064a3f1cf0504336795e213e759b")
PRIOR_RELEASE="7.3.0-rc6-uartdiag-g839fbb81db10"
PRIOR_INIT="d1317a3c3ae896f5ca18f2689e387f0cb8969e2b4699390f2d236ae496ef96d7"
PRIOR_REPORT="ddf6f06cd925acad8de83831ee90d8468de140bd36e6e25bb10f9b12db83f248"
PRIOR_ZIP="0b945fe72988a7c83bde8d03f5c03da101d88cffb8f08806990ff773f6dcfd10"

SOURCE="ebd5877d3047b2b028d8ed660757d57467ba9eed"
HANDOFF="e4b3185cc62f7d9a2b0fa952572818236bd148a0"
PRODUCT="ONELI_NATIVE_PRIVATE_026dc943_V1"
MARKER="N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1"
CONTRACT="userspace/n1-indicator/contract.h"
PATCH="docs/boot/evidence/indicator-private-enable.patch"
DISABLED_SHA="a83156359dad3fa57e8396874a295d13b3df041d6b2333866179fcb9a96d49cb"
ENABLED_SHA="47c4d52a9b52e00e4dd218cd635cce56d2f2ef8182c64001e72679b5fe09d338"
PATCH_SHA="671bb29ee6343644f5cbdd78448d0a70a227c4862e4009763e56720515b1353e"
SPECS="6d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8"
HEADER="bbf74b1db0407dc68257176d55c941d03b868eb6108c26e7e5e61714d99afa6f"
PINS={
    CONTRACT:DISABLED_SHA,
    "userspace/n1-indicator/init.c":"8c3506c1106228cd5bfbdd5d3046e98708a30a89733c9fdf720acd41269cd49c",
    "userspace/n1-indicator/kernel.release":"c865012d70037eb3eca586ca7b185f54c1ccc4e44c0fcd50abe0ead4e244dd98",
    "userspace/n1-indicator/linux.h":"e427b831d9df3ed8e71637388f75318a8a2244be6afbc0dd53512016a115cdc8",
    "userspace/n1-indicator/milestone.h":"6ddd35ad700c01110b6fc51de0ad31e80d8ab90969ada3b61084676b68872da5",
    "userspace/n1-indicator/transport.h":"29f442f5132408f5f753f26e4826830eecda321408b8141c5eed7eb150271757",
    PATCH:PATCH_SHA,
    "tests/userspace/indicator-test.h":"f08ba1b078c9044f5f92f24a8b3466683311ffab477f733df9800614ec0878fa",
    "tests/userspace/indicator-private-spec-test.py":"83b935544666f6e932a05db434965a03b4e9cda552f5d465bcf73283eb27ad49",
    "tests/userspace/indicator-audit.py":"7b3595cb496046bd42097cc72679fd38d65ae62475f5a5ef89c31f631ba1ca0e",
    "tests/userspace/indicator-run.py":"0f6de685c72eb100eb55c1b1cb4e575221ce244e14bda9774c405e11d4b467f7",
    "tools/oneli-indicator-private-observer.py":"68071d234f714ad5c13d0c611d62c0c3a5a2dbb13d1ac036fb2bb9eb2c421ac7",
    "docs/boot/evidence/indicator-private-matcher.mjs":"dd26d070c225796a4cde1fa7634b523c086f5ff22507c2a8de594d5954bb9c9d",
    "tests/userspace/indicator-private-observer-test.py":"b6a83e593c3de9ecd2acd67acd7ffba81c17c92669424ac6113e3ab5034d47bf",
}
CC="aarch64-linux-gnu-gcc"
NM="aarch64-linux-gnu-nm"
READELF="aarch64-linux-gnu-readelf"
CFLAGS=("-std=c11","-Os","-Wall","-Wextra","-Werror","-fno-ident","-fno-pie",
        "-ffunction-sections","-fdata-sections","-fstack-protector-strong")
LDFLAGS=("-static","-no-pie","-Wl,--gc-sections,--build-id=none")
require=p.require
def sha(b):return hashlib.sha256(b).hexdigest()
def write_json(path,obj):
    with path.open("x") as f:
        json.dump(obj,f,sort_keys=True,indent=2);f.write("\n")
def capture(tree,cmd,env=None,timeout=180):
    return sp.check_output(cmd,cwd=tree,env=env,timeout=timeout)
def git(tree,*args):
    env=dict(os.environ,GIT_NO_REPLACE_OBJECTS="1",GIT_NO_LAZY_FETCH="1",
             GIT_ALLOW_PROTOCOL="",GIT_TERMINAL_PROMPT="0")
    return capture(tree,["git",*args],env)
def load(tree,name,path):
    spec=importlib.util.spec_from_file_location(name,tree/path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
def clean_tree(tree,enabled=False):
    require(git(tree,"rev-parse","HEAD").strip()==SOURCE.encode(),"exact Userspace5 source commit")
    expected=(" M "+CONTRACT+"\n").encode() if enabled else b""
    require(git(tree,"status","--porcelain","--untracked-files=all","--ignored")==expected,
            "fresh exact private worktree / sole contract edit")
    for path,digest in PINS.items():
        require(sha((tree/path).read_bytes())==(ENABLED_SHA if enabled and path==CONTRACT else digest),
                "source pin "+path)
def replace_once(text,before,after):
    require(text.count(before)==1,"exact fixture rewrite anchor")
    return text.replace(before,after,1)
def fixture_rewrites(tree):
    """Pure text transform; can be tested without compiling enabled code."""
    files={}
    path="tests/userspace/indicator-run.py"
    s=(tree/path).read_text()
    s=replace_once(s,'    assert (DIR/"contract.h").read_text()==contract\n',
        '    assert sha(contract.encode())=="'+DISABLED_SHA+'"\n'
        '    assert sha((DIR/"contract.h").read_bytes())=="'+ENABLED_SHA+'"\n')
    # The reconstructed disabled baseline remains checked; only the actual
    # local contract is now enabled. Real backend/fake fork wrapper unchanged.
    s=replace_once(s,'scope="exact bound producer; simulated LED/USB workers, fixture USB disabled"',
        'scope="exact enabled local contract; simulated LED/USB workers, real backend never invoked"')
    s=replace_once(s,"hash_checks();gate_tests();faults();indicator_tests();",
        "hash_checks();gate_tests();(void)faults;(void)indicator_tests;")
    files[path]=s
    path="tests/userspace/descriptor-test.c"
    s=(tree/path).read_text()
    s=replace_once(s,"assert(DESCRIPTOR_LAB_APPROVED==0);","assert(DESCRIPTOR_LAB_APPROVED==1);")
    # UART libcomposite is larger; preserve one extra byte to test EOF.
    s=replace_once(s,"static unsigned char b[90745];",
        "static unsigned char b["+str(max(n for n,_ in p.MODULES.values())+1)+"];")
    s=replace_once(s,"descriptor_launch(SELECTED,SELECTED,1000,42000);assert(!model.launches&&real_child==-1);",
        "descriptor_launch(SELECTED,SELECTED,1000,42000);assert(!model.launches&&real_child==-1&&indicator_fork_calls==1);")
    s=replace_once(s,'pass("fixture-identity-production-disabled");','pass("private-identity-one-fake-fork");')
    s=replace_once(s,'release="7.3.0-rc6-g931a386b0fe0";','release="'+PRIOR_RELEASE+'";')
    files[path]=s
    path="tests/userspace/indicator-test.h"
    s=(tree/path).read_text()
    s=replace_once(s,"INDICATOR_PRODUCER_BOUND==1&&DESCRIPTOR_LAB_APPROVED==0",
                      "INDICATOR_PRODUCER_BOUND==1&&DESCRIPTOR_LAB_APPROVED==1")
    s=replace_once(s,"descriptor_launch(SELECTED,SELECTED,1000,42000);assert(!indicator_fork_calls);",
                      "descriptor_launch(SELECTED,SELECTED,1000,42000);assert(indicator_fork_calls==1);")
    s=replace_once(s,"indicator_start(1000);assert(indicator_fork_calls==1&&real_child==-1);",
                      "indicator_start(1000);assert(indicator_fork_calls==2&&real_child==-1);")
    files[path]=s
    # The accepted runner pins descriptor-test.c. Its private test-only
    # rewrite must have its own exact pin, after the original pin was
    # verified by accepted.derive() before activation. Do not skip PINS.
    key="tests/userspace/descriptor-test.c"
    original=sha((tree/key).read_bytes())
    require(original=="b0f11e73d571e81a97bf14b04dcfcff29581cbdf0567a1ec13f528e5af49e487",
            "accepted descriptor fixture pin")
    runner="tests/userspace/indicator-run.py"
    files[runner]=replace_once(files[runner],'"'+key+'":"'+original+'"',
                               '"'+key+'":"'+sha(files[key].encode())+'"')
    return files
def local_wrapped(tree,out,modules,env):
    files=fixture_rewrites(tree)
    original={name:(tree/name).read_bytes() for name in files}
    evidence={}
    try:
        for name,s in files.items():(tree/name).write_text(s)
        logs=[]
        for mode,args in (("arm64",["--cc",CC,"--static","--runner","qemu-aarch64"]),):
            dest=out/("wrapped-"+mode);dest.mkdir(mode=0o700)
            cmd=["python3","-B","tests/userspace/indicator-run.py","--evidence",str(dest),*args]
            log=capture(tree,cmd,dict(env,DESCRIPTOR_TEST_MODULES=str(modules)),timeout=240)
            (dest/"run.log").write_bytes(log)
            labels=[x for x in log.splitlines() if x.startswith(b"PASS ")]
            require(len(labels)==len(set(labels))==22 and
                    b"INDICATOR_FIXTURE_PASS cases=22" in log.splitlines() and
                    b"PASS private-identity-one-fake-fork" in labels,"enabled wrapped case coverage")
            logs.append(log)
            evidence[mode]={"cases":22,"log_sha256":sha(log)}
        require(len(logs)==1,"one changed-input fixture execution")
    finally:
        for name,b in original.items():(tree/name).write_bytes(b)
    clean_tree(tree,True)
    return dict(modes=evidence,fixture_rewrite_sha256={k:sha(s.encode()) for k,s in files.items()},
                real_backend_executed=False)
def inspect_binary(tree,obj,exe,base):
    binary=exe.read_bytes()
    base.elf_gate(binary)
    elf=capture(tree,[READELF,"-h","-l","-d",str(exe)]).decode()
    require(not re.search(r"\b(?:INTERP|NEEDED|DYNAMIC)\b",elf),"dynamic ELF fields")
    imports_text=capture(tree,[NM,"-u",str(obj)]).decode()
    imports={line.split()[-1] for line in imports_text.splitlines() if line.strip()}
    allowed=base.ALLOWED|set("mkdir rmdir symlink unlink umount2 realpath snprintf syscall strncmp __realpath_chk __snprintf_chk mmap unshare lstat fstatat".split())
    required=base.REQUIRED|base.GUARDS|{"mmap","unshare","lstat","fstatat"}
    require(not imports-allowed and required<=imports,"strict allowed/required imports")
    defined=capture(tree,[NM,"--defined-only",str(exe)]).decode()
    require(all(re.search(r" [Tt] "+x+r"$",defined,re.M) for x in ("main","descriptor_helper","indicator_worker")),
            "main or retained backend missing")
    require(not re.search(r"\s(?:unused_round42_main|handset_main|n1_host_slot|unused_discard_main)(?:\.[^\s]+)?$",defined,re.M),
            "excluded diagnostic symbol retained")
    require(not re.search(r" [TtWw] (?:_*(?:popen|posix_spawn|posix_spawnp|spawni|execve|execvpe|execv|execvp|execl|execlp|execle)(?:64|\.[^\s]+)?|_IO_(?:new_|old_)?proc_open)$",defined,re.M),
            "forbidden shell/process-launch implementation retained")
    relocs=capture(tree,[READELF,"-rW",str(obj)]).decode()
    require(all(g in relocs for g in base.GUARDS),"stack guard relocations")
    require(not any(s in binary for s in (*base.FORBIDDEN,*base.MARKERS.values(),
        b"/dev/ttyGS",b"/bin/sh",b"RAZR_USB_ACM_UNAUTHENTICATED")),"forbidden data path")
    require(all(x+b"\0" in binary for x in (b"flash_fault",b"max_flash_brightness",
        b"max_flash_timeout",b"50000\n")),"missing LED safety markers")
    q=dict(init_bytes=len(binary),init_sha256=sha(binary),descriptor_marker=MARKER,
           descriptor_product=PRODUCT,descriptor_vid="0x1209",descriptor_pid="0x0001")
    require(q["init_sha256"] not in (p.DISABLED_INIT[1],p.previous.INIT[1]),"stale executable")
    require(b"7.3.0-rc6-g026dc9430077" not in binary and b"7.3.0-rc6-g25d4c756069c" not in binary and PRIOR_RELEASE.encode() not in binary and len(imports)==49,"old release or changed import count")
    p.check_init(binary,q)
    for name,txt in (("elf.txt",elf),("imports.txt",imports_text),("defined.txt",defined),("relocs.txt",relocs)):
        (exe.parent/name).write_text(txt)
    return dict(bytes=len(binary),sha256=sha(binary),imports=sorted(imports),
                static_elf="PASS",negative_symbols="PASS",markers="PASS",stack_guard_relocations="PASS",
                unexpected_imports=0,missing_required_imports=0)
def compile_two(tree,out,env):
    base=load(tree,"accepted_calibration_verifier","tests/userspace/calibration-n1-verify.py")
    require(base.CFLAGS==CFLAGS and base.LDFLAGS==LDFLAGS,"accepted compile flags")
    results=[]
    for run in ("a","b"):
        d=out/("build-"+run);d.mkdir(mode=0o700)
        capture(tree,["python3","-B","userspace/adapter-status/configure-release.py",
                      "userspace/n1-indicator/kernel.release",str(d)],env)
        require(sha((d/"expected-release.h").read_bytes())==HEADER,"release header digest")
        obj,exe=d/"consumer.o",d/"init"
        capture(tree,[CC,*CFLAGS,"-I"+str(d),"-c","userspace/n1-indicator/init.c","-o",str(obj)],env)
        capture(tree,[CC,*LDFLAGS,"-o",str(exe),str(obj)],env)
        exe.chmod(0o600) # output is never executed on host
        results.append(inspect_binary(tree,obj,exe,base))
    require(results[0]==results[1] and
            (out/"build-a/init").read_bytes()==(out/"build-b/init").read_bytes(),"repeat build identity")
    return results[0]

def checked_zip(path,digest,size):
    require(path.stat().st_size==size and sha(path.read_bytes())==digest,"exact archive")
    z=zipfile.ZipFile(path)
    require(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,"ZIP members/CRC")
    return z

def producer_audit(producer,verification,modules,tree):
    old=load(tree,"previous_indicator_audit","tests/userspace/indicator-audit.py")
    expected={
        "Image":"2ca30cc3bf34cc8cdc745e43e0d88adfc90f917b5e03a8ea1fd8ba3ead701287",
        "kernel.config":"f53a66c9e099f74f0286ad875a15fc0863803fe75d0f6a4a3c3a8c5986098710",
        "kernel.release":"c865012d70037eb3eca586ca7b185f54c1ccc4e44c0fcd50abe0ead4e244dd98",
        "sm8475-motorola-oneli.dtb":"ec9051c0b68e491cd5a7eb46c1102f64a3cc7c6eef7cb7474e4b902dae71036e",
        "System.map":"ca7271432066ef05c290a457d76f5c7bc30deed25f62a30cd91faae6c37e7cae",
        "Module.symvers":"9c854ab9045259cd903d5513f6b14dd1d25f5ddd2703d55ef38839c1d0122c12"}
    names=set(expected)|{"modules.builtin","modules.builtin.modinfo","modules.order","modules.tar.zst","source-identity.txt"}
    with checked_zip(producer,p.FIXED["producer_sha256"],31246660) as z:
        rows={}
        for line in z.read("SHA256SUMS").decode().splitlines():
            digest,name=line.split();require(name.startswith("./") and name[2:] in names and name[2:] not in rows,"manifest member")
            name=name[2:];require(sha(z.read(name))==digest,"manifest hash "+name);rows[name]=digest
        require(set(rows)==names and all(rows[k]==v for k,v in expected.items()),"11 exact manifest members")
        require(z.read("kernel.release")== (p.RELEASE+"\n").encode(),"actual release")
        require(z.read("source-identity.txt")==b"project=b742cbf584185e0eb76d54f70b13690b07c12a33\nkernel=c16cf8c8efab18142f931a9f703bf5281098691a\nbase=839fbb81db1098250bc4d43c22cd103a0c754487\n","actual producer source")
        dt=z.read("sm8475-motorola-oneli.dtb")
        summary=old.check_dt(dt)
        require(old.nodes(dt)["/soc@0/pinctrl@f100000"]["gpio-reserved-ranges"]==struct.pack(">4I",28,4,36,4),"exact reserved ranges")
        symvers={l.split()[1]:l.split()[2] for l in z.read("Module.symvers").decode().splitlines()}
        raw=sp.check_output(["zstd","-dc"],input=z.read("modules.tar.zst"),timeout=90)
    with checked_zip(verification,"45b0ec4305a873e4ff4c9091f7b09d4981ff4388c638aa55ca6d2f49b70055cb",130834) as z:
        require(z.read("resolved.release")== (p.RELEASE+"\n").encode() and z.read("config-delta.txt")==b"","unchanged config / release")
        require(z.read("reservations.txt").strip()==b"28 4 36 4","Boot reservation witness")
        for name,prefix in [("link.log",b"PASS linked backing"),("n1-link.log",b"PASS N1 reason backing"),("site-link.log",b"PASS CHOSEN site backing")]:
            require(prefix in z.read(name),"Boot linkage "+name)
    modules.mkdir()
    prefix="lib/modules/"+p.RELEASE+"/"
    result=[];allowed={"vmlinux"};defined=set()
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        require(len(t.getmembers())==len({m.name for m in t.getmembers()}),"module archive unique members")
        def read(name):
            m=t.getmember(prefix+name);require(m.isfile(),"regular archive member");return t.extractfile(m).read()
        dep=read("modules.dep")
        graph={k:v.split() for k,v in (l.split(":",1) for l in dep.decode().splitlines())}
        for i,rel in enumerate(old.FILES):
            name=Path(rel).name;b=read(rel)
            require(graph[rel]==old.DEPS[i],"exact module deps")
            p.check_module(name,b)
            dest=modules/name;dest.write_bytes(b)
            undef=set();defs=set()
            for l in sp.check_output(["readelf","-Ws",str(dest)],text=True,timeout=15).splitlines():
                a=l.split()
                if len(a)>=8 and a[0].endswith(":") and a[4]=="GLOBAL":
                    (undef if a[6]=="UND" else defs).add(a[7])
            require(len(undef)==(69,51,35)[i],"unchanged import count")
            for sym in undef:
                owner=symvers.get(sym);require(owner in allowed and (owner=="vmlinux" or sym in defined),"strong symbol closure")
            allowed.add(rel.removeprefix("kernel/").removesuffix(".ko"));defined.update(defs)
            result.append(dict(name=name,bytes=len(b),sha256=sha(b),dependencies=old.DEPS[i],strong_imports=len(undef)))
    report=dict(schema="oneli-tlmm-producer-audit-v1",release=p.RELEASE,kernel=p.KERNEL,producer=p.PRODUCER_ID,
        producer_sha256=p.FIXED["producer_sha256"],boot_handoff="3839a13bf77420234419401c4bd4dfc09090555d",
        verification=17033551064,verification_sha256="45b0ec4305a873e4ff4c9091f7b09d4981ff4388c638aa55ca6d2f49b70055cb",
        release_manifest=rows,modules=result,modules_dep_sha256=sha(dep),dt=summary,reservations=[28,4,36,4])
    write_json(modules.parent/"producer-audit.json",report)
    print("TLMM_PRODUCER_AUDIT "+json.dumps(report,sort_keys=True),flush=True)
    return report

def prior_evidence(path):
    with checked_zip(path,PRIOR_ZIP,396544) as z:
        old=z.read("init")
        require(sha(old)==PRIOR_INIT and sha(z.read("qualification-report.json"))==PRIOR_REPORT,"prior accepted binary/report")
        report=json.loads(z.read("qualification-report.json"))
        require(report["status"]=="PASS" and report["release"]==PRIOR_RELEASE and report["producer"]==16952163525,"prior qualification identity")
        for mode in ("host","sanitizer","arm64"):
            require(report["wrapped"]["modes"][mode]["cases"]==732,"prior full fixture coverage")
        return old

def normalize_binary(data):
    for new,old in [
        (p.RELEASE,PRIOR_RELEASE),
        ("c16cf8c8efab18142f931a9f703bf5281098691a","839fbb81db1098250bc4d43c22cd103a0c754487"),
        (p.MODULES["libcomposite.ko"][1],"b2a85c1a7319988b049a515942ed6f2435dd0f934634b1bdcb2b507576d1d47b"),
        (p.MODULES["u_serial.ko"][1],"c1d2347d748eeebd2cca31ecba760540b639cc73505703b8eb86aa8422e300da"),
        (p.MODULES["usb_f_acm.ko"][1],"b007a7f25a345a238cb0e631c6a5e95a6813b5ca1183c2c8dd5e7f00244bff16")]:
        require(len(new)==len(old),"identity width")
        data=data.replace(new.encode(),old.encode())
    return data

def qualify(tree,producer,verification,prior_zip,out):
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REPOSITORY")=="Drzet/razr2022_nuc" and
            os.getenv("GITHUB_REF")=="refs/heads/razr/userspace-tlmm-indicator" and
            out.is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve()),"hosted qualification scope")
    modules=out.parent/"modules"
    audit=producer_audit(producer,verification,modules,tree)
    old=prior_evidence(prior_zip)
    audit_sha=sha((modules.parent/"producer-audit.json").read_bytes())
    require(stat.S_ISDIR(out.parent.lstat().st_mode) and not out.parent.stat().st_mode&0o077 and
            not out.exists() and not out.is_symlink() and not out.is_relative_to(tree),
            "fresh private qualification directory outside source tree")
    clean_tree(tree)
    p.modules_from(modules)
    env=dict(os.environ,LC_ALL="C",PYTHONDONTWRITEBYTECODE="1")
    tools={name:capture(tree,[name,"--version"],env).decode() for name in (CC,NM,READELF,"cc","qemu-aarch64")}
    require(capture(tree,[CC,"-dumpmachine"],env).strip()==b"aarch64-linux-gnu" and
            sha(capture(tree,[CC,"-dumpspecs"],env))==SPECS,"accepted toolchain specs; do not override")
    out.mkdir(mode=0o700)
    # First validate the exact published disabled source and isolated fixtures.
    accepted=load(tree,"accepted_indicator_runner","tests/userspace/indicator-run.py")
    accepted.derive()
    # Only release-sensitive observer/JS admission checks; previous full suites reused.
    (out/"observer.log").write_bytes(sp.run(
        ["python3","-B","tests/userspace/indicator-private-observer-test.py",
         "ObserverTest.test_release_isolation"],cwd=tree,env=env,check=True,
        stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30).stdout)
    js=(tree/"docs/boot/evidence/indicator-private-matcher.mjs").read_text()
    anchor="  check(matches(sample()),"
    require(js.count(anchor)==1,"matcher test boundary")
    js=js[:js.index(anchor)]+'''  let t=new Trial("p","fb");
  check(t.begin(good),"new release admitted");
  t=new Trial("p","fb");
  check(!t.begin({...good,release:"'''+PRIOR_RELEASE+'''"}),"previous release rejected");
  return {release:RELEASE,assertions:count,result:"PASS"};
}
console.log(JSON.stringify(privateDescriptorReview()));
'''
    (out/"matcher.log").write_bytes(capture(tree,["node","-e",js],env))
    clean_tree(tree)
    git(tree,"apply","--check",PATCH)
    git(tree,"apply",PATCH)
    clean_tree(tree,True)
    (out/"private-spec.log").write_text("PASS exact disabled source derivation, enabled patch and all source pins; prior synthetic worker checks reused\n")
    wrapped=local_wrapped(tree,out,modules,env)
    result=compile_two(tree,out,env)
    normalized=normalize_binary((out/"build-a/init").read_bytes())
    require(normalized==old,"new PID1 differs beyond exact identity bytes")
    result["normalized_prior_sha256"]=sha(normalized)
    clean_tree(tree,True)
    (out/"contract.h").write_bytes((tree/CONTRACT).read_bytes())
    report=dict(schema="oneli-indicator-local-qualification-v1",status="PASS",
        release=p.RELEASE,kernel=p.KERNEL,producer=p.PRODUCER_ID,source_commit=SOURCE,
        qualification_handoff_commit=HANDOFF,observer_commit=SOURCE,
        contract_sha256=ENABLED_SHA,patch_sha256=PATCH_SHA,
        source_pins=PINS,tools=tools,compiler_specs_sha256=SPECS,release_header_sha256=HEADER,
        cflags=list(CFLAGS),ldflags=list(LDFLAGS),repeat_builds=2,output=result,wrapped=wrapped,
        public_fixture_usb_disabled=True,standalone_executed=False,runtime_validated=False,
        qualification_script_sha256=sha(Path(__file__).read_bytes()),
        execution_scope="ordinary-hosted-changed-inputs-only",producer_audit_sha256=audit_sha,
        prior_qualification=dict(run=49823511930,artifact=17012731971,report_sha256=PRIOR_REPORT,init_sha256=PRIOR_INIT,wrapped_cases_per_mode=732,modes=["host","sanitizer","arm64"]),
        changed_inputs_only=True,
        spec_log_sha256=sha((out/"private-spec.log").read_bytes()),
        observer_log_sha256=sha((out/"observer.log").read_bytes()),
        matcher_log_sha256=sha((out/"matcher.log").read_bytes()))
    rp=out/"qualification-report.json";write_json(rp,report)
    q=dict(p.FIXED,qualified_source_commit=SOURCE,qualification_handoff_commit=HANDOFF,
           observer_commit=SOURCE,contract_sha256=ENABLED_SHA,
           qualification_report_sha256=sha(rp.read_bytes()),init_bytes=result["bytes"],
           init_sha256=result["sha256"],descriptor_vid="0x1209",descriptor_pid="0x0001",
           descriptor_product=PRODUCT,descriptor_marker=MARKER)
    bp=out/"owner-binding.json";write_json(bp,q)
    # Exact producer/source/report/contract identity; Boot independently
    # reviews and binds the saved bytes using its new release-aware packer.
    require(set(q)==p.BIND_FIELDS and all(q[k]==v for k,v in p.FIXED.items()),"binding schema")
    require(q["init_sha256"]==sha((out/"build-a/init").read_bytes()) and
            q["contract_sha256"]==sha((out/"contract.h").read_bytes()) and
            q["qualification_report_sha256"]==sha(rp.read_bytes()),"candidate binding identity")
    print(json.dumps(dict(status="PASS_CI_QUALIFICATION_REVIEW_REQUIRED",release=p.RELEASE,
        init_bytes=result["bytes"],init_sha256=result["sha256"],binding_sha256=sha(bp.read_bytes()),
        qualification_report_sha256=sha(rp.read_bytes()),contract_sha256=ENABLED_SHA,
        wrapped_cases_per_mode=22,normalized_prior_sha256=result["normalized_prior_sha256"],physical_boot_validated=False),sort_keys=True))
if __name__=="__main__":
    os.umask(0o077)
    sys.dont_write_bytecode=True
    qualify(*(Path(x).resolve() for x in sys.argv[1:]))
