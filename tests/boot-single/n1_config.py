#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Fail closed on any resolved config delta outside persistence dependencies."""
import re, sys
from pathlib import Path
def config(path):
    d={}
    for line in Path(path).read_text().splitlines():
        m=re.fullmatch(r"CONFIG_(\w+)=(.*)",line)
        if m:d[m[1]]=m[2]
        m=re.fullmatch(r"# CONFIG_(\w+) is not set",line)
        if m:d[m[1]]="n"
    return d
old,new=map(config,sys.argv[1:])
assert old["PSTORE"]=="y" and old["PSTORE_RAM"]=="m"
assert new.get("PSTORE","n")=="y" and new.get("ACPI_APEI","n")=="y"
allowed={"EFI_VARS_PSTORE","EFI_VARS_PSTORE_DEFAULT_DISABLE",
         "REED_SOLOMON","REED_SOLOMON_ENC8","REED_SOLOMON_DEC8","REED_SOLOMON_TEST",
         "ZLIB_DEFLATE","ZLIB_INFLATE"}
for name in sorted(old.keys()|new.keys()):
    before=old.get(name,"n"); after=new.get(name,"n")
    if before==after:continue
    print(name,before,"->",after)
    assert name=="PSTORE_RAM" or name in allowed, name
    assert after=="n",name
for name in ("PSTORE_RAM","PSTORE_CONSOLE","PSTORE_BLK","PSTORE_PMSG",
             "PSTORE_FTRACE","EFI_VARS_PSTORE"):
    assert new.get(name,"n")=="n",name
print("PASS RAM and EFI pstore backends disabled; non-persistence semantic configuration unchanged")
