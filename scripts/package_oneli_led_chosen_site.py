#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exact LED kernel, dedicated CHOSEN-site PID1; prepare/pack/verify offline.

An approved release-rebound Userspace binding is mandatory. This wrapper
does not compile consumers, activate LEDs/gadgets, or contact a device.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
from types import MappingProxyType

import package_oneli_indicator_combined as led

n,v,rd,require=led.n,led.v,led.rd,led.require
base=led.base
SOURCE="f9015aac954ee1fbc63bbcffc342f5250960561a"
HANDOFF="daf96a00b2e5418d22c42ffa687e612da2a4af3a"
RELEASE=led.RELEASE
MARKERS=MappingProxyType({
    "profile":b"N1_CHOSEN_SITE_PROFILE_V1"})
SOURCE_PINS=MappingProxyType({
    "profile.h":"b8ae0ca8a4b6b4794867d8ac0175f4a1627ba5f9f1468419345d80592313d393",
    "init.c":"4c9c84e7a0c9a5b83189f5b76504bf2f7d0b33c758b5bf289c4b37d4e5fd991d",
    "control41.c":"2eb2b22b9a994a46d0a909d0f515b09d7aa93235f36cfd7ed014f19c96ecac92",
    "kernel.release":"92f298b57a65585768c71d5c718e41ed0a27cad75e238771d36ea843ddc14a92",
})
# profile.h hash above is the accepted actual source pin.
HEADER="ff94374efd61fe9ff6bc2b62e3806ffb11fe3289154222433b75f88d62bbe43f"
LED_BLOB="1a54ed8c3ac04a51cfc9a47092dc3d8d1e3d75b1"
FIXED=dict(schema="oneli-led-chosen-site-binding-v1",kernel=led.KERNEL,
           release=RELEASE,producer=led.PRODUCER_ID,producer_sha256=led.PRODUCER[1],
           base_source=SOURCE,base_handoff=HANDOFF)
FIELDS=set(FIXED)|{"entry","source_commit","qualification_handoff","qualification_report_sha256",
                   "init_bytes","init_sha256"}
REPORT_FIELDS={"schema","status","entry","kernel","release","source_commit","source_pins",
               "release_header_sha256","init_bytes","init_sha256","repeat_builds","static_elf",
               "strict_imports","negative_symbols","stack_guards","exclusive_markers",
               "wrapped_cases","standalone_executed","led_activation","gadget_activation"}
def hex_digest(s,n):
    return isinstance(s,str) and re.fullmatch("[0-9a-f]{%d}"%n,s) is not None and s!="0"*n
def validate_binding(raw,digest,report,entry):
    require(hex_digest(digest,64) and v.sha(raw)==digest,"approved binding digest")
    q=led.unique_json(raw)
    require(type(q) is dict and set(q)==FIELDS and all(q[k]==x for k,x in FIXED.items()) and
            entry in MARKERS and q["entry"]==entry,"binding fixed identity or entry")
    require(all(hex_digest(q[k],40) for k in ("source_commit","qualification_handoff")) and
            q["source_commit"]!=SOURCE and q["qualification_handoff"]!=HANDOFF,
            "release-specific source and qualification review")
    require(hex_digest(q["init_sha256"],64) and type(q["init_bytes"]) is int and
            64<=q["init_bytes"]<=16<<20 and
            q["init_sha256"] not in {led.DISABLED_INIT[1],led.previous.INIT[1],
                *[x[0][1] for x in base.ENTRIES.values()],
                *[x[0][1] for x in base.old_site.ENTRIES.values()],
                "798829346005df6f7dbc57ca343ea4c66f7257e260cbe6b250f81b8166a76e6c",
                "4b0b17a6425d9c7c6a34c42043850f104689e6f5b6c11246810b673e9c48d8b0"},
            "qualified timing init identity")
    require(hex_digest(q["qualification_report_sha256"],64) and
            v.sha(report)==q["qualification_report_sha256"],"qualification report digest")
    r=led.unique_json(report)
    require(type(r) is dict and set(r)==REPORT_FIELDS and r["schema"]=="oneli-led-chosen-site-qualification-v1"
            and r["status"]=="PASS" and all(r[k]==q[k] for k in
            ("entry","kernel","release","source_commit","init_bytes","init_sha256")),
            "qualification report identity")
    require(r["source_pins"]==dict(SOURCE_PINS) and r["release_header_sha256"]==HEADER and
            type(r["repeat_builds"]) is int and r["repeat_builds"]==2 and
            all(r[k]=="PASS" for k in ("static_elf","strict_imports","negative_symbols","stack_guards","exclusive_markers")) and
            all(r[k] is False for k in ("standalone_executed","led_activation","gadget_activation")),
            "qualification source/static/inactive contract")
    cases=r["wrapped_cases"]
    require(type(cases) is dict and set(cases)=={"host","sanitizer","arm64"} and
            all(type(x) is int and x>=118 for x in cases.values()) and
            len(set(cases.values()))==1,
            "release-bound wrapped controls")
    return q
