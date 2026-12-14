#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Immutable loader-fixup release binding, text-only verification.

Production sources are unchanged. Adapt only disposable wrapped fixture
source and the accepted inspection harness to the new literal release.
No standalone execution, initramfs, kernel build or device operation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"tests/userspace"
OLD="7.3.0-rc6-g991ea663ec98"
NEW="7.3.0-rc6-gf7de4e49f691"
BINDING=ROOT/"userspace/n1-loader-fixup/kernel.release"
REPLAY_SHA="2199b76704c92bd1a645efaa6979650bd5d4808ab821b6aeac8ddb24b2e85c32"
IMAGE_SHA="537d2c50839626882062e1511918f000a3ecda49709ab0b7ccbb701794a1e14a"
REPLAY={
    "identity":(4,1,0,14), "bad-ddr":(9,1,3,4),
    "active-offline":(9,1,4,5), "bad-chosen":(6,1,0,14),
    "bad-type":(5,1,0,14), "selected":(1,1,0,1),
}
PINS={
    "userspace/n1-handset/init.c":"3f9557d51698218c2af6e2f64ff90d04a47f3db9508af1c0de14e27cf74511f1",
    "userspace/n1-handset/handset.h":"27b4ccc83c14d190c1fc63ebb3626fbe7bd62c2447cf0341214b804a55791eb9",
    "userspace/adapter-status/init.c":"0320c921c8222be1238712c196c2a61b33e0898018c960d10dc37b9c133e8bce",
    "userspace/adapter-status/configure-release.py":"fc3f467fac18f97c0cae03947fa587e978a513ba176ad5095cbbd0affb991d0f",
    "tests/userspace/n1_consumer.h":"10c07e4e60f5fdac97363ad42065575592fe2999d58d71f01f9c2391f3d10303",
    "tests/userspace/test_adapter_status.c":"80bc3c67a2fc887c2ecc289151b4c4c1e2ad4aa0c2cde79bc903eb9960293d86",
    "tests/userspace/n1_handset_test.c":"b633980c73e3fb0b2fbbe6309593b6c68c802a9ab9fd7180bb5601271d5c54a5",
    "tests/userspace/n1_handset_host.py":"2d4741b316cb584234b62511b6158f17d427888651889b74fbca0426249ff0c1",
    "userspace/n1-calibration/control41.c":"b8ed58dcaefd1087409888691317d8d638821a236bf82866262bda02ed212893",
    "userspace/n1-calibration/control379.c":"e3349ee43a6a59ee4d818f2d3534a0723cdb991e38c3203c0eabbb15f17fadae",
    "userspace/n1-calibration/core.h":"0f726268fd0c5bfa48e6c643f53e81b4b0d8cda2b3781d05a8ba9c1a842ba763",
    "userspace/n1-calibration/fixed.h":"de8903eeee723b036515bfe601a59fb8e6c9de707f47691f030750b30edf2c08",
    "tests/userspace/calibration-n1-host.py":"8d137a221e2042b665946ff323545325df879f6d8e8b0ad437a529a23ed3457c",
    "tests/userspace/calibration-n1-test.c":"9cb621502e5af617d60b0a1371db6f0a1d214c445ed71ce25daa970dc2009a0f",
    "tests/userspace/calibration-n1-verify.py":"10852504d8ad01e7103a75c01524af5c7f1c95afad52733c31865961adf0f947",
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def check(ok, message):
    if not ok:
        raise ValueError(message)

def replace(src,old,new):
    check(src.count(old)==1,"accepted anchor changed: "+old)
    return src.replace(old,new)

def verify_pins():
    check(BINDING.read_bytes()==(NEW+"\n").encode(),"wrong release binding")
    for path,digest in PINS.items():
        check(sha((ROOT/path).read_bytes())==digest,"accepted input differs: "+path)

def audit_replay(archive,out):
    check(sha(archive.read_bytes())==REPLAY_SHA,"wrong replay archive")
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        check(len(names)==len(set(names))==55 and z.testzip() is None,"replay archive members/CRC")
        check(z.read("kernel.release")== (NEW+"\n").encode(),"producer release mismatch")
        check(b"kernel=f7de4e49f6918286f511c3d980f74737b8cc349c\n" in z.read("source-identity.txt"),"kernel pin")
        check(IMAGE_SHA.encode() in z.read("qemu-input-sha256.txt"),"retained Image mismatch")
        raw=z.read("qemu/results.json")
        check(sha(raw)=="c0c314f5ec122a1331cd0610a80227c5bcb0179ce6644e2e1b6dee2e7f00119a","results hash")
        rows=json.loads(raw)
        check(len(rows)==6 and {r["case"] for r in rows}==set(REPLAY),"producer cases")
        results=[]
        for row in rows:
            case=row["case"]
            s,v,r,slot=REPLAY[case]
            check((row["status"],row["valid"],row["reason"])==(s,v,r),"record mismatch "+case)
            serial=z.read("qemu/"+case+"/serial.log")
            check(sha(serial)==row["serial_sha256"],"serial hash "+case)
            data=serial.replace(b"\r",b"")
            gdb=z.read("qemu/"+case+"/gdb.log")
            check(f"PI status={s:x} valid={v:x} reason={r:x}".encode() in gdb,"PI witness "+case)
            selected=case=="selected"
            if selected:
                check(row["selected_early_only"] is True and "guest_rc" not in row and b"N1 PID1 status=" not in data,
                      "selected scope changed")
            else:
                check(row["guest_rc"]==0 and row["selected_early_only"] is False and row["source_unchanged"],
                      "fallback scope "+case)
                for witness in (f"N1 PID1 status={s} valid={v} reason={r} pstore=unavailable",
                                f"oneli-fdt: v1 {s} {v}",f"oneli-fdt-reason: v1 {s} {v} {r}"):
                    check(data.count(witness.encode())==1,"serial witness "+case)
                check(("Linux version "+NEW+" ").encode() in data,"guest release "+case)
            results.append({"case":case,"status":s,"valid":v,"reason":r,"slot":slot,
                            "diagnostic_seconds":15+26*slot,
                            "scope":"early PI only" if selected else "retained ARM64 Boot PID1",
                            "serial_sha256":row["serial_sha256"],"gdb_sha256":sha(gdb)})
        out.write_text(json.dumps({"release":NEW,"image_sha256":IMAGE_SHA,
                    "replay_archive_sha256":REPLAY_SHA,"records":results},indent=2)+"\n")
    print("PASS retained producer five ARM64 PID1 fallback records; one selected early PI record")

def extra_cases(control):
    # All six exact producer values (including selected early-only) are
    # replayed as synthetic files in the existing identity/record fixture.
    lines=[]
    for case,(s,v,r,slot) in REPLAY.items():
        native="true" if s==1 else "false"
        label="loader-replay-"+case
        if control:
            lines.append(f'    tree({native});pair({s},{v},{r});observed("{label}",true);')
        else:
            lines.append(f'    tree({native});pair({s},{v},{r});binding_diag_case("{label}",{slot});')
    if control:
        helpers=""
        lines.extend([
            '    tree(true);pair(1,1,0);release="'+OLD+'";observed("old-n1-release-hold",false);',
            '    tree(false);pair(4,1,0);release="'+OLD+'";observed("old-n1-stock-release-hold",false);',
            '    tree(true);pair(1,1,0);assert(handset_identity()==SELECTED);',
            '    release="'+OLD+'";assert(n1_observe()==OTHER_RELEASE && !handset_record_opens);clear_tree();',
            '    handset_reset();handset_report=OTHER_RELEASE;run_control("old-n1-second-worker-hold",2,0);',
        ])
    else:
        helpers=r'''
static void binding_diag_case(const char *label,unsigned slot)
{
    enum result identity=handset_identity();
    assert(identity==SELECTED||identity==BOUNDS_INVALID);
    assert(!handset_record_opens);
    enum result report=n1_observe();
    assert(n1_slot(report)==slot && coherent(identity,report));
    clear_tree();handset_reset();
    handset_identity_result=identity;handset_report=report;
    run_main(label,1,1,15+26*(int)slot,0);
    assert(pipe_calls==2);
}
'''
        for native in ("true","false"):
            lines.extend([
                f'    tree({native});pair(1,1,0);release="{OLD}";',
                '    assert(handset_identity()==OTHER_RELEASE && !handset_record_opens);clear_tree();',
                '    handset_reset();handset_identity_result=OTHER_RELEASE;',
                '    run_main("old-n1-'+("native" if native=="true" else "stock")+'-slot15",1,1,405,0);assert(pipe_calls==1);',
            ])
        lines.extend([
            '    tree(true);pair(1,1,0);assert(handset_identity()==SELECTED);',
            '    release="'+OLD+'";assert(n1_observe()==OTHER_RELEASE && !handset_record_opens);clear_tree();',
            '    handset_reset();handset_report=OTHER_RELEASE;run_main("old-n1-second-worker-slot15",1,1,405,0);assert(pipe_calls==2);',
        ])
    return helpers+"\nstatic void binding_cases(void)\n{\n"+"\n".join(lines)+"\n}\n"

def fixture(seconds,sanitize,cc,static,runner,out):
    text=(HERE/"n1_handset_test.c").read_text()
    text=replace(text,'assert(!strcmp(EXPECTED_RELEASE,"'+OLD+'"));',
                      'assert(!strcmp(EXPECTED_RELEASE,"'+NEW+'"));')
    if seconds:
        text=replace(text,"int main(void)\n","int accepted_handset_fixture_main(void)\n")
        c=(HERE/"calibration-n1-test.c").read_text()
        c=replace(c,'assert(!strcmp(EXPECTED_RELEASE,"'+OLD+'"));',
                    'assert(!strcmp(EXPECTED_RELEASE,"'+NEW+'"));')
        c=replace(c,"int main(void)\n",extra_cases(True)+"\nint main(void)\n")
        c=replace(c,"reads_and_gates();clocks_workers_and_restart();",
                    "reads_and_gates();clocks_workers_and_restart();binding_cases();")
        text+="\n#define FIXTURE_SECONDS "+str(seconds)+"\n"+c
    else:
        text=replace(text,"int main(void)\n",extra_cases(False)+"\nint main(void)\n")
        text=replace(text,"actual_reads();timing_and_reset();",
                          "actual_reads();timing_and_reset();binding_cases();")
    src=(HERE/"n1_handset_host.py").read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,OLD,NEW)
    src=replace(src,'generated.write_text(src+"\\n"+(HERE/"n1_handset_test.c").read_text())',
                    'generated.write_text(src+"\\n"+FIXTURE_TEXT)')
    src=replace(src,'        env=dict(os.environ)',
                    '        flags+=["-fstack-protector-strong"]\n        if STATIC: flags+=["-static","-no-pie"]\n        env=dict(os.environ)')
    src=replace(src,'subprocess.run(["cc",*flags,','subprocess.run([CC,*flags,')
    src=replace(src,'        subprocess.run([str(exe)],env=env,check=True,timeout=45)',
                    '        subprocess.run([*RUNNER,str(exe)],env=env,check=True,timeout=90)')
    ns={"__file__":str(HERE/"n1_handset_host.py"),"__name__":"binding_fixture",
        "FIXTURE_TEXT":text,"CC":cc,"STATIC":static,"RUNNER":runner}
    out.write_text(json.dumps({"fixture_sha256":sha(text.encode()),
                 "runner_sha256":sha(src.encode()),"seconds":seconds,
                 "release":NEW},sort_keys=True)+"\n")
    exec(compile(src,ns["__file__"],"exec"),ns)
    ns["run"](sanitize)

