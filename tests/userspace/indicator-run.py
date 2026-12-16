#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Test exact separate bound indicator entry; never execute its real backend.
Only public fixture identity, disposable module bytes and text evidence.
"""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"tests/userspace"
spec=importlib.util.spec_from_file_location("descriptor",HERE/"descriptor-run.py")
prior=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
replace=prior.replace
sha=prior.sha
REL="7.3.0-rc6-uartdiag-gc16cf8c8efab"
MARKER="N1_INDICATOR_DESCRIPTOR_FIXTURE_V1"
DIR=ROOT/"userspace/n1-indicator"
PINS={
    "userspace/n1-descriptor/init.c":"f53ce31a0518ac8ce273f9c86c26058b1bb22db1f527ee4505a3cb776c157000",
    "userspace/n1-descriptor/contract.h":"bcb9e572e6aef23b74e5c8dac289a831612f505d8ce6806afa2d08432ba47651",
    "userspace/n1-descriptor/transport.h":"7184eaa6fa16cb7b7068d7cc5b20ace1acfd7dab3bbcbbbd773d9de58cca1e10",
    "userspace/n1-descriptor/digest.h":"6f8141a13e07b56a85891052fc0646f0ef0254ba6404d10a58b0628abd143e1c",
    "tests/userspace/descriptor-run.py":"a3743a36eb2f88a75029b7006f5268fef221ea558efb1a7a6cfb2b9dc8bf82df",
    "tests/userspace/descriptor-model.h":"f40b197e89dae8423800f08e3851c74e201cdc627390b88400d30b0dfccebce0",
    "tests/userspace/descriptor-test.c":"b0f11e73d571e81a97bf14b04dcfcff29581cbdf0567a1ec13f528e5af49e487",
}
def derive():
    prior.verify()
    for path,h in PINS.items():assert sha((ROOT/path).read_bytes())==h,path
    assert "#define INDICATOR_PRODUCER_BOUND 1\n" in (DIR/"milestone.h").read_text()
    assert (DIR/"kernel.release").read_bytes()==(REL+"\n").encode()
    assert "#define IND_TRIGGERS_ABSENT_PROVED 0\n" in (DIR/"linux.h").read_text()
    contract=(ROOT/"userspace/n1-descriptor/contract.h").read_text()
    for old,new in (
        ("Exact retained discard build; fixture identity is deliberately NOT approved",
         "Exact retained indicator build; fixture identity is deliberately NOT approved"),
        ("7.3.0-rc6-g781ee925acae",REL),
        ("ONELI_NATIVE_DESCRIPTOR_V1","ONELI_NATIVE_INDICATOR_FIXTURE_V1"),
        ("N1_DISCARD_DESCRIPTOR_FIXTURE_V1",MARKER),
        ("113ca7936b73e4afe69dd1a3864974e08b56c7c15b94d42df0b22eb0bdec3e49",
         "665b6bf89ac5a087b2cec5abf918a429accdf490c918e6ba98116a1e6a2b3d80"),
        ("44ec5c9258299f8be161857972444a68ab4a0dba78cc001d86e52afde6275756",
         "c36dd490233eee01a90c25ad7b263f769b8eae3ca19b0942a3e66d756bd8a0a8"),
        ("767bc0ce3c14af8cae6587f996f88e4c46c5cd92a0a6b1233bb09a8acfeabe10",
         "1feedd12761c66a8a7af0dab2f8df16cd21a352a73b1fd8cb6a8d5519ffba724")):
        contract=replace(contract,old,new)
    for before,after in ((",90744,",",90752,"),(",25480,",",25496,"),(",16512,",",16520,")):
        contract=replace(contract,before,after)
    assert (DIR/"contract.h").read_text()==contract
    assert "#define DESCRIPTOR_LAB_APPROVED 0\n" in contract
    entry=(ROOT/"userspace/n1-descriptor/init.c").read_text()
    parent=entry[entry.index("int main(void)"):]
    parent=replace(parent,"    if(getpid()!=1)return 2;",
        "    if(getpid()!=1)return 2;\n    if(strcmp(EXPECTED_RELEASE,DESCRIPTOR_RELEASE))resident_hold();")
    prefix=entry[:entry.index("int main(void)")]
    prefix=replace(prefix,'#include "transport.h"',
        '#include "milestone.h"\nstatic void indicator_bound(void);\n#include "transport.h"\n#include "linux.h"\n'
        'static const char indicator_marker[] __attribute__((used,retain))=INDICATOR_MARKER;')
    parent=replace(parent,"    descriptor_launch(identity,report,start,deadline);",
        "    indicator_prepare(identity,report,start,deadline);\n"
        "    descriptor_launch(identity,report,start,deadline);\n"
        "    indicator_start(start);")
    transport=(ROOT/"userspace/n1-descriptor/transport.h").read_text()
    transport=replace(transport,
        '        return n>0&&(size_t)n<sizeof(value)&&desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,value,(size_t)n);',
        '        bool good=n>0&&(size_t)n<sizeof(value)&&desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,value,(size_t)n);\n'
        '        if(good)indicator_bound();\n        return good;')
    transport=replace(transport,'#include "digest.h"','#include "../n1-descriptor/digest.h"')
    assert (DIR/"init.c").read_text()==prefix+parent
    transport=replace(transport,"module_bytes[3][90744]","module_bytes[3][90752]")
    assert (DIR/"transport.h").read_text()==transport
    # All original deadline/restart suffix bytes unchanged.
    anchor="    if(deadline<0||!until_ms(deadline))resident_hold();"
    assert parent[parent.index(anchor):]==entry[entry.index(anchor):]
    return parent,transport

def run(a):
    parent,transport=derive()
    text=(HERE/"n1_handset_test.c").read_text()
    text=replace(text,"int main(void)\n","int accepted_fixture_main(void)\n")
    text=replace(text,'!strcmp(name,"oneli_fdt_reason"))',
                      '!strcmp(name,"oneli_fdt_reason")||!strcmp(name,"oneli_fdt_site"))')
    profile=(ROOT/"userspace/n1-chosen-discard/profile.h").read_text()
    profile=replace(profile,'#include "../n1-calibration/core.h"',"#define CHOSEN_CONTROL 1")
    profile=replace(profile,"int main(void)","int unused_discard_main(void)")
    parent_fixture=replace(parent,"int main(void)","static int descriptor_parent(void)")
    for name in ("indicator_prepare","descriptor_launch","indicator_start"):
        parent_fixture=replace(parent_fixture,"    "+name+"(","    mock_"+("launch" if name=="descriptor_launch" else name)+"(")
    # Derived real transport is compiled, never executed. Forward declaration
    # implements the exact post-readback hook; no shared transport edits.
    transport_fixture=replace(transport,'#include "../n1-descriptor/digest.h"','#include "../../userspace/n1-descriptor/digest.h"')
    model=(HERE/"descriptor-model.h").read_text()
    model=replace(model,"case CHECK_BIND:assert(m->bound);m->success=true;break;",
        "case CHECK_BIND:assert(m->bound);m->success=true;fixture_bind_success(m->now);break;")
    tests=(HERE/"descriptor-test.c").read_text()
    tests=replace(tests,"    handset_reset();model=","    ind_fixture_reset();handset_reset();model=")
    tests=replace(tests,"int main(void)\n","int accepted_descriptor_fixture_main(void)\n")
    text+="\n"+profile+'\n#include "../../userspace/n1-indicator/contract.h"\n'
    text+="static void indicator_bound(void);\n"+transport_fixture
    text+='\n#include "../../userspace/n1-indicator/linux.h"\nstatic void fixture_bind_success(int64_t);\n'
    text+=model+"\n"+(HERE/"indicator-model.h").read_text()+"\n"+parent_fixture+"\n"+tests
    text+="\n"+(HERE/"indicator-test.h").read_text()+r'''
int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,DESCRIPTOR_RELEASE));
    hash_checks();gate_tests();faults();indicator_tests();
    printf("INDICATOR_FIXTURE_PASS cases=%u\n",cases);
    return 0;
}
'''
    src=(HERE/"n1_handset_host.py").read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,prior.base.OLD,REL)
    src=replace(src,'__read_chk __poll_chk").split()', '__read_chk __poll_chk mmap").split()')
    src=replace(src,'generated.write_text(src+"\\n"+(HERE/"n1_handset_test.c").read_text())',
        '''src=replace(src,"int __wrap_reboot(int cmd)\\n{",
          "static void descriptor_model_tick(int64_t);\\nstatic void indicator_model_tick(void);\\nint __wrap_reboot(int cmd)\\n{\\n    descriptor_model_tick(tick);indicator_model_tick();")
        src=replace(src,"int __wrap_pause(void){longjmp(finish,2);}",
                         "int __wrap_pause(void){descriptor_model_tick(tick);indicator_model_tick();longjmp(finish,2);}")
        src=replace(src,"pid_t __wrap_fork(void){if(fork_fail){errno=EAGAIN;return -1;}if(fake_ipc)return 12345;pid_t p=__real_fork();if(p>0)real_child=p;return p;}",
          "static volatile unsigned indicator_fork_calls;\\npid_t __wrap_fork(void){assert(fake_ipc);++indicator_fork_calls;if(fork_fail){errno=EAGAIN;return -1;}return 12345;}")
        generated.write_text(src+"\\n"+FIXTURE_TEXT)''')
    src=replace(src,'        env=dict(os.environ)',
        '        flags+=["-fstack-protector-strong"]\n        if STATIC: flags+=["-static","-no-pie"]\n        env=dict(os.environ)')
    src=replace(src,'subprocess.run(["cc",*flags,','subprocess.run([CC,*flags,')
    src=replace(src,'        subprocess.run([str(exe)],env=env,check=True,timeout=45)',
        '        subprocess.run([*RUNNER,str(exe)],env=env,check=True,timeout=90)')
    ns={"__file__":str(HERE/"n1_handset_host.py"),"__name__":"indicator_fixture",
        "FIXTURE_TEXT":text,"CC":a.cc,"STATIC":a.static,"RUNNER":a.runner}
    (a.evidence/("fixture-arm64.json" if a.static else "fixture-host.json")).write_text(
        json.dumps(dict(fixture_sha256=sha(text.encode()),runner_sha256=sha(src.encode()),
           derived_parent_sha256=sha(parent.encode()),derived_transport_sha256=sha(transport.encode()),
           source_pins=PINS,release=REL,scope="exact bound producer; simulated LED/USB workers, fixture USB disabled",
           real_backend="compiled never invoked",third_marker="omitted"),
           indent=2,sort_keys=True)+"\n")
    exec(compile(src,ns["__file__"],"exec"),ns);ns["run"](a.sanitizer)

def inspect(a):
    derive()
    path=HERE/"calibration-n1-verify.py"
    src=path.read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,'RELEASE = "'+prior.base.OLD+'"','RELEASE = "'+REL+'"')
    src=replace(src,'path = "userspace/n1-calibration/control%d.c" % seconds',
        'path = "userspace/n1-indicator/init.c"')
    src=replace(src,'unused_round42_main|handset_main|n1_host_slot|n1_deadline',
        'unused_round42_main|handset_main|n1_host_slot|unused_discard_main')
    src=replace(src,'        require(binary.count(MARKERS[seconds])==1 and\n                MARKERS[379 if seconds==41 else 41] not in binary, "control marker ambiguous")',
        '''        require(binary.count(b"N1_INDICATOR_DESCRIPTOR_FIXTURE_V1\\0")==1,"fixture marker")
        require(binary.count(b"N1_NATIVE_INDICATOR_026DC943_V1\\0")==1,"indicator marker")
        require(all(x+b"\\0" in binary for x in (b"oneli_fdt_site",b"ONELI_NATIVE_INDICATOR_FIXTURE_V1\\n",
            b"libcomposite.ko",b"u_serial.ko",b"usb_f_acm.ko",b"flash_strobe",b"flash_fault",
            b"max_flash_brightness",b"max_flash_timeout",b"flash_brightness",b"flash_timeout",b"50000\\n")),
            "backend marker missing")
        require(not any(x in binary for x in MARKERS.values()),"legacy marker")
        require(not any(x in binary for x in (b"/dev/ttyGS",b"/bin/sh",b"RAZR_USB_ACM_UNAUTHENTICATED",
            b"7.3.0-rc6-g781ee925acae",b"N1_DISCARD_DESCRIPTOR_FIXTURE_V1",b"N1_NATIVE_INDICATOR_PENDING_V1")),
            "forbidden data path or release")
        require(re.search(r" [Tt] descriptor_helper$",defined,re.M),"USB backend discarded")
        require(re.search(r" [Tt] indicator_worker$",defined,re.M),"LED backend discarded")
        require(not re.search(r" [TtWw] (?:_*(?:popen|posix_spawn|posix_spawnp|spawni|execve|execvpe|execv|execvp|execl|execlp|execle)(?:64|\\.[^\\s]+)?|_IO_(?:new_|old_)?proc_open)$",defined,re.M),
                "forbidden shell/process-launch implementation retained")''')
    src=replace(src,'"marker":MARKERS[seconds][:-1].decode(),','"marker":"N1_INDICATOR_DESCRIPTOR_FIXTURE_V1",')
    ns={"__file__":str(path),"__name__":"indicator_inspect"}
    exec(compile(src,str(path),"exec"),ns)
    # Previously reviewed descriptor imports + exact namespace, mailbox
    # and node identity calls. No generic syscall extension, no network I/O.
    ns["ALLOWED"]|=set("mkdir rmdir symlink unlink umount2 realpath snprintf syscall strncmp __realpath_chk __snprintf_chk mmap unshare lstat fstatat".split())
    ns["REQUIRED"]|={"mmap","unshare","lstat","fstatat"}
    first=ns["build"](a,0,a.evidence);second=ns["build"](a,0,None)
    assert first==second
    tools=dict(cc=ns["capture"]([a.cc,"--version"]),nm=ns["capture"]([a.nm,"--version"]),
               readelf=ns["capture"]([a.readelf,"--version"]),
               specs_sha256=sha(ns["capture"]([a.cc,"-dumpspecs"]).encode()),
               target=ns["capture"]([a.cc,"-dumpmachine"]).strip())
    (a.evidence/"indicator-manifest.json").write_text(json.dumps(dict(release=REL,fixture_usb_identity_disabled=True,
        indicator_producer_bound=True,source_revision=ns["capture"](["git","rev-parse","HEAD"]).strip(),
        output=first,toolchain=tools,source_pins=PINS,repeat_builds=2,
        scope="compile-only bound LED candidate; USB fixture disabled; output deleted"),indent=2,sort_keys=True)+"\n")
    print("PASS bound standalone static inspection, USB fixture disabled, repeat bytes=%d sha256=%s imports=%d"%
          (first["bytes"],first["sha256"],len(first["imports"])))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--sanitizer",action="store_true")
    p.add_argument("--static",action="store_true")
    p.add_argument("--cc",default="cc")
    p.add_argument("--runner",nargs="*",default=[])
    p.add_argument("--inspect",action="store_true")
    p.add_argument("--nm",default="aarch64-linux-gnu-nm")
    p.add_argument("--readelf",default="aarch64-linux-gnu-readelf")
    a=p.parse_args();a.evidence=a.evidence.resolve();a.evidence.mkdir(parents=True,exist_ok=True)
    if a.sanitizer and(a.static or a.runner):p.error("host sanitizer only")
    if a.inspect:inspect(a)
    else:run(a)
