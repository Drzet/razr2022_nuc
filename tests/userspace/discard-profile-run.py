#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exact discard profile/control verification; retain only text."""
import argparse
import importlib.util
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"tests/userspace"

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

prior=load("prior_status",HERE/"status-profile-run.py")
base=prior.base
sha=base.sha
check=base.check
replace=base.replace
RELEASE="7.3.0-rc6-g781ee925acae"
KERNEL="781ee925acaecb234447a2cf9dbe676c7a460f1f"
IMAGE="a2e03b23bffddbc91a6c3d9f61653a0561a3f42ddeabff28d2a44fa36a76bad7"
ARCHIVE="dfb86d368107a1e89d43163632126705094bc3a9cc8d542523817b2333fedf3b"
MARKERS=("N1_CHOSEN_DISCARD_PROFILE_V1","N1_CHOSEN_DISCARD_CONTROL_41_SECONDS_V1")
CASES={"identity":(4,1,0,0),"bad-ddr":(9,1,3,0),"active-offline":(9,1,4,0),
       "bad-chosen":(6,1,0,3),"bad-key":(6,1,0,2),"bad-console":(6,1,0,7),
       "bad-type":(5,1,0,0),"bad-child":(6,1,0,1),
       "bad-root-meta":(6,1,0,2),"selected":(1,1,0,0),"selected-meta":(1,1,0,0)}
LABELS=("observation failure","SELECTED","BOUNDS","MALFORMED","IDENTITY","MEMORY",
        "CHOSEN site 1","CHOSEN site 2","other valid CHOSEN site","PLACEMENT",
        "RESERVATION","UNSUPPORTED","DYNAMIC","SPACE","TEMPLATE","release/uname failure")
REPLAY_SLOTS={"identity":4,"bad-ddr":11,"active-offline":11,"bad-chosen":8,
              "bad-key":7,"bad-console":8,"bad-type":5,"bad-child":6,
              "bad-root-meta":7,"selected":1,"selected-meta":1}

def verify():
    prior.verify()
    check(sha((HERE/"chosen-profile-run.py").read_bytes())==
        "9b1ec840cdd67d55f4b6d137b5d428b404ecf5bfe898c1dca7ec444efd0a291d","accepted chosen verifier")
    load("prior_chosen",HERE/"chosen-profile-run.py").verify()
    check(sha((HERE/"status-profile-run.py").read_bytes())==
        "2dccf8e7381bc358f146ab4c346e78c5f1f8f41c6fb06a1c1cf9279990daefe5","prior verifier")
    check((ROOT/"userspace/n1-chosen-discard/kernel.release").read_bytes()==
          (RELEASE+"\n").encode(),"exact release")

def decode(elapsed_ms,*,overhead_ms,profile,release,matched_image,matched_path,
           calibrated,clean_return,single_return,manual_or_reset_or_retry):
    if (type(elapsed_ms) is not int or elapsed_ms<0 or
        type(overhead_ms) is not int or not 0<=overhead_ms<=25000 or
        profile!=MARKERS[0] or release!=RELEASE or
        calibrated is not True or matched_image is not True or matched_path is not True or
        clean_return is not True or single_return is not True or
        manual_or_reset_or_retry is not False):
        return None
    centers=[15000+26000*i+overhead_ms for i in range(16)]
    if any(abs(elapsed_ms-c-15000)<=5000 for c in centers):return None
    hits=[i for i,c in enumerate(centers) if abs(elapsed_ms-c)<=5000]
    return hits[0] if len(hits)==1 else None

