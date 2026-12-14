#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Status profile tests and repeat static inspection. Text evidence only."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"tests/userspace"

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

base=load("accepted_binding",HERE/"loader-release-binding.py")
decoder=load("status_decoder",HERE/"status-profile-decode.py")

def verify():
    base.verify_pins()
    base.check(base.sha((HERE/"loader-release-binding.py").read_bytes())==
        "705d74b0f1e751cc4d39aba3ca88b7d62d1f8b8bbbc6492da8837db5adf45099",
        "prior binding verifier changed")
    base.check(base.NEW==decoder.RELEASE,"release disagreement")

def audit(a):
    base.audit_replay(a.archive,a.evidence/"legacy-producer-audit.json")
    doc=json.loads((a.evidence/"legacy-producer-audit.json").read_text())
    for row in doc["records"]:
        s,v,r=row["status"],row["valid"],row["reason"]
        expected={"identity":6,"bad-ddr":11,"active-offline":11,
                  "bad-chosen":8,"bad-type":7,"selected":1}[row["case"]]
        slot=1 if s==1 else s+2 if v else s
        assert slot==expected and decoder.SLOTS[slot][:2]==(s,v)
        row["legacy_slot"]=row.pop("slot")
        row["legacy_diagnostic_seconds"]=row.pop("diagnostic_seconds")
        row.update(status_slot=slot,status_delay_ms=decoder.delay_ms(slot))
    (a.evidence/"status-producer-audit.json").write_text(json.dumps(doc,indent=2)+"\n")
    decoder.self_test()
    (a.evidence/"status-slot-table.json").write_text(json.dumps(
        {"profile":decoder.PROFILE,"release":decoder.RELEASE,"slots":decoder.table()},
        indent=2)+"\n")

def fixture(a):
    text=(HERE/"n1_handset_test.c").read_text()
    text=base.replace(text,"int main(void)\n","int accepted_fixture_main(void)\n")
    text=base.replace(text,"static void run_main(const char *label,int want_terminal,int count,int first,int second)",
        '''#define N1_CALIBRATION_CORE_H
#define main status_profile_entry
#include "../../userspace/n1-status-profile/init.c"
#undef main
static void run_main(const char *label,int want_terminal,int count,int first,int second)''')
    text=base.replace(text,"assert(handset_main()==2)","assert(status_profile_entry()==2)")
    # Old fixture's release assertion is only in the uncalled original main.
    text=text+"\n"+(HERE/"status-profile-test.c").read_text()
    src=(HERE/"n1_handset_host.py").read_text().split('if __name__=="__main__":',1)[0]
    src=base.replace(src,base.OLD,base.NEW)
    src=base.replace(src,'generated.write_text(src+"\\n"+(HERE/"n1_handset_test.c").read_text())',
                         'generated.write_text(src+"\\n"+FIXTURE_TEXT)')
    src=base.replace(src,'        env=dict(os.environ)',
                         '        flags+=["-fstack-protector-strong"]\n        if STATIC: flags+=["-static","-no-pie"]\n        env=dict(os.environ)')
    src=base.replace(src,'subprocess.run(["cc",*flags,','subprocess.run([CC,*flags,')
    src=base.replace(src,'        subprocess.run([str(exe)],env=env,check=True,timeout=45)',
                         '        subprocess.run([*RUNNER,str(exe)],env=env,check=True,timeout=90)')
    ns={"__file__":str(HERE/"n1_handset_host.py"),"__name__":"status_fixture",
        "FIXTURE_TEXT":text,"CC":a.cc,"STATIC":a.static,"RUNNER":a.runner}
    (a.evidence/("fixture-arm64.json" if a.static else "fixture-host.json")).write_text(
        json.dumps({"fixture_sha256":base.sha(text.encode()),
        "runner_sha256":base.sha(src.encode()),"release":base.NEW},sort_keys=True)+"\n")
    exec(compile(src,ns["__file__"],"exec"),ns)
    ns["run"](a.sanitizer)

