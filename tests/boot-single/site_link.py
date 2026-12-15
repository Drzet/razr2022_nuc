#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check independent site backing in addition to unchanged N1 linkage."""
import os,re,subprocess as sp,sys
from pathlib import Path
assert len(sys.argv) in (3,4) and (len(sys.argv)==3 or sys.argv[3]=='--expect-ramoops')
elf,image=map(Path,sys.argv[1:3])
expect_ramoops=len(sys.argv)==4
cross=os.environ.get("CROSS_COMPILE","aarch64-linux-gnu-")
def tool(name,*args):return sp.check_output([cross+name,*args,str(elf)],text=True)
symbols={n:int(a,16) for a,_,n in re.findall(r"^([0-9a-f]+) (\w) (\S+)$",tool("nm","-n"),re.M)}
sections=tool("readelf","-SW")
m=re.search(r"^\s*\[\s*\d+\]\s+\.data\.oneli_fdt_site\s+PROGBITS\s+(\w+)\s+(\w+)\s+(\w+)\s+\w+\s+WA\s+\d+\s+\d+\s+8\s*$",sections,re.M)
assert m, "site must be initialized writable non-init 8-byte-aligned storage"
addr,off,size=(int(x,16) for x in m.groups())
assert size==8 and addr%8==0
assert symbols["__pi_oneli_fdt_site"]==addr and symbols["__pi_oneli_fdt_site_end"]==addr+size
assert symbols["__init_end"]<=symbols["__pi_oneli_fdt_output_end"]<=symbols["__pi_oneli_fdt_reason"]<symbols["__pi_oneli_fdt_reason_end"]<=addr<addr+size<=symbols["__bss_start"]
assert symbols["__pi_oneli_fdt_output_end"]-symbols["__pi_oneli_fdt_output"]==262144
with elf.open("rb") as f:
    f.seek(off);assert f.read(size)==bytes(size)
with image.open("rb") as f:
    f.seek(addr-symbols["_text"]);assert f.read(size)==bytes(size)
for n in ("oneli_fdt_status_show","oneli_fdt_site_show","oneli_fdt_site_init"):
    assert n in symbols,n
for name in ("ramoops_probe","ramoops_init"):
    assert (name in symbols)==expect_ramoops, (name,expect_ramoops)
print("PASS CHOSEN site backing",hex(addr-symbols["_text"]),size,"bytes; status capacity and live lifetime unchanged")