def audit(a):
    check(sha(a.archive.read_bytes())==ARCHIVE,"producer evidence digest")
    with zipfile.ZipFile(a.archive) as z:
        names=z.namelist()
        check(len(names)==len(set(names))==76 and z.testzip() is None,"archive CRC")
        check(z.read("kernel.release")== (RELEASE+"\n").encode(),"producer release")
        check(("kernel="+KERNEL+"\n").encode() in z.read("source-identity.txt"),"kernel identity")
        check((IMAGE+"  ./Image").encode() in z.read("SHA256SUMS"),"Image identity")
        check(IMAGE.encode() in z.read("qemu-input-sha256.txt"),"replay Image identity")
        rows=json.loads(z.read("qemu/results.json"))
        check(len(rows)==11 and {x["case"] for x in rows}==set(CASES),"case set")
        for row in rows:
            case=row["case"];s,v,r,f=CASES[case]
            check(tuple(row[k] for k in ("status","valid","reason","site"))==(s,v,r,f),"record "+case)
            check(row["exact_x0_readback"] is True,"readback")
            serial=z.read("qemu/"+case+"/serial.log")
            gdb=z.read("qemu/"+case+"/gdb.log")
            check(sha(serial)==row["serial_sha256"],"serial digest")
            check(f"PI status={s:x} valid={v:x} reason={r:x} site={f:x}".encode() in gdb,"PI witness")
            if case in ("selected","selected-meta"):
                check(row["selected_early_only"] and row["seed_retirement_exact"] is True and "guest_rc" not in row and b"N1 PID1 status=" not in serial,"selected scope")
            else:
                check(row["guest_rc"]==0 and row["source_unchanged"] and not row["selected_early_only"],"fallback scope")
                data=serial.replace(b"\r",b"")
                for witness in (f"N1 PID1 status={s} valid={v} reason={r} site={f} pstore=unavailable",
                                f"oneli-fdt: v1 {s} {v}",f"oneli-fdt-reason: v1 {s} {v} {r}",
                                f"oneli-fdt-site: v1 {s} {v} {f}"):
                    check(data.count(witness.encode())==1,"serial witness "+case)
                check(("Linux version "+RELEASE+" ").encode() in data,"release witness")
            slot=REPLAY_SLOTS[case]
            row.update(discard_slot=slot,delay_ms=15000+26000*slot,control_delay_ms=41000)
        (a.evidence/"producer-audit.json").write_text(json.dumps(rows,indent=2)+"\n")
    # Previous midpoint is test data only; the new release is uncalibrated.
    o=22515
    flags=dict(overhead_ms=o,profile=MARKERS[0],release=RELEASE,calibrated=True,
               matched_image=True,matched_path=True,clean_return=True,single_return=True,
               manual_or_reset_or_retry=False)
    oracle=[[] for _ in range(450001)]
    table=[]
    for i,label in enumerate(LABELS):
        d=15000+26000*i;c=d+o
        row=dict(slot=i,meaning=label,delay_ms=d,illustrative_normal_center_ms=c,
                 normal_window_ms=[c-5000,c+5000],nominal_retry_window_ms=[c+10000,c+20000])
        table.append(row)
        for key,value in (("normal_window_ms",i),("nominal_retry_window_ms",-1)):
            lo,hi=row[key]
            for t in range(lo,hi+1):oracle[t].append(value)
    for t,hits in enumerate(oracle):
        expected=hits[0] if len(hits)==1 and hits[0]>=0 else None
        check(decode(t,**flags)==expected,"decoder "+str(t))
    for key,bad in (("profile",MARKERS[1]),("profile","N1_LOADER_STATUS_PROFILE_V1"),
                    ("release",base.NEW),("calibrated",False),("matched_image",False),
                    ("matched_path",False),("clean_return",False),("single_return",False),
                    ("manual_or_reset_or_retry",True),("overhead_ms",25001)):
        check(decode(63515,**dict(flags,**{key:bad})) is None,key)
    (a.evidence/"slot-table.json").write_text(json.dumps(
        dict(profile=MARKERS[0],release=RELEASE,calibration="illustrative prior midpoint only",
             overhead_ms=o,window_ms=5000,slots=table),indent=2)+"\n")
    print("PASS eleven retained producer records; 450001 decoder inputs")

def fixture(a):
    entry="control41.c" if a.control else "init.c"
    text=(HERE/"n1_handset_test.c").read_text()
    text=replace(text,"int main(void)\n","int accepted_fixture_main(void)\n")
    text=replace(text,"static void run_main(const char *label,int want_terminal,int count,int first,int second)",
        '#define N1_CALIBRATION_CORE_H\n#define main chosen_entry\n#include "../../userspace/n1-chosen-discard/'+entry+'"\n#undef main\nstatic void run_main(const char *label,int want_terminal,int count,int first,int second)')
    text=replace(text,"assert(handset_main()==2)","assert(chosen_entry()==2)")
    text=replace(text,'!strcmp(name,"oneli_fdt_reason"))','!strcmp(name,"oneli_fdt_reason")||!strcmp(name,"oneli_fdt_site"))')
    text+="\n"+(HERE/"discard-profile-test.c").read_text()
    src=(HERE/"n1_handset_host.py").read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,base.OLD,RELEASE)
    src=replace(src,'generated.write_text(src+"\\n"+(HERE/"n1_handset_test.c").read_text())',
        '''src=replace(src,'if(strstr(p,STATUS)||strstr(p,"/sys/firmware/oneli_fdt_reason")){',
                    'if(strstr(p,STATUS)||strstr(p,"/sys/firmware/oneli_fdt_reason")||strstr(p,"/sys/firmware/oneli_fdt_site")){')
        src=replace(src,"if(block_read){",'if(block_read && strstr(p,"/sys/firmware/oneli_fdt_site")){')
        generated.write_text(src+"\\n"+FIXTURE_TEXT)''')
    src=replace(src,'        env=dict(os.environ)',
        '        flags+=["-fstack-protector-strong"]\n        if STATIC: flags+=["-static","-no-pie"]\n        env=dict(os.environ)')
    src=replace(src,'subprocess.run(["cc",*flags,','subprocess.run([CC,*flags,')
    src=replace(src,'        subprocess.run([str(exe)],env=env,check=True,timeout=45)',
        '        subprocess.run([*RUNNER,str(exe)],env=env,check=True,timeout=90)')
    ns={"__file__":str(HERE/"n1_handset_host.py"),"__name__":"chosen_fixture",
        "FIXTURE_TEXT":text,"CC":a.cc,"STATIC":a.static,"RUNNER":a.runner}
    (a.evidence/("fixture-%d-%s.json"%(a.control,"arm64" if a.static else "host"))).write_text(
        json.dumps(dict(fixture_sha256=sha(text.encode()),runner_sha256=sha(src.encode()),
                        release=RELEASE,control=a.control),sort_keys=True)+"\n")
    exec(compile(src,ns["__file__"],"exec"),ns);ns["run"](a.sanitizer)