def inspect(args):
    # Reuse the accepted ELF/import/marker/guard verifier, with narrow
    # changes only in its disposable in-memory copy. Include diagnostic.
    path=HERE/"calibration-n1-verify.py"
    src=path.read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,'RELEASE = "'+OLD+'"','RELEASE = "'+NEW+'"')
    src=replace(src,'path = "userspace/n1-calibration/control%d.c" % seconds',
        'path = "userspace/n1-handset/init.c" if seconds==0 else "userspace/n1-calibration/control%d.c" % seconds')
    src=replace(src,r'require(not re.search(r"\s(?:unused_round42_main|handset_main|n1_host_slot|n1_deadline)(?:\.[^\s]+)?$", defined, re.M),',
        r'require(not re.search(r"\s(?:" + ("unused_round42_main|n1_host_slot" if seconds==0 else "unused_round42_main|handset_main|n1_host_slot|n1_deadline") + r")(?:\.[^\s]+)?$", defined, re.M),')
    src=replace(src,'''        require(binary.count(MARKERS[seconds])==1 and
                MARKERS[379 if seconds==41 else 41] not in binary, "control marker ambiguous")''',
        '''        require(OLD_RELEASE.encode()+b"\\0" not in binary, "old release embedded")
        if seconds:
            require(binary.count(MARKERS[seconds])==1 and
                    MARKERS[379 if seconds==41 else 41] not in binary, "control marker ambiguous")
        else:
            require(not any(m in binary for m in MARKERS.values()), "diagnostic control marker")''')
    src=replace(src,'"marker":MARKERS[seconds][:-1].decode(),','"marker":MARKERS[seconds][:-1].decode() if seconds else "diagnostic",')
    ns={"__file__":str(path),"__name__":"binding_inspection","OLD_RELEASE":OLD}
    exec(compile(src,str(path),"exec"),ns)
    out=args.evidence
    results=[]
    for seconds in (0,41,379):
        a=ns["build"](args,seconds,out)
        b=ns["build"](args,seconds,None)
        check(a==b,"nonrepeatable output")
        results.append(a)
        print("PASS new binding %s bytes=%d sha256=%s imports=%d"%
              (seconds,a["bytes"],a["sha256"],len(a["imports"])))
    check(len({r["sha256"] for r in results})==3,"indistinguishable candidates")
    tools={"cc":ns["capture"]([args.cc,"--version"]),
           "nm":ns["capture"]([args.nm,"--version"]),
           "readelf":ns["capture"]([args.readelf,"--version"]),
           "specs_sha256":sha(ns["capture"]([args.cc,"-dumpspecs"]).encode()),
           "target":ns["capture"]([args.cc,"-dumpmachine"]).strip()}
    (out/"binding-manifest.json").write_text(json.dumps({
        "source_revision":ns["capture"](["git","rev-parse","HEAD"]).strip(),
        "source_pins":PINS,"release":NEW,"old_release":OLD,"outputs":results,
        "tools":tools,"repeat_builds":2,"verifier_adaptation_sha256":sha(src.encode()),
        "scope":"temporary compiler output, no executable retained"},indent=2,sort_keys=True)+"\n")
    print("PASS three distinct ARM64 outputs; six repeatable builds")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("audit","fixture","inspect"))
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--archive",type=Path)
    p.add_argument("--seconds",type=int,choices=(0,41,379),default=0)
    p.add_argument("--sanitizer",action="store_true")
    p.add_argument("--cc",default="cc")
    p.add_argument("--static",action="store_true")
    p.add_argument("--runner",nargs="*",default=[])
    p.add_argument("--readelf",default="aarch64-linux-gnu-readelf")
    p.add_argument("--nm",default="aarch64-linux-gnu-nm")
    a=p.parse_args()
    a.evidence=a.evidence.resolve();a.evidence.mkdir(parents=True,exist_ok=True)
    verify_pins()
    if a.mode=="audit":
        check(a.archive is not None,"missing producer archive")
        audit_replay(a.archive,a.evidence/"producer-audit.json")
    elif a.mode=="fixture":
        check(not a.sanitizer or not (a.static or a.runner),"invalid sanitizer mode")
        fixture(a.seconds,a.sanitizer,a.cc,a.static,a.runner,
                a.evidence/("fixture-%d-%s.json"%(a.seconds,"arm64" if a.static else "host")))
    else:
        inspect(a)

if __name__=="__main__":
    main()
