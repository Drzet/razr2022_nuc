#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline, header-only standard clock/power comparison request for an approved UART image.
No device operations. Does not override loader policy or prove argument delivery.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
from oneli_boot_v4_layout import inspect_boot, align, PAGE

KERNEL="839fbb81db1098250bc4d43c22cd103a0c754487"
RELEASE="7.3.0-rc6-uartdiag-g839fbb81db10"
IMAGE_SHA="85960154b0ae31c9296f3b596928627a31df51806496b7806d0e77bd61b02a66"
IMAGE_BYTES=37095936
START,END=44,1580
TOKEN=b"clk_ignore_unused pd_ignore_unused"
FORBIDDEN=(b"earlycon",b"clk_ignore_unused",b"pd_ignore_unused")

def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read(path):
    s=path.lstat()
    require(stat.S_ISREG(s.st_mode) and 0<s.st_size<=128<<20,"bounded regular file required")
    with path.open("rb") as f:
        raw=f.read(s.st_size+1)
    require(len(raw)==s.st_size,"input size changed")
    return raw
def inspect(raw):
    r=inspect_boot(raw)
    h,k,ram,sig=r["sections"]
    require(k["bytes"]==IMAGE_BYTES and k["sha256"]==IMAGE_SHA,"exact UART Image identity")
    require(b"Linux version "+RELEASE.encode()+b" " in raw[k["offset"]:k["offset"]+k["bytes"]],"exact release")
    require(ram["bytes"]>0 and sig["bytes"]==0 and r["trailing_partition_padding"]==0,"unsigned candidate only")
    require(not any(raw[1584:PAGE]) and not any(raw[k["offset"]+k["bytes"]:ram["offset"]]) and
            not any(raw[ram["offset"]+ram["bytes"]:]),"canonical padding")
    return r
def derive(raw,approved):
    require(re.fullmatch("[0-9a-f]{64}",approved) and sha(raw)==approved,"approved original image hash")
    old=inspect(raw)
    field=raw[START:END]
    cmd,sep,tail=field.partition(b"\0")
    require(sep and not any(tail),"canonical command-line field")
    require(all(32<=b<=126 for b in cmd),"printable command line")
    require(not any(b in cmd for b in (b'"',b"'",b"\\")),"complex command line requires separate review")
    require(not any(x==t or x.startswith(t+b"=") for x in cmd.split() for t in FORBIDDEN),"UART or clock/power argument already specified")
    require(not any(x==b"--" for x in cmd.split()),"argument separator requires separate review")
    new=cmd+(b" " if cmd else b"")+TOKEN
    require(len(new)<END-START,"command-line capacity")
    out=raw[:START]+new.ljust(END-START,b"\0")+raw[END:]
    check(raw,out,approved)
    return out
def check(original,actual,approved):
    a,b=inspect(original),inspect(actual)
    require(sha(original)==approved,"approved original image hash")
    require(len(original)==len(actual) and original[:START]==actual[:START] and original[END:]==actual[END:],
            "only standard boot header command line may change")
    cmd=original[START:END].split(b"\0",1)[0]
    expected=cmd+(b" " if cmd else b"")+TOKEN
    require(actual[START:END]==expected.ljust(END-START,b"\0"),"exact clock/power addition")
    require(a["sections"][1:]==b["sections"][1:],"kernel/ramdisk/signature identity")
    return dict(status="PASS_HEADER_ONLY",release=RELEASE,kernel=KERNEL,
        original_sha256=approved,image_sha256=sha(actual),image_bytes=len(actual),
        kernel_sha256=IMAGE_SHA,ramdisk_sha256=b["sections"][2]["sha256"],
        added_arguments=["clk_ignore_unused","pd_ignore_unused"],loader_delivery_verified=False,
        physical_console_validated=False,runtime_validated=False)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("prepare","verify"))
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--base-sha256",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    os.umask(0o077)
    original=read(a.base)
    expected=derive(original,a.base_sha256)
    require(stat.S_ISDIR(a.out.parent.lstat().st_mode) and not a.out.parent.stat().st_mode&0o077,"private output directory")
    if a.operation=="prepare":
        with a.out.open("xb") as f:f.write(expected)
    actual=read(a.out)
    require(actual==expected,"independent saved output comparison")
    print(json.dumps(check(original,actual,a.base_sha256),sort_keys=True))
if __name__=="__main__":main()
