#!/usr/bin/env python3
"""Package the unchanged Round 39 checker with pinned offline dependencies.

The zipapp contains a byte-verified snapshot, not Git checkouts. Its launcher
validates each embedded dependency before extraction and overrides only the
original checker's git-checkout verification with equivalent snapshot checks.
No firmware is bundled. Linux x86_64 / Python >=3.11.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess as sp
import zipfile

AOSP="7209a7164f1772db43f92928012c86a00f6202ff"
DTC="2d10aa2afe35527728db30b35ec491ecb6959e5c"
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(p,rev):
    if sp.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()!=rev:
        raise SystemExit("wrong source revision: "+str(p))
    if sp.check_output(["git","-C",str(p),"status","--porcelain","--untracked-files=no"],text=True).strip():
        raise SystemExit("modified tracked sources: "+str(p))
LAUNCHER = r'''
import hashlib,json,os,platform,runpy,sys,tempfile,zipfile
from pathlib import Path
if sys.version_info < (3,11):
    sys.exit("Python 3.11 or later required")
if platform.system()!="Linux" or platform.machine() not in ("x86_64","amd64"):
    sys.exit("This checker bundles a static Linux x86_64 fdtoverlay; unsupported host")
with zipfile.ZipFile(sys.argv[0]) as z, tempfile.TemporaryDirectory(prefix="oneli-checker-") as tmp:
    root=Path(tmp)
    manifest=json.loads(z.read("manifest.json"))
    for name,want in manifest["sha256"].items():
        data=z.read(name)
        if hashlib.sha256(data).hexdigest()!=want:
            sys.exit("bundle integrity mismatch: "+name)
        p=root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    (root/"dtc/fdtoverlay").chmod(0o700)
    env=runpy.run_path(str(root/"scripts/check-oneli-native-firmware.py"))
    def pinned(folder,rev):
        if folder not in (root/"aosp",root/"dtc") or manifest[folder.name]!=rev:
            sys.exit("wrong bundled dependency")
        for name,want in manifest["sha256"].items():
            if name.startswith(folder.name+"/") and hashlib.sha256((root/name).read_bytes()).hexdigest()!=want:
                sys.exit("bundle dependency changed")
    # runpy returns a copy of the function globals; override the actual
    # globals used by main. The extraction/report logic remains unchanged.
    main=env["main"]
    main.__globals__["pinned"]=pinned
    sys.argv += ["--aosp",str(root/"aosp"),"--dtc",str(root/"dtc")]
    main()
'''
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aosp",type=Path,required=True)
    p.add_argument("--dtc",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    pinned(a.aosp,AOSP);pinned(a.dtc,DTC)
    binary=a.dtc/"fdtoverlay"
    elf=sp.check_output(["readelf","-h","-l","-d",str(binary)],text=True)
    if "Advanced Micro Devices X86-64" not in elf or "INTERP" in elf or "(NEEDED)" in elf:
        raise SystemExit("fdtoverlay is not a static x86-64 executable")
    data={
        "scripts/check-oneli-native-firmware.py":(ROOT/"scripts/check-oneli-native-firmware.py").read_bytes(),
        "tests/scripts/check-oneli-dtb.py":(ROOT/"tests/scripts/check-oneli-dtb.py").read_bytes(),
        "aosp/unpack_bootimg.py":(a.aosp/"unpack_bootimg.py").read_bytes(),
        "dtc/fdtoverlay":binary.read_bytes(),
        "dtc/GPL":(a.dtc/"GPL").read_bytes(),
        "dtc/BSD-2-Clause":(a.dtc/"BSD-2-Clause").read_bytes(),
        "dtc/README.license":(a.dtc/"README.license").read_bytes(),
        "SOURCE.txt":("AOSP: https://github.com/ntherning/mkbootimg/tree/"+AOSP+
            "\nDTC corresponding source: https://github.com/dgibson/dtc/tree/"+DTC+
            "\nfdtoverlay build: make STATIC_BUILD=1 NO_PYTHON=1 fdtoverlay\n").encode(),
    }
    manifest={"aosp":AOSP,"dtc":DTC,"sha256":{k:sha(v) for k,v in sorted(data.items())}}
    with zipfile.ZipFile(a.out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted({**data,"__main__.py":LAUNCHER.encode(),
                            "manifest.json":(json.dumps(manifest,indent=2)+"\n").encode()}.items()):
            info=zipfile.ZipInfo(name,date_time=(2026,12,13,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b)
    print(sha(a.out.read_bytes()),a.out)
if __name__=="__main__":main()
