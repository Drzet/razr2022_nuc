#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Disposable wrapped control + deterministic witness lifecycle model only."""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"tests/userspace"
spec=importlib.util.spec_from_file_location("discard",HERE/"discard-profile-run.py")
prior=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
base=prior.base
sha=base.sha
replace=base.replace

PINS={
    "userspace/n1-chosen-discard/profile.h":"aca433077050436655a1a87422a2f9a494361ebc7c3396c8073906e1f4ec426e",
    "userspace/n1-chosen-discard/control41.c":"adb3183a1f3f761f4a07ba0c9d92db33be8dff63008302c46bbb89ca95d4c71d",
    "userspace/n1-chosen-discard/kernel.release":"9197f92c5f9d8cffbbe6fdcd2ee043c163160f2e1edf17bd1be0ddccbbd0eb65",
    "tests/userspace/discard-profile-run.py":"1adf8576e5ffb2e0763eccc06e096415f882bfc33022535fa04d717cc7020bdd",
}

def run(a):
    prior.verify()
    for path,digest in PINS.items():
        if sha((ROOT/path).read_bytes())!=digest:
            raise ValueError("accepted input changed: "+path)
    text=(HERE/"n1_handset_test.c").read_text()
    text=replace(text,"int main(void)\n","int accepted_fixture_main(void)\n")
    text=replace(text,'!strcmp(name,"oneli_fdt_reason"))',
                      '!strcmp(name,"oneli_fdt_reason")||!strcmp(name,"oneli_fdt_site"))')
    profile=(ROOT/"userspace/n1-chosen-discard/profile.h").read_text()
    profile=replace(profile,'#include "../n1-calibration/core.h"',"#define CHOSEN_CONTROL 1")
    profile=replace(profile,"int main(void)","static int witness_parent(void)")
    profile=replace(profile,"    if(deadline<0||!until_ms(deadline))resident_hold();",
        "    mock_launch(identity,report,start,deadline);\n    if(deadline<0||!until_ms(deadline))resident_hold();")
    text+="\n"+(HERE/"usb-witness-model.h").read_text()+"\n"+profile+"\n"+(HERE/"usb-witness-test.c").read_text()
    src=(HERE/"n1_handset_host.py").read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,base.OLD,prior.RELEASE)
    src=replace(src,'generated.write_text(src+"\\n"+(HERE/"n1_handset_test.c").read_text())',
        '''src=replace(src,"int __wrap_reboot(int cmd)\\n{",
          "static void witness_tick(int64_t);\\nstatic int64_t return_latency_ms;\\nint __wrap_reboot(int cmd)\\n{\\n    witness_tick(tick);")
        src=replace(src,"errno=EPERM;return -1;\\n}", "tick+=return_latency_ms;errno=EPERM;return -1;\\n}")
        src=replace(src,"int __wrap_pause(void){longjmp(finish,2);}",
                         "int __wrap_pause(void){witness_tick(tick);longjmp(finish,2);}")
        generated.write_text(src+"\\n"+FIXTURE_TEXT)''')
    src=replace(src,'        env=dict(os.environ)',
                         '        flags+=["-fstack-protector-strong"]\n        if STATIC: flags+=["-static","-no-pie"]\n        env=dict(os.environ)')
    src=replace(src,'subprocess.run(["cc",*flags,','subprocess.run([CC,*flags,')
    src=replace(src,'        subprocess.run([str(exe)],env=env,check=True,timeout=45)',
                         '        subprocess.run([*RUNNER,str(exe)],env=env,check=True,timeout=90)')
    ns={"__file__":str(HERE/"n1_handset_host.py"),"__name__":"witness_fixture",
        "FIXTURE_TEXT":text,"CC":a.cc,"STATIC":a.static,"RUNNER":a.runner}
    (a.evidence/("fixture-arm64.json" if a.static else "fixture-host.json")).write_text(
        json.dumps(dict(fixture_sha256=sha(text.encode()),runner_sha256=sha(src.encode()),
           release=prior.RELEASE,source_pins=PINS,scope="mock only; no helper process or transport"),
           indent=2,sort_keys=True)+"\n")
    exec(compile(src,ns["__file__"],"exec"),ns)
    ns["run"](a.sanitizer)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--sanitizer",action="store_true")
    p.add_argument("--static",action="store_true")
    p.add_argument("--cc",default="cc")
    p.add_argument("--runner",nargs="*",default=[])
    a=p.parse_args()
    a.evidence=a.evidence.resolve();a.evidence.mkdir(parents=True,exist_ok=True)
    if a.sanitizer and (a.static or a.runner):p.error("host sanitizer only")
    run(a)