def inspect(a):
    path=HERE/"calibration-n1-verify.py"
    src=path.read_text().split('if __name__=="__main__":',1)[0]
    src=base.replace(src,'RELEASE = "'+base.OLD+'"','RELEASE = "'+base.NEW+'"')
    src=base.replace(src,'path = "userspace/n1-calibration/control%d.c" % seconds',
        'path = "userspace/n1-status-profile/init.c"')
    src=base.replace(src,'unused_round42_main|handset_main|n1_host_slot|n1_deadline',
        'unused_round42_main|handset_main|n1_host_slot|n1_observe')
    src=base.replace(src,'''        require(binary.count(MARKERS[seconds])==1 and
                MARKERS[379 if seconds==41 else 41] not in binary, "control marker ambiguous")''',
        '''        require(OLD_RELEASE.encode()+b"\\0" not in binary, "old release embedded")
        require(binary.count(PROFILE.encode()+b"\\0")==1, "profile marker absent or ambiguous")
        require(not any(m in binary for m in MARKERS.values()), "calibration marker retained")''')
    src=base.replace(src,'"marker":MARKERS[seconds][:-1].decode(),','"marker":PROFILE,')
    ns={"__file__":str(path),"__name__":"status_inspection",
        "OLD_RELEASE":base.OLD,"PROFILE":decoder.PROFILE}
    exec(compile(src,str(path),"exec"),ns)
    first=ns["build"](a,0,a.evidence)
    second=ns["build"](a,0,None)
    base.check(first==second,"nonrepeatable static output")
    base.check(first["sha256"] not in (
        "a837396fe8cf55924cbd95d33a9ebb2c2726e9541a982b2cd58a85fb3fbc4a3b",
        "b107c4459f5b1c2e651bd69b0b71aab619e2ec3c9890f3666e439ac44228642f",
        "c49c2ab91f0672ba98db79f8c93cf16f85104f4f43467740c55838680758bd42"),
        "profile aliases accepted binary")
    tools={"cc":ns["capture"]([a.cc,"--version"]),
           "nm":ns["capture"]([a.nm,"--version"]),
           "readelf":ns["capture"]([a.readelf,"--version"]),
           "specs_sha256":base.sha(ns["capture"]([a.cc,"-dumpspecs"]).encode()),
           "target":ns["capture"]([a.cc,"-dumpmachine"]).strip()}
    (a.evidence/"status-manifest.json").write_text(json.dumps({
        "profile":decoder.PROFILE,"release":base.NEW,
        "source_revision":ns["capture"](["git","rev-parse","HEAD"]).strip(),
        "result":first,"tools":tools,"repeat_builds":2,
        "source_pins":base.PINS,"verifier_adaptation_sha256":base.sha(src.encode()),
        "scope":"standalone static inspection only, output deleted"},indent=2,sort_keys=True)+"\n")
    print("PASS status profile repeat builds bytes=%d sha256=%s imports=%d"%
        (first["bytes"],first["sha256"],len(first["imports"])))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("audit","fixture","inspect"))
    p.add_argument("--archive",type=Path)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--sanitizer",action="store_true")
    p.add_argument("--static",action="store_true")
    p.add_argument("--cc",default="cc")
    p.add_argument("--readelf",default="aarch64-linux-gnu-readelf")
    p.add_argument("--nm",default="aarch64-linux-gnu-nm")
    p.add_argument("--runner",nargs="*",default=[])
    a=p.parse_args()
    a.evidence=a.evidence.resolve();a.evidence.mkdir(parents=True,exist_ok=True)
    verify()
    if a.mode=="audit":
        base.check(a.archive is not None,"missing retained replay")
        audit(a)
    elif a.mode=="fixture":
        base.check(not a.sanitizer or not (a.static or a.runner),"invalid sanitizer mode")
        fixture(a)
    else:
        inspect(a)
if __name__=="__main__":
    main()
