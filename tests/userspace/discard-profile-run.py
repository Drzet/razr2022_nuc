#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exact LED-release grouped status profile; retain inspected ordinary ELF, no standalone run."""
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
RELEASE="7.3.0-rc6-g026dc9430077"
KERNEL="026dc9430077222e734a0edc551b72a85c892fc4"
IMAGE="d49b4e4c956acc8ddea0bfca776eea068588537f88719821c6e6917e91aa3acb"
ARCHIVE="a099128071668c4f3e05128b124cc082a6f60a2059a11921f8b2177d612d11fd"
PRODUCER=16903051178
PRODUCER_SHA="a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d"
BASE_SOURCE="25719f5ed5a4299f24e22ede512649ed2cb8aa76"
SOURCE_PINS={
    "profile.h":"aca433077050436655a1a87422a2f9a494361ebc7c3396c8073906e1f4ec426e",
    "init.c":"3e87919522b1785efd0d70c5409698f3f6cc3ffd651d3f134cf7b764bd0cb580",
    "control41.c":"adb3183a1f3f761f4a07ba0c9d92db33be8dff63008302c46bbb89ca95d4c71d",
    "kernel.release":"92f298b57a65585768c71d5c718e41ed0a27cad75e238771d36ea843ddc14a92",
}
HEADER="ff94374efd61fe9ff6bc2b62e3806ffb11fe3289154222433b75f88d62bbe43f"
OLD_RELEASE="7.3.0-rc6-g781ee925acae"
SPECS="6d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8"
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
    for name,digest in SOURCE_PINS.items():
        check(sha((ROOT/"userspace/n1-chosen-discard"/name).read_bytes())==digest,"production pin "+name)
    # Prove fixture changes are only the release guards, not mapping or cases.
    test=(HERE/"discard-profile-test.c").read_text()
    for before,after in (
        ('release="'+OLD_RELEASE+'";observed("old-release-stock",BAD_RECORD);',
         'release="7.3.0-rc6-g931a386b0fe0";observed("old-release-stock",BAD_RECORD);'),
        ('release="'+OLD_RELEASE+'";observed("old-release-native",BAD_RECORD);',
         'release="7.3.0-rc6-g991ea663ec98";observed("old-release-native",BAD_RECORD);'),
        ('assert(!strcmp(EXPECTED_RELEASE,"'+RELEASE+'"));',
         'assert(!strcmp(EXPECTED_RELEASE,"'+OLD_RELEASE+'"));')):
        test=replace(test,before,after)
    check(sha(test.encode())=="5266a3eb101c9c8de4ff0749eae9a602a57b826adfd85ffab2ae3c7d5ab2f00f",
          "accepted fixture differs beyond release guards")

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
        check(len(names)==len(set(names))==3 and z.testzip() is None,"exact retained QEMU archive CRC")
        raw=z.read("qemu/results.json")
        check(sha(raw)=="50045149469a432b706b231ccbaa91b2f3f7739d449c070622854e6d29b5c9f6","QEMU results hash")
        rows=json.loads(raw)
        check(len(rows)==11 and {x["case"] for x in rows}==set(CASES),"case set")
        for row in rows:
            case=row["case"];s,v,r,f=CASES[case]
            check(tuple(row[k] for k in ("status","valid","reason","site"))==(s,v,r,f),"record "+case)
            selected=case in ("selected","selected-meta")
            check(row["exact_x0_readback"] is True and row["selected_early_only"] is selected,"PI readback/scope")
            if selected:check(row["seed_retirement_exact"] is True,"selected seed retirement")
            else:check(row["guest_rc"]==0 and row["source_unchanged"] is True,"fallback scope")
            slot=REPLAY_SLOTS[case]
            row.update(discard_slot=slot,delay_ms=15000+26000*slot)
        check(z.read("qemu.log").endswith(b"PASS discard candidate representative same-boot fallback and selected early returns\n"),"QEMU log")
        (a.evidence/"producer-audit.json").write_text(json.dumps(dict(
            kernel=KERNEL,release=RELEASE,image_sha256=IMAGE,producer=PRODUCER,
            producer_sha256=PRODUCER_SHA,qemu_archive_sha256=ARCHIVE,records=rows,
            scope="accepted producer audit reused; selected PI only, nine fallback tuples"),indent=2)+"\n")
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
                    ("release",base.NEW),("release",OLD_RELEASE),("calibrated",False),("matched_image",False),
                    ("matched_path",False),("clean_return",False),("single_return",False),
                    ("manual_or_reset_or_retry",True),("overhead_ms",25001)):
        check(decode(63515,**dict(flags,**{key:bad})) is None,key)
    (a.evidence/"slot-table.json").write_text(json.dumps(
        dict(profile=MARKERS[0],release=RELEASE,calibration="illustrative prior midpoint only",
             overhead_ms=o,window_ms=5000,slots=table),indent=2)+"\n")
    print("PASS eleven retained producer records; 450001 decoder inputs")

