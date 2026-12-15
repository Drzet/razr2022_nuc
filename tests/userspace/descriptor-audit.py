#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check retained public project producer, extract only fixture byte inputs.
No module execution, no packaging, no real devices."""
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
REL="7.3.0-rc6-g781ee925acae"
ARCHIVE="7cc612fca244a8196e70d719a4c57be4f7da8474e2366dae73a0be7a0f7f5417"
MOD_ARCHIVE="442ecb39544549a376b4323162f6a16268e897fc151d1fe0157b7771ce33d105"
IMAGE="a2e03b23bffddbc91a6c3d9f61653a0561a3f42ddeabff28d2a44fa36a76bad7"
PREFIX="lib/modules/"+REL+"/"
G="kernel/drivers/usb/gadget/"
FILES=[G+"libcomposite.ko",G+"function/u_serial.ko",G+"function/usb_f_acm.ko"]
DEPS=[[],[FILES[0]],[FILES[1],FILES[0]]]
def sha(b):return hashlib.sha256(b).hexdigest()
def audit(archive,out,evidence):
    pins=re.findall(r'\{"([^"]+\.ko)",(\d+),"([0-9a-f]{64})"\}',
                    (ROOT/"userspace/n1-descriptor/contract.h").read_text())
    assert len(pins)==3 and [p[0] for p in pins]==[Path(f).name for f in FILES]
    assert sha(archive.read_bytes())==ARCHIVE
    with zipfile.ZipFile(archive) as z:
        assert len(z.namelist())==len(set(z.namelist()))==71 and z.testzip() is None
        rows=z.read("release/SHA256SUMS").decode().splitlines()
        assert len(rows)==11
        for row in rows:
            h,n=row.split()
            assert re.fullmatch(r"\./[\w.-]+",n)
            assert sha(z.read("release/"+n[2:]))==h
        assert z.read("release/kernel.release")== (REL+"\n").encode()
        assert sha(z.read("release/Image"))==IMAGE
        cfg=z.read("release/kernel.config").decode().splitlines()
        for setting in ("CONFIG_CONFIGFS_FS=y","CONFIG_USB_GADGET=y","CONFIG_TTY=y",
            "CONFIG_USB_LIBCOMPOSITE=m","CONFIG_USB_U_SERIAL=m","CONFIG_USB_F_ACM=m",
            "CONFIG_USB_CONFIGFS=m","CONFIG_USB_CONFIGFS_ACM=y",
            "# CONFIG_U_SERIAL_CONSOLE is not set","# CONFIG_USB_G_SERIAL is not set",
            "# CONFIG_MODULE_SIG is not set","# CONFIG_MODVERSIONS is not set"):
            assert setting in cfg,setting
        packed=z.read("release/modules.tar.zst")
        assert sha(packed)==MOD_ARCHIVE
    raw=subprocess.check_output(["zstd","-dc"],input=packed,timeout=90)
    result=[]
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        members=t.getmembers()
        assert len(members)==len({m.name for m in members})
        def read(name):
            m=t.getmember(PREFIX+name);assert m.isfile()
            return t.extractfile(m).read()
        dep=read("modules.dep");assert sha(dep)=="d6fbde8e24aad69bcc9524d25dea228af04a8fc3c16812bc04c5e257b62e8346"
        graph={}
        for l in dep.decode().splitlines():
            k,v=l.split(":",1);assert k not in graph;graph[k]=v.split()
        out.mkdir(parents=True,exist_ok=False)
        for i,rel in enumerate(FILES):
            name,n,h=pins[i];b=read(rel)
            assert graph[rel]==DEPS[i] and len(b)==int(n) and sha(b)==h
            assert b[:7]==b"\x7fELF\x02\x01\x01" and int.from_bytes(b[16:18],"little")==1 and int.from_bytes(b[18:20],"little")==183
            tokens=b.split(b"\0")
            assert ("name="+name[:-3]).encode() in tokens
            assert ("vermagic="+REL+" SMP preempt mod_unload aarch64").encode() in tokens
            expected=",".join(Path(d).stem for d in DEPS[i])
            assert ("depends="+expected).encode() in tokens
            (out/name).write_bytes(b) # disposable fixture byte input only
            result.append(dict(path=PREFIX+rel,bytes=len(b),sha256=h,dependencies=DEPS[i]))
    evidence.write_text(json.dumps(dict(release=REL,archive_sha256=ARCHIVE,manifest_rows=11,
        archive_members=71,module_archive_sha256=MOD_ARCHIVE,modules=result,
        modules_dep_sha256=sha(dep),scope="raw fixture bytes only; no module loaded"),indent=2)+"\n")
    print("PASS exact three-module byte pins, metadata, archive and dependency order")
if __name__=="__main__":
    audit(*map(Path,sys.argv[1:]))