def check_init(init,q):
    n.pinned_bytes(init,(q["init_bytes"],q["init_sha256"]),"qualified timing init")
    rd.static_init(init)
    require(all(x in init for x in (RELEASE.encode()+b"\0",
            b"oneli_fdt_status\0",b"oneli_fdt_reason\0",b"oneli_fdt_site\0")),
            "timing release/record markers")
    wanted=MARKERS[q["entry"]]
    require(init.count(wanted)==init.count(wanted+b"\0")==1 and
            all(m not in init for m in MARKERS.values() if m!=wanted),"exclusive timing marker")
    require(not any(x in init for x in (base.RELEASE.encode(),n.RELEASE.encode(),
            base.old_loader.RELEASE.encode(),base.old_site.RELEASE.encode(),
            base.old_status.MARKER,*base.old_loader.MARKERS,base.old_site.MARKERS[1],*base.MARKERS,
            led.IND_MARKER,b"N1_INDICATOR_DESCRIPTOR",b"N1_DISCARD_DESCRIPTOR",
            b"ONELI_NATIVE_PRIVATE",b"ONELI_NATIVE_INDICATOR",b"ONELI_NATIVE_DESCRIPTOR",
            b"oneli-descriptor-modules",b"oneli-descriptor-cfg",b"oneli-indicator-sys",
            b"flash_strobe",b"flash_brightness",b"white:flash",b"/dev/ttyGS",
            b"libcomposite.ko",b"u_serial.ko",b"usb_f_acm.ko",
            b"N1_QEMU_CASE",b"n1-qemu-mismatched-release",b"N1Q FIXTURE")),
            "stale or experimental backend marker")
    off=struct.unpack_from("<Q",init,32)[0]
    stride,count=struct.unpack_from("<HH",init,54)
    stacks=[]
    for i in range(count):
        tag,flags=struct.unpack_from("<II",init,off+i*stride)
        require(not(tag==1 and flags&3==3),"W+X load")
        if tag==0x6474e551:stacks.append(flags)
    require(len(stacks)==1 and not stacks[0]&1,"NX stack")
# Reuse the exact init-only record and independent saved-file verification.
from package_oneli_led_status_timing import verify_records, verify_saved
import package_oneli_led_status_timing as timing
TIMING_BLOB="e8763e9d15a0d032984a6372d5156c6af11edf06"

def check_out(out,command,entry):
    require(command in ("pack","verify") and entry in MARKERS and
            out.name=="oneli-led-chosen-site-"+entry,"operation/entry output name")
    require(stat.S_ISDIR(out.parent.lstat().st_mode) and not out.parent.stat().st_mode&0o077,
            "private output parent")
    if command=="pack":
        require(not out.exists() and not out.is_symlink(),"fresh output")
    else:
        require(stat.S_ISDIR(out.lstat().st_mode) and not out.stat().st_mode&0o077 and
                {p.name for p in out.iterdir()}=={v.OUTPUT,"manifest.json"} and
                all(stat.S_ISREG(p.lstat().st_mode) and p.lstat().st_nlink==1 and
                    not p.lstat().st_mode&0o077 for p in out.iterdir()),"private saved directory/files")