def fixture(a):
    check(a.control==0,"profile only")
    entry="init.c"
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
        'path = "userspace/n1-chosen-discard/init.c"')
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
    ns={"__file__":str(path),"__name__":"chosen_inspect","OLD_RELEASES":(base.OLD,base.NEW,"7.3.0-rc6-g931a386b0fe0",OLD_RELEASE),
        "PROFILE_MARKERS":MARKERS}
    src=replace(src,'        if out is not None:\n            (out/("control%d-elf.txt"%seconds)).write_text(elf)',
        '''        require(not any(x in binary for x in (
            b"N1_INDICATOR_DESCRIPTOR",b"N1_DISCARD_DESCRIPTOR",b"ONELI_NATIVE_PRIVATE",
            b"ONELI_NATIVE_INDICATOR",b"ONELI_NATIVE_DESCRIPTOR",b"N1_NATIVE_INDICATOR",
            b"oneli-descriptor-modules",b"oneli-descriptor-cfg",b"oneli-indicator-sys",
            b"flash_strobe",b"flash_brightness",b"white:flash",b"/dev/ttyGS",
            b"libcomposite.ko",b"u_serial.ko",b"usb_f_acm.ko",b"/bin/sh")),
            "experimental or shell data retained")
        require(not re.search(r" [TtWw] (?:_*(?:popen|posix_spawn|posix_spawnp|spawni|execve|execvpe|execv|execvp|execl|execlp|execle)(?:64|\\.[^\\s]+)?|_IO_(?:new_|old_)?proc_open)$",defined,re.M),
                "forbidden process-launch implementation retained")
        require(len(imports)==33 and sha(imports_text.encode())=="478fbf61a396159a1a50c30af3b029d886d43f1ac29e1a18db95fd61cf9d6d72",
                "exact accepted application imports")
        if out is not None:
            (out/"profile.elf").write_bytes(binary)
            (out/("control%d-elf.txt"%seconds)).write_text(elf)''')
    exec(compile(src,str(path),"exec"),ns)
    first=ns["build"](a,0,a.evidence);second=ns["build"](a,0,None)
    check(first==second,"repeat output")
    check(sha((a.evidence/"profile.elf").read_bytes())==first["sha256"] and
          (a.evidence/"profile.elf").stat().st_size==first["bytes"],"retained ELF readback")
    check(first["release_header_sha256"]==HEADER,"release header pin")
    print("PASS grouped profile bytes=%d sha256=%s imports=%d repeat=2"%
          (first["bytes"],first["sha256"],len(first["imports"])))
    tools=dict(cc=ns["capture"]([a.cc,"--version"]),nm=ns["capture"]([a.nm,"--version"]),
               readelf=ns["capture"]([a.readelf,"--version"]),
               specs_sha256=sha(ns["capture"]([a.cc,"-dumpspecs"]).encode()),
               target=ns["capture"]([a.cc,"-dumpmachine"]).strip())
    check(tools["specs_sha256"]==SPECS and tools["target"]=="aarch64-linux-gnu","accepted cross toolchain")
    source=ns["capture"](["git","rev-parse","HEAD"]).strip()
    logs=[(a.evidence/(name+"-0.log")).read_bytes() for name in ("host","sanitizer","arm64-fixture")]
    check(logs[0]==logs[1]==logs[2],"wrapped logs differ")
    lines=logs[0].decode().splitlines()
    cases=[line for line in lines if line.startswith("PASS ")]
    check(len(cases)==len(set(cases))==147 and lines[-1]=="DISCARD_PROFILE_HOST_PASS control=0 cases=147",
          "exact wrapped profile case count")
    report=dict(schema="oneli-led-status-timing-qualification-v1",status="PASS",entry="profile",
        kernel=KERNEL,release=RELEASE,source_commit=source,source_pins=SOURCE_PINS,
        release_header_sha256=HEADER,init_bytes=first["bytes"],init_sha256=first["sha256"],
        repeat_builds=2,static_elf=first["static_elf"],strict_imports="PASS",
        negative_symbols=first["negative_symbols"],stack_guards=first["stack_guard_relocations"],
        exclusive_markers=first["markers"],wrapped_cases=dict(host=147,sanitizer=147,arm64=147),
        standalone_executed=False,led_activation=False,gadget_activation=False)
    raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
    (a.evidence/"qualification-report.json").write_bytes(raw)
    (a.evidence/"discard-manifest.json").write_text(json.dumps(
        dict(release=RELEASE,kernel=KERNEL,image_sha256=IMAGE,outputs=[first],tools=tools,
             source_revision=source,repeat_builds=2,source_pins=base.PINS,
             verifier_adaptation_sha256=sha(src.encode()),qualification_report_sha256=sha(raw),
             scope="exact ordinary retained compile-only ELF; wrapped fixture only"),indent=2,sort_keys=True)+"\n")
    print("QUALIFICATION_REPORT "+json.dumps(report,sort_keys=True))
    print("QUALIFICATION_REPORT_SHA256 "+sha(raw))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("audit","fixture","inspect"))
    p.add_argument("--archive",type=Path)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--control",type=int,choices=(0,),default=0)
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
