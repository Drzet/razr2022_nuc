#!/usr/bin/env python3
"""Build a deterministic zipapp with accepted binaries and reviewed Python sources."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
import package_oneli_native_r43 as r

ROOT=Path(__file__).resolve().parents[1]
LAUNCHER=r'''
import hashlib,json,os,runpy,sys,tempfile,zipfile
from pathlib import Path
if sys.version_info < (3,11):
    sys.exit("Python 3.11 or later required")
with zipfile.ZipFile(sys.argv[0]) as z, tempfile.TemporaryDirectory(prefix="oneli-r43-") as tmp:
    root=Path(tmp)
    manifest=json.loads(z.read("bundle-sha256.json"))
    if set(z.namelist())!=set(manifest)|{"__main__.py","bundle-sha256.json"} or len(z.namelist())!=len(manifest)+2:
        sys.exit("bundle member mismatch")
    for name,want in manifest.items():
        p=Path(name)
        if p.is_absolute() or ".." in p.parts:
            sys.exit("invalid bundle path")
        data=z.read(name)
        if hashlib.sha256(data).hexdigest()!=want:
            sys.exit("bundle integrity mismatch: "+name)
        dest=root/p
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    sys.path.insert(0,str(root/"scripts"))
    runpy.run_path(str(root/"scripts/package_oneli_native_r43.py"),run_name="__main__")
'''
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("kernel","userspace","aosp","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        payload=Path(d)/"payload"
        r.extract_accepted(a.kernel,a.userspace,payload)
        data={f"scripts/{n}":(ROOT/"scripts"/n).read_bytes() for n in (
            "package_oneli_native_r43.py","package_oneli_v4.py","oneli_v4_ramdisk.py",
            "oneli_boot_v4_layout.py","package_oneli_usb2diag_v2.py")}
        data.update({"payload/"+p.name:p.read_bytes() for p in payload.iterdir()})
        data["aosp/unpack_bootimg.py"]=(a.aosp/"unpack_bootimg.py").read_bytes()
        r.require(r.v.sha(data["aosp/unpack_bootimg.py"])==r.v.UNPACK,"AOSP unpacker identity")
        data["bundle-sha256.json"]=(json.dumps({n:r.v.sha(b) for n,b in sorted(data.items())},indent=2)+"\n").encode()
        data["__main__.py"]=LAUNCHER.encode()
        with zipfile.ZipFile(a.out,"x",compression=zipfile.ZIP_DEFLATED) as z:
            for n,b in sorted(data.items()):
                i=zipfile.ZipInfo(n,date_time=(2026,12,13,0,0,0))
                i.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(i,b)
    print(r.hashfile(a.out),a.out)
if __name__=="__main__":main()
