#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline audit of owner-supplied mountinfo text; never accesses or mounts storage."""
import argparse
import re
from pathlib import Path

def unescape(value):
    return re.sub(r"\\([0-7]{3})",lambda m:chr(int(m.group(1),8)),value)

def audit(text, point, source):
    matches=[]
    for line in text.splitlines():
        try:
            left,right=line.split(" - ",1)
            a,b=left.split(),right.split()
            if len(a)<6 or len(b)<3:
                continue
            if unescape(a[4])==point:
                matches.append((a,b))
        except ValueError:
            continue
    if len(matches)!=1:
        raise ValueError("mount point missing or ambiguous")
    a,b=matches[0]
    if b[0]!="ext4" or unescape(b[1])!=source:
        raise ValueError("filesystem/source mismatch")
    if "ro" not in a[5].split(",") or "ro" not in b[2].split(","):
        raise ValueError("read-only state not established")
    opts=set(a[5].split(","))|set(b[2].split(","))
    if not opts.intersection({"noload","norecovery"}):
        raise ValueError("no-journal-replay option not present in evidence")
    return "MOUNT_OPTIONS_EVIDENCE_PASS; snapshot only, does not establish earlier mount history or device provenance"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mountinfo",type=Path)
    p.add_argument("point")
    p.add_argument("expected_source")
    a=p.parse_args()
    print(audit(a.mountinfo.read_text(),a.point,a.expected_source))
