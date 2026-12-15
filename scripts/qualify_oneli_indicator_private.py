#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Private combined indicator qualification. Direct CLI remains local-only.
Hosted execution is authorized only via the encrypted-artifact wrapper.

Use an exact fresh Userspace 5 worktree, public producer-audited modules,
and the accepted cross compiler. No real USB, handset, mount or standalone
PID1 execution. Full enabled wrapped fixture runs only with fake workers.
The result is a candidate owner binding, not approval for packing or boot.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess as sp
import sys
from types import SimpleNamespace

import package_oneli_rng512_combined as p

SOURCE="62461a2ed65266d29a0f31d1f71c12005b4d7f1d"
HANDOFF="221d490c950583e3a12e35daad3ca19da0da0feb"
PRODUCT="ONELI_NATIVE_PRIVATE_026dc943_V1"
MARKER="N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1"
CONTRACT="userspace/n1-indicator/contract.h"
PATCH="docs/boot/evidence/indicator-private-enable.patch"
DISABLED_SHA="6734fb146c86c442f209ab59b8151c0a2a0119b2e00b5a6b2a1a437e22013f6d"
ENABLED_SHA="19e3126c14e3c1c0fc67fc42718f5ccb859913350211d4d771efd812a281a118"
PATCH_SHA="c2b48b932273e56c790e298308a38778d7a489d324ccb5cde5b9f221e27d0461"
SPECS="6d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8"
HEADER="547e5e586d25b85681e00ff0c2eba1c8c30493120172b98e6fc7ac106d1d39f4"
PINS={
    CONTRACT:DISABLED_SHA,
    "userspace/n1-indicator/init.c":"8c3506c1106228cd5bfbdd5d3046e98708a30a89733c9fdf720acd41269cd49c",
    "userspace/n1-indicator/kernel.release":"36325ed7912c74d8b0a4f13bdf37c6e4cd06627e8545894ca264a2f15ec58ad8",
    "userspace/n1-indicator/linux.h":"e427b831d9df3ed8e71637388f75318a8a2244be6afbc0dd53512016a115cdc8",
    "userspace/n1-indicator/milestone.h":"c3004178a15fe470239e5854b6df3d1ad06df4f0ea8c4019b0eb93a74b61f13a",
    "userspace/n1-indicator/transport.h":"cf2322040b4b90046626a57780460f223b977f07da5ce229cc8b99e2b65b832e",
    PATCH:PATCH_SHA,
    "tests/userspace/indicator-test.h":"6af99d8e0cbbaed1587901702e59066a3dbb1e53e9b5769f621ad80135202f10",
    "tests/userspace/indicator-private-spec-test.py":"4cb11cf5d433df716ee62a36c6e0a11b96aad77c06b6b7eb5587d9121a9d2f72",
    "tests/userspace/indicator-audit.py":"7b3595cb496046bd42097cc72679fd38d65ae62475f5a5ef89c31f631ba1ca0e",
    "tests/userspace/indicator-run.py":"689b73dab77b5576e03d7d1d698e89c849694a538f8fb5af5824868936cccc08",
    "tools/oneli-indicator-private-observer.py":"fe8422d73df742ae0d243676f201770b2f0a5655a8d69268f04266220f5764d1",
    "docs/boot/evidence/indicator-private-matcher.mjs":"98dc0de8a3c7e63cab57ed9e4fef53ade275b56349770c34041590808759558d",
    "tests/userspace/indicator-private-observer-test.py":"3e8444ae89e9521afbbeeab09f6ce550875682bc3e6e95b185a9ff08877ff476",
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
    files[path]=s
    path="tests/userspace/descriptor-test.c"
    s=(tree/path).read_text()
    s=replace_once(s,"assert(DESCRIPTOR_LAB_APPROVED==0);","assert(DESCRIPTOR_LAB_APPROVED==1);")
    s=replace_once(s,"descriptor_launch(SELECTED,SELECTED,1000,42000);assert(!model.launches&&real_child==-1);",
        "descriptor_launch(SELECTED,SELECTED,1000,42000);assert(!model.launches&&real_child==-1&&indicator_fork_calls==1);")
    s=replace_once(s,'pass("fixture-identity-production-disabled");','pass("private-identity-one-fake-fork");')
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
        for mode,args in (("host",[]),("sanitizer",["--sanitizer"]),
                         ("arm64",["--cc",CC,"--static","--runner","qemu-aarch64"])):
            dest=out/("wrapped-"+mode);dest.mkdir(mode=0o700)
            cmd=["python3","-B","tests/userspace/indicator-run.py","--evidence",str(dest),*args]
            log=capture(tree,cmd,dict(env,DESCRIPTOR_TEST_MODULES=str(modules)),timeout=240)
            (dest/"run.log").write_bytes(log)
            labels=[x for x in log.splitlines() if x.startswith(b"PASS ")]
            require(len(labels)==len(set(labels))==732 and
                    b"INDICATOR_FIXTURE_PASS cases=732" in log.splitlines() and
                    b"PASS private-identity-one-fake-fork" in labels,"enabled wrapped case coverage")
            logs.append(log)
            evidence[mode]={"cases":732,"log_sha256":sha(log)}
        require(logs[0]==logs[1]==logs[2],"enabled wrapped log equality")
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
    require(b"7.3.0-rc6-g026dc9430077" not in binary and len(imports)==49,"old release or changed import count")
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
def qualify(tree,modules,out,*,encrypted_ci=False):
    if encrypted_ci:
        require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REPOSITORY")=="Drzet/razr2022_nuc" and
                os.getenv("GITHUB_REF")=="refs/heads/razr/userspace-rng512-indicator" and
                out.is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve()),"encrypted hosted qualification scope")
    else:
        require(not (os.getenv("CI") or os.getenv("GITHUB_ACTIONS")),"private local build prohibited in CI")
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
    for name,cmd in (
        ("private-spec",["python3","-B","tests/userspace/indicator-private-spec-test.py"]),
        ("observer",["python3","-B","tests/userspace/indicator-private-observer-test.py"]),
        ("matcher",["node","docs/boot/evidence/indicator-private-matcher.mjs"])):
        (out/(name+".log")).write_bytes(capture(tree,cmd,env))
    clean_tree(tree)
    git(tree,"apply","--check",PATCH)
    git(tree,"apply",PATCH)
    clean_tree(tree,True)
    wrapped=local_wrapped(tree,out,modules,env)
    result=compile_two(tree,out,env)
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
        execution_scope="encrypted-hosted" if encrypted_ci else "owner-local",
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
    # Consistency gate only: owner/Sol approval is still a separate action.
    require(p.validate_binding(bp.read_bytes(),sha(bp.read_bytes()),
            (out/"contract.h").read_bytes(),rp.read_bytes())==q,"candidate binding consistency")
    print(json.dumps(dict(status="PASS_CI_QUALIFICATION_REVIEW_REQUIRED" if encrypted_ci else "PASS_LOCAL_QUALIFICATION_REVIEW_REQUIRED",
        init_bytes=result["bytes"],init_sha256=result["sha256"],binding_sha256=sha(bp.read_bytes()),
        wrapped_cases_per_mode=732,physical_boot_validated=False),sort_keys=True))
def main():
    os.umask(0o077);sys.dont_write_bytecode=True
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--source",type=Path,required=True)
    a.add_argument("--modules",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True)
    a.add_argument("--local-private-build",action="store_true",required=True)
    args=a.parse_args()
    try:
        qualify(args.source.resolve(),args.modules.resolve(),args.out.absolute())
    except (Exception,AssertionError) as e:
        # No private paths, commands, source or bytes in stdout.
        print("HOLD: local qualification failed; preserve private diagnostics, do not pack.",file=sys.stderr)
        return 1
    return 0
if __name__=="__main__":sys.exit(main())
