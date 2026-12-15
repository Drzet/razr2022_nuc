#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compile disposable wrapped fixture, inspect (never run) separate entry."""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"tests/userspace"
spec=importlib.util.spec_from_file_location("discard",HERE/"discard-profile-run.py")
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
base=prior.base
sha=base.sha
replace=base.replace
PINS={
    "userspace/n1-chosen-discard/profile.h":"aca433077050436655a1a87422a2f9a494361ebc7c3396c8073906e1f4ec426e",
    "userspace/n1-chosen-discard/control41.c":"adb3183a1f3f761f4a07ba0c9d92db33be8dff63008302c46bbb89ca95d4c71d",
    "userspace/n1-chosen-discard/kernel.release":"9197f92c5f9d8cffbbe6fdcd2ee043c163160f2e1edf17bd1be0ddccbbd0eb65",
    "tests/userspace/discard-profile-run.py":"1adf8576e5ffb2e0763eccc06e096415f882bfc33022535fa04d717cc7020bdd",
}
def verify():
    prior.verify()
    for path,h in PINS.items():assert sha((ROOT/path).read_bytes())==h,path
    entry=(ROOT/"userspace/n1-descriptor/init.c").read_text()
    old=(ROOT/"userspace/n1-chosen-discard/profile.h").read_text()
    assert entry[entry.index("int main(void)"):] == replace(old[old.index("int main(void)"):],
        "    if(deadline<0||!until_ms(deadline))resident_hold();",
        "    descriptor_launch(identity,report,start,deadline);\n    if(deadline<0||!until_ms(deadline))resident_hold();")
    assert "#define DESCRIPTOR_LAB_APPROVED 0\n" in (ROOT/"userspace/n1-descriptor/contract.h").read_text()
def fixture(a):
    text=(HERE/"n1_handset_test.c").read_text()
    text=replace(text,"int main(void)\n","int accepted_fixture_main(void)\n")
    text=replace(text,'!strcmp(name,"oneli_fdt_reason"))',
                      '!strcmp(name,"oneli_fdt_reason")||!strcmp(name,"oneli_fdt_site"))')
    profile=(ROOT/"userspace/n1-chosen-discard/profile.h").read_text()
    profile=replace(profile,'#include "../n1-calibration/core.h"',"#define CHOSEN_CONTROL 1")
    profile=replace(profile,"int main(void)","int unused_discard_main(void)")
    entry=(ROOT/"userspace/n1-descriptor/init.c").read_text()
    main=entry[entry.index("int main(void)"):]
    main=replace(main,"int main(void)","static int descriptor_parent(void)")
    main=replace(main,"    descriptor_launch(identity,report,start,deadline);",
                       "    mock_launch(identity,report,start,deadline);")
    text+="\n"+profile+'\n#include "../../userspace/n1-descriptor/contract.h"\n#include "../../userspace/n1-descriptor/transport.h"\n'
    text+=(HERE/"descriptor-model.h").read_text()+"\n"+main+"\n"+(HERE/"descriptor-test.c").read_text()
    src=(HERE/"n1_handset_host.py").read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,base.OLD,prior.RELEASE)
    src=replace(src,'generated.write_text(src+"\\n"+(HERE/"n1_handset_test.c").read_text())',
        '''src=replace(src,"int __wrap_reboot(int cmd)\\n{",
          "static void descriptor_model_tick(int64_t);\\nint __wrap_reboot(int cmd)\\n{\\n    descriptor_model_tick(tick);")
        src=replace(src,"int __wrap_pause(void){longjmp(finish,2);}",
                         "int __wrap_pause(void){descriptor_model_tick(tick);longjmp(finish,2);}")
        generated.write_text(src+"\\n"+FIXTURE_TEXT)''')
    src=replace(src,'        env=dict(os.environ)',
        '        flags+=["-fstack-protector-strong"]\n        if STATIC: flags+=["-static","-no-pie"]\n        env=dict(os.environ)')
    src=replace(src,'subprocess.run(["cc",*flags,','subprocess.run([CC,*flags,')
    src=replace(src,'        subprocess.run([str(exe)],env=env,check=True,timeout=45)',
        '        subprocess.run([*RUNNER,str(exe)],env=env,check=True,timeout=90)')
    ns={"__file__":str(HERE/"n1_handset_host.py"),"__name__":"descriptor_fixture",
        "FIXTURE_TEXT":text,"CC":a.cc,"STATIC":a.static,"RUNNER":a.runner}
    (a.evidence/("fixture-arm64.json" if a.static else "fixture-host.json")).write_text(
        json.dumps(dict(fixture_sha256=sha(text.encode()),runner_sha256=sha(src.encode()),
           release=prior.RELEASE,source_pins=PINS,scope="simulated transport; actual backend not invoked"),
           indent=2,sort_keys=True)+"\n")
    exec(compile(src,ns["__file__"],"exec"),ns);ns["run"](a.sanitizer)