def process(command,entry,inputs,archive,producer,init_path,aosp,out,binding,binding_sha,qualification):
    check_out(out,command,entry)
    prior=Path(timing.__file__).read_bytes()
    require(hashlib.sha1(("blob %d\0"%len(prior)).encode()+prior).hexdigest()==TIMING_BLOB,"prior timing wrapper identity")
    src=Path(led.__file__).read_bytes()
    require(hashlib.sha1(("blob %d\0"%len(src)).encode()+src).hexdigest()==LED_BLOB and
            v.sha(Path(base.__file__).read_bytes())==led.BASE_SHA,"accepted wrapper identity")
    n.check_private(inputs,archive)
    q=validate_binding(led.read_private(binding,64<<10),binding_sha,
                       led.read_private(qualification,16<<20),entry)
    init=v.read(init_path,16<<20)
    check_init(init,q)
    kernel=led.producer(producer)
    require(v.sha(v.read(aosp/"unpack_bootimg.py"))==v.UNPACK,"AOSP unpacker identity")
    reports,stock,_,template=v.audit(inputs)
    require(all(r["status"]=="matched" for r in reports.values()),"missing baseline")
    t=reports[v.TEST5]
    require(not t["stock_path_delta"] and not t["other_content_delta"],"stock/Test5 difference")
    base.ChosenDiscard.check_template(t)
    vendor=v.read(inputs/v.VENDOR)
    n.pinned_bytes(vendor,n.PRIVATE[v.VENDOR],"stock vendor partner")
    vr=reports[v.VENDOR];section=vr["sections"][0];rows=vr["ramdisk_table"]
    require(len(rows)==1 and rows[0]["type"]==1 and rows[0]["offset"]==0 and
            rows[0]["bytes"]==section["bytes"],"single complete PLATFORM fragment")
    led.check_base_paths(template,rd.decompress(vendor[section["offset"]:section["offset"]+section["bytes"]]))
    raw=rd.replace(template,init)
    verify_records(template,raw,init)
    if command=="pack":
        ram=rd.compress(raw)
        data=v.header(stock,kernel,ram)+v.padded(kernel,v.PAGE)+v.padded(ram,v.PAGE)
    else:data=v.read(out/v.OUTPUT)
    report,checks=verify_saved(data,stock,kernel,template,raw,init,aosp)
    require(checks["unchanged_non_init_records"]==20,"exact non-init count")
    manifest=dict(status="PASS",private_unsigned=True,runtime_validated=False,
                  experimental_activation=False,accepted_inputs=dict(q,approval_sha256=binding_sha,
                  stock_archive_sha256=n.STOCK_ARCHIVE[1],partners={k:dict(bytes=x[0],sha256=x[1]) for k,x in n.PRIVATE.items()},
                  image_sha256=led.IMAGE[1],config_sha256=led.CONFIG,dtb_sha256=led.DTB[1]),
                  output=report,independent_unpack="pass",**checks,
                  wrapper_sha256=v.sha(Path(__file__).read_bytes()))
    if command=="pack":
        old=os.umask(0o077)
        try:
            out.mkdir(mode=0o700)
            with (out/v.OUTPUT).open("xb") as f:f.write(data)
            with (out/"manifest.json").open("x") as f:json.dump(manifest,f,sort_keys=True,indent=2);f.write("\n")
        finally:os.umask(old)
        check_out(out,"verify",entry)
        require(verify_saved(v.read(out/v.OUTPUT),stock,kernel,template,raw,init,aosp)==(report,checks),
                "saved image readback")
    require(led.unique_json(v.read(out/"manifest.json",16<<20))==manifest,"saved manifest")
    return manifest
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("pack","verify"))
    p.add_argument("--entry",choices=tuple(MARKERS),required=True)
    for name in ("inputs","stock-archive","producer","init","aosp","out","binding","qualification"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--binding-sha256",required=True)
    a=p.parse_args()
    try:r=process(a.command,a.entry,a.inputs,a.stock_archive,a.producer,a.init,a.aosp,a.out,
                  a.binding,a.binding_sha256,a.qualification)
    except Exception:
        print("HOLD: LED CHOSEN site input/qualification/readback gate failed; do not use output.",file=sys.stderr)
        return 1
    print(json.dumps(dict(status=r["status"],entry=a.entry,release=RELEASE,producer=led.PRODUCER_ID,
        bytes=r["output"]["bytes"],sha256=r["output"]["sha256"],sections=r["output"]["sections"],
        runtime_validated=False,experimental_activation=False,private_unsigned=True,
        independent_unpack="pass",independent_libarchive="pass",independent_record_validation="pass",
        unchanged_non_init_records=20,added_records=0),sort_keys=True))
    return 0
if __name__=="__main__":sys.exit(main())
