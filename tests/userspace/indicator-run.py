#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Derive the indicator integration in memory for wrapped tests only.

No production generation, module bytes, device operation, or producer
acceptance. Exact new release/DTB/config/module binding remains pending.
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
    assert "#define INDICATOR_PRODUCER_BOUND 0\n" in (ROOT/"userspace/n1-indicator/milestone.h").read_text()
    entry=(ROOT/"userspace/n1-descriptor/init.c").read_text()
    parent=entry[entry.index("int main(void)"):]
    parent=replace(parent,"    descriptor_launch(identity,report,start,deadline);",
        "    indicator_prepare(identity,report,start,deadline);\n"
        "    descriptor_launch(identity,report,start,deadline);\n"
        "    indicator_start(start);")
    transport=(ROOT/"userspace/n1-descriptor/transport.h").read_text()
    transport=replace(transport,
        '        return n>0&&(size_t)n<sizeof(value)&&desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,value,(size_t)n);',
        '        bool good=n>0&&(size_t)n<sizeof(value)&&desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,value,(size_t)n);\n'
        '        if(good)indicator_bound();\n        return good;')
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
    transport_fixture=replace(transport,'#include "digest.h"','#include "../../userspace/n1-descriptor/digest.h"')
    model=(HERE/"descriptor-model.h").read_text()
    model=replace(model,"case CHECK_BIND:assert(m->bound);m->success=true;break;",
        "case CHECK_BIND:assert(m->bound);m->success=true;fixture_bind_success(m->now);break;")
    tests=(HERE/"descriptor-test.c").read_text()
    tests=replace(tests,"    handset_reset();model=","    ind_fixture_reset();handset_reset();model=")
    tests=replace(tests,"int main(void)\n","int accepted_descriptor_fixture_main(void)\n")
    text+="\n"+profile+'\n#include "../../userspace/n1-descriptor/contract.h"\n'
    text+="static void indicator_bound(void);\n"+transport_fixture
    text+='\n#include "../../userspace/n1-indicator/linux.h"\nstatic void fixture_bind_success(int64_t);\n'
    text+=model+"\n"+(HERE/"indicator-model.h").read_text()+"\n"+parent_fixture+"\n"+tests
    text+="\n"+(HERE/"indicator-test.h").read_text()+r'''
int main(void)
{
    assert(!strcmp(EXPECTED_RELEASE,DESCRIPTOR_RELEASE));
    gate_tests();faults();indicator_tests();
    printf("INDICATOR_FIXTURE_PASS cases=%u\n",cases);
    return 0;
}
'''
    src=(HERE/"n1_handset_host.py").read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,prior.base.OLD,prior.prior.RELEASE)
    src=replace(src,'generated.write_text(src+"\\n"+(HERE/"n1_handset_test.c").read_text())',
        '''src=replace(src,"int __wrap_reboot(int cmd)\\\\n{",
          "static void descriptor_model_tick(int64_t);\\\\nstatic void indicator_model_tick(void);\\\\nint __wrap_reboot(int cmd)\\\\n{\\\\n    descriptor_model_tick(tick);indicator_model_tick();")
        src=replace(src,"int __wrap_pause(void){longjmp(finish,2);}",
                         "int __wrap_pause(void){descriptor_model_tick(tick);indicator_model_tick();longjmp(finish,2);}")
        generated.write_text(src+"\\\\n"+FIXTURE_TEXT)''')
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
           source_pins=PINS,scope="old release fixture mechanics only; indicator producer unbound",
           real_backend="compiled never invoked",third_marker="omitted"),
           indent=2,sort_keys=True)+"\n")
    exec(compile(src,ns["__file__"],"exec"),ns);ns["run"](a.sanitizer)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--sanitizer",action="store_true")
    p.add_argument("--static",action="store_true")
    p.add_argument("--cc",default="cc")
    p.add_argument("--runner",nargs="*",default=[])
    a=p.parse_args();a.evidence=a.evidence.resolve();a.evidence.mkdir(parents=True,exist_ok=True)
    if a.sanitizer and(a.static or a.runner):p.error("host sanitizer only")
    run(a)