def inspect(a):
    path=HERE/"calibration-n1-verify.py"
    src=path.read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,'RELEASE = "'+base.OLD+'"','RELEASE = "'+prior.RELEASE+'"')
    src=replace(src,'path = "userspace/n1-calibration/control%d.c" % seconds',
        'path = "userspace/n1-descriptor/init.c"')
    src=replace(src,'unused_round42_main|handset_main|n1_host_slot|n1_deadline',
        'unused_round42_main|handset_main|n1_host_slot|unused_discard_main')
    src=replace(src,'        require(binary.count(MARKERS[seconds])==1 and\n                MARKERS[379 if seconds==41 else 41] not in binary, "control marker ambiguous")',
        '''        require(binary.count(b"N1_DISCARD_DESCRIPTOR_FIXTURE_V1\\0")==1,"fixture marker")
        require(all(x+b"\\0" in binary for x in (b"oneli_fdt_site",b"ONELI_NATIVE_DESCRIPTOR_V1\\n",
            b"libcomposite.ko",b"u_serial.ko",b"usb_f_acm.ko")), "backend marker missing")
        require(not any(x in binary for x in MARKERS.values()),"legacy marker")
        require(not any(x in binary for x in (b"/dev/ttyGS",b"/bin/sh",b"RAZR_USB_ACM_UNAUTHENTICATED")), "forbidden data path")
        require(re.search(r" [Tt] descriptor_helper$",defined,re.M),"backend discarded")''')
    src=replace(src,'"marker":MARKERS[seconds][:-1].decode(),','"marker":"N1_DISCARD_DESCRIPTOR_FIXTURE_V1",')
    ns={"__file__":str(path),"__name__":"descriptor_inspect"}
    exec(compile(src,str(path),"exec"),ns)
    # Explicit new backend-only imports, no exec, socket, ioctl or network.
    extra=set("mkdir rmdir symlink unlink umount2 realpath snprintf syscall strncmp __realpath_chk __snprintf_chk".split())
    ns["ALLOWED"]|=extra
    first=ns["build"](a,0,a.evidence);second=ns["build"](a,0,None)
    assert first==second
    tools=dict(cc=ns["capture"]([a.cc,"--version"]),nm=ns["capture"]([a.nm,"--version"]),
               readelf=ns["capture"]([a.readelf,"--version"]),
               specs_sha256=sha(ns["capture"]([a.cc,"-dumpspecs"]).encode()),
               target=ns["capture"]([a.cc,"-dumpmachine"]).strip())
    (a.evidence/"descriptor-manifest.json").write_text(json.dumps(dict(release=prior.RELEASE,
        fixture_identity_only=True,source_revision=ns["capture"](["git","rev-parse","HEAD"]).strip(),
        output=first,toolchain=tools,source_pins=PINS,repeat_builds=2,
        scope="disabled fixture identity; compiled not executed; output deleted"),indent=2,sort_keys=True)+"\n")
    print("PASS standalone static inspection, fixture identity disabled, repeat bytes=%d sha256=%s imports=%d"%
          (first["bytes"],first["sha256"],len(first["imports"])))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("fixture","inspect"))
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--sanitizer",action="store_true")
    p.add_argument("--static",action="store_true")
    p.add_argument("--cc",default="cc")
    p.add_argument("--nm",default="aarch64-linux-gnu-nm")
    p.add_argument("--readelf",default="aarch64-linux-gnu-readelf")
    p.add_argument("--runner",nargs="*",default=[])
    a=p.parse_args();a.evidence=a.evidence.resolve();a.evidence.mkdir(parents=True,exist_ok=True)
    if a.sanitizer and(a.static or a.runner):p.error("host sanitizer only")
    verify()
    if a.mode=="fixture":fixture(a)
    else:inspect(a)