def inspect(a):
    path=HERE/"calibration-n1-verify.py"
    src=path.read_text().split('if __name__=="__main__":',1)[0]
    src=replace(src,'RELEASE = "'+base.OLD+'"','RELEASE = "'+RELEASE+'"')
    src=replace(src,'path = "userspace/n1-calibration/control%d.c" % seconds',
        'path = "userspace/n1-chosen-discard/control41.c" if seconds else "userspace/n1-chosen-discard/init.c"')
    src=replace(src,'unused_round42_main|handset_main|n1_host_slot|n1_deadline',
        'unused_round42_main|handset_main|n1_host_slot|n1_observe')
    src=replace(src,'''        require(binary.count(MARKERS[seconds])==1 and
                MARKERS[379 if seconds==41 else 41] not in binary, "control marker ambiguous")''',
        '''        require(b"oneli_fdt_site\\0" in binary, "site marker missing")
        require(all(x.encode()+b"\\0" not in binary for x in OLD_RELEASES), "old release embedded")
        marker=PROFILE_MARKERS[bool(seconds)].encode()+b"\\0"
        require(binary.count(marker)==1 and PROFILE_MARKERS[not bool(seconds)].encode()+b"\\0" not in binary, "profile marker ambiguous")
        require(not any(m in binary for m in MARKERS.values()) and b"N1_LOADER_STATUS_PROFILE_V1" not in binary and
                b"N1_CHOSEN_SITE_PROFILE_V1" not in binary and b"N1_CHOSEN_CONTROL_41_SECONDS_V1" not in binary,"legacy marker retained")''')
    src=replace(src,'"marker":MARKERS[seconds][:-1].decode(),','"marker":PROFILE_MARKERS[bool(seconds)],')
    ns={"__file__":str(path),"__name__":"chosen_inspect","OLD_RELEASES":(base.OLD,base.NEW,"7.3.0-rc6-g931a386b0fe0"),
        "PROFILE_MARKERS":MARKERS}
    exec(compile(src,str(path),"exec"),ns)
    rows=[]
    for seconds in (0,41):
        first=ns["build"](a,seconds,a.evidence);second=ns["build"](a,seconds,None)
        check(first==second,"repeat output");rows.append(first)
        print("PASS discard entry %d bytes=%d sha256=%s imports=%d"%
              (seconds,first["bytes"],first["sha256"],len(first["imports"])))
    check(rows[0]["sha256"]!=rows[1]["sha256"],"distinct entry")
    tools=dict(cc=ns["capture"]([a.cc,"--version"]),nm=ns["capture"]([a.nm,"--version"]),
               readelf=ns["capture"]([a.readelf,"--version"]),
               specs_sha256=sha(ns["capture"]([a.cc,"-dumpspecs"]).encode()),
               target=ns["capture"]([a.cc,"-dumpmachine"]).strip())
    (a.evidence/"discard-manifest.json").write_text(json.dumps(
        dict(release=RELEASE,kernel=KERNEL,image_sha256=IMAGE,outputs=rows,tools=tools,
             source_revision=ns["capture"](["git","rev-parse","HEAD"]).strip(),
             repeat_builds=2,source_pins=base.PINS,verifier_adaptation_sha256=sha(src.encode()),
             scope="temporary static outputs only, deleted"),indent=2,sort_keys=True)+"\n")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("audit","fixture","inspect"))
    p.add_argument("--archive",type=Path)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--control",type=int,choices=(0,1),default=0)
    p.add_argument("--sanitizer",action="store_true")
    p.add_argument("--static",action="store_true")
    p.add_argument("--cc",default="cc")
    p.add_argument("--readelf",default="aarch64-linux-gnu-readelf")
    p.add_argument("--nm",default="aarch64-linux-gnu-nm")
    p.add_argument("--runner",nargs="*",default=[])
    a=p.parse_args();a.evidence=a.evidence.resolve();a.evidence.mkdir(parents=True,exist_ok=True)
    verify()
    if a.mode=="audit":audit(a)
    elif a.mode=="fixture":
        check(not a.sanitizer or not(a.static or a.runner),"invalid sanitizer")
        fixture(a)
    else:inspect(a)
if __name__=="__main__":main()
