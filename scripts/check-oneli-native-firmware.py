#!/usr/bin/env python3
"""Owner-local, read-only lossless stock base 0 / PVT 3 comparison.

Requires existing matching files and pinned local tool checkouts. No network,
phone commands or firmware outputs retained. Report never includes seed values,
bootargs contents, serial numbers or arbitrary private property values.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess as sp
import tempfile

ROOT=Path(__file__).resolve().parents[1]
dt=runpy.run_path(str(ROOT/"tests/scripts/check-oneli-dtb.py"))
AOSP="7209a7164f1772db43f92928012c86a00f6202ff"
DTC="2d10aa2afe35527728db30b35ec491ecb6959e5c"
VENDOR="1c27e22565f6f50919812bfcb5254cea2f3b629d98f5c26a7b54f5ece452036e"
DTBO="daf02eb24af55cf4c20569db51b5bca70f0550d035846672ef3054f0c0484bd0"
BASE="8e269672cd9d77da8575bf201c646c966219064cc0f9001bf512e7bf47455652"
PVT="4fd14c771ecf9f6eadd8e9e56215bcb2858beda6808ce107ae45a9ce18173aad"
RM="/reserved-memory"

def need(ok,msg):
    if not ok: raise SystemExit(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def pinned(folder,sha):
    need(folder.is_dir(),"missing local tool checkout: "+str(folder))
    need(sp.check_output(["git","-C",str(folder),"rev-parse","HEAD"],text=True).strip()==sha,
         "wrong tool checkout: "+str(folder))
    need(not sp.check_output(["git","-C",str(folder),"status","--porcelain","--untracked-files=no"]),
         "tracked tool checkout modifications: "+str(folder))
def image(path,want):
    need(path.is_file(),"missing existing file: "+str(path))
    with path.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
    need(actual==want,"wrong stock file SHA-256: "+str(path)+" "+actual)
    return path.read_bytes()
def report(blob):
    nodes=dt["parse_fdt"](blob)
    chosen=nodes.get("/chosen")
    def properties(n):
        return {k:len(v) for k,v in sorted(n.props.items())}
    def ranges(n):
        return {k:list(struct.unpack(">"+str(len(n.props[k])//4)+"I",n.props[k]))
                for k in ("reg","size","alignment","alloc-ranges","linux,usable-memory",
                          "#address-cells","#size-cells","phandle","linux,phandle")
                if k in n.props and len(n.props[k])%4==0}
    out={"scope":"offline composed stock reference; not final live firmware FDT",
         "sha256":digest(blob),"bytes":len(blob),
         "chosen_property_lengths":properties(chosen) if chosen else None,
         "memory":[dict(path=p,properties=properties(n),cells=ranges(n))
                   for p,n in nodes.items() if n.props.get("device_type")==b"memory\0"],
         "reserved_memory":[dict(path=p,status=n.status(),properties=properties(n),
             cells=ranges(n),compatible=dt["strlist"](n.props.get("compatible",b"")),
             no_map="no-map" in n.props,reusable="reusable" in n.props)
             for p,n in nodes.items() if p==RM or p.startswith(RM+"/")],
         "ddr_nodes":[dict(path=p,properties=properties(n))
                      for p,n in nodes.items() if p=="/ddr-regions" or p.startswith("/ddr-regions/")],
         "header_reservations":[]}
    at=struct.unpack_from(">I",blob,16)[0]
    while True:
        a,z=struct.unpack_from(">QQ",blob,at);at+=16
        if not a and not z:break
        out["header_reservations"].append([a,z])
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("vendor-boot","dtbo","aosp","dtc"):
        p.add_argument("--"+k,required=True,type=lambda s:Path(s).expanduser().resolve())
    a=p.parse_args()
    # Report missing inputs before doing any extraction, never download.
    missing=[str(x) for x in (a.vendor_boot,a.dtbo) if not x.is_file()]
    need(not missing,"missing existing stock files: "+", ".join(missing))
    v=image(a.vendor_boot,VENDOR);o=image(a.dtbo,DTBO)
    pinned(a.aosp,AOSP);pinned(a.dtc,DTC)
    tool=a.dtc/"fdtoverlay"
    need(tool.is_file() and os.access(tool,os.X_OK),"build pinned local dtc fdtoverlay first")
    with tempfile.TemporaryDirectory(prefix="oneli-native-private-") as tmp:
        tmp=Path(tmp)
        # AOSP unpacker output stays in mode-0700 temporary directory.
        sp.run(["python3",str(a.aosp/"unpack_bootimg.py"),"--boot_img",str(a.vendor_boot),
                "--out",str(tmp/"unpacked")],check=True,stdout=sp.DEVNULL)
        dtb=(tmp/"unpacked/dtb").read_bytes()
        need(len(dtb)==958962 and dtb==v[13340672:13340672+958962],"AOSP DTB extent")
        b=dtb[:479481]
        need(digest(b)==BASE,"base0 identity")
        magic,total,header,entry_size,count,off,page,version=struct.unpack_from(">8I",o)
        need(magic==0xd7b7ab1e and count==4 and entry_size>=32 and total<=len(o)
             and off+count*entry_size<=total,"DTBO table")
        size,at=struct.unpack_from(">II",o,off+3*entry_size)
        need((at,size)==(686137,227761) and at+size<=total,"PVT3 extent")
        overlay=o[at:at+size]
        need(digest(overlay)==PVT,"PVT3 identity")
        (tmp/"base").write_bytes(b);(tmp/"overlay").write_bytes(overlay)
        sp.run([str(tool),"-i",str(tmp/"base"),"-o",str(tmp/"composed"),str(tmp/"overlay")],
               check=True,stdout=sp.DEVNULL)
        print(json.dumps(report((tmp/"composed").read_bytes()),indent=2))
if __name__=="__main__":main()
