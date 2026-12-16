#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Read-only exact UART candidate and post-build evidence; reuse prior DT checks."""
import importlib.util
import io
import json
from pathlib import Path
import struct
import subprocess as sp
import sys
import tarfile
import zipfile

spec=importlib.util.spec_from_file_location("previous",Path(__file__).with_name("indicator-audit.py"))
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
sha=previous.sha
REL="7.3.0-rc6-uartdiag-g839fbb81db10"
KERNEL="839fbb81db1098250bc4d43c22cd103a0c754487"
PROJECT="1ada9395a587d4387b66d906ea42e34c6bf9a45f"
BOOT_HANDOFF="cf0290a6d28038ed639d0a8ffd5548367826347c"
PRODUCER=16952163525
ARCHIVE="c83b92582df06388e6c417d2da4a2b3aa06799d0eeefbca951ce38502cf6005a"
VERIFICATION=16953506059
VERIFY_SHA="00cecec8530889570315854fc1cdb821d510619ded9525f1ac74a65cde8ee40e"
RELEASE={
    "Image":"85960154b0ae31c9296f3b596928627a31df51806496b7806d0e77bd61b02a66",
    "Module.symvers":"9c854ab9045259cd903d5513f6b14dd1d25f5ddd2703d55ef38839c1d0122c12",
    "System.map":"4869ca2fbc5357b1455377e9226dfec8eba7ba2f1022a222c93451f3e3489cb4",
    "kernel.config":"f53a66c9e099f74f0286ad875a15fc0863803fe75d0f6a4a3c3a8c5986098710",
    "kernel.release":"25d6f93afc7152d0ef4c2124a7f8529157b9a067d3f22521b24507671044f739",
    "modules.builtin":"7a15a412170240d3f851daf7be26eb210bb1ab67f8addad97235127c059a8fc1",
    "modules.builtin.modinfo":"c6f60de3adb57e7b5159e3d12c43e8128da3ff42848166ff3ca102b4bd604fd8",
    "modules.order":"4bd4a6759716d107cf69eaacd1d7307278c6b13cec5ca57835b663475e660ddf",
    "modules.tar.zst":"fc781c3ccd441d20ec9df7fad1eca9f4445a2c32b383fa58e5e094c704978453",
    "sm8475-motorola-oneli.dtb":"ddc12edfc689fff0f4296544ec2aa2f95fe995f3491b8c432edbc34ad94257c0",
    "source-identity.txt":"865f1ee5efac4b0a371ebce5784d367b313dc438d3c53e06e5b1c3b87e64d072"}
HASHES=["b2a85c1a7319988b049a515942ed6f2435dd0f934634b1bdcb2b507576d1d47b",
        "c1d2347d748eeebd2cca31ecba760540b639cc73505703b8eb86aa8422e300da",
        "b007a7f25a345a238cb0e631c6a5e95a6813b5ca1183c2c8dd5e7f00244bff16"]
FILES,DEPS=previous.FILES,previous.DEPS
def audit(archive,verification,out):
    assert archive.stat().st_size==80578955 and verification.stat().st_size==80799
    out.mkdir()
    with previous.zipcheck(archive,ARCHIVE,None) as z:
        got={}
        for line in z.read("release/SHA256SUMS").decode().splitlines():
            h,n=line.split()
            assert n.startswith("./") and n[2:] in RELEASE and n[2:] not in got
            got[n[2:]]=h
            assert sha(z.read("release/"+n[2:]))==h
        assert got==RELEASE
        manifest=z.read("release/SHA256SUMS")
        assert z.read("release/kernel.release")== (REL+"\n").encode()
        assert z.read("release/source-identity.txt")==f"project={PROJECT}\nkernel={KERNEL}\ncoordinator=71137374efadbb00995dedddbf5c341ca5cb1b36\n".encode()
        cfg=set(z.read("release/kernel.config").decode().splitlines())
        assert {"CONFIG_LEDS_CLASS=y","CONFIG_LEDS_CLASS_FLASH=y","CONFIG_LEDS_QCOM_FLASH=y",
                "CONFIG_LEDS_TRIGGERS=y","CONFIG_NAMESPACES=y","CONFIG_NET_NS=y","CONFIG_SYSFS=y",
                "CONFIG_CONFIGFS_FS=y","CONFIG_USB_GADGET=y","CONFIG_USB_LIBCOMPOSITE=m",
                "CONFIG_USB_U_SERIAL=m","CONFIG_USB_F_ACM=m","CONFIG_USB_CONFIGFS=m",
                "CONFIG_USB_CONFIGFS_ACM=y","# CONFIG_MODULE_SIG is not set",
                "# CONFIG_MODVERSIONS is not set"}<=cfg
        dt=previous.check_dt(z.read("release/sm8475-motorola-oneli.dtb"))
        symvers={}
        for l in z.read("release/Module.symvers").decode().splitlines():
            a=l.split();assert len(a)>=3 and a[1] not in symvers;symvers[a[1]]=a[2]
        raw=sp.check_output(["zstd","-dc"],input=z.read("release/modules.tar.zst"),timeout=90)
    with previous.zipcheck(verification,VERIFY_SHA,None) as z:
        assert z.read("release/SHA256SUMS")==manifest
        for n,prefix in [("n1-link.log","PASS N1 reason backing"),("site-link.log","PASS CHOSEN site backing"),("serial-result.log","PASS exact release, timestamped early/normal PL011 console and fallback PID1")]:
            assert z.read("evidence/"+n).decode().startswith(prefix)
        rows=z.read("evidence/usb-module-identity.txt").decode().splitlines()
        assert [l.split()[0] for l in rows]==HASHES
    prefix="lib/modules/"+REL+"/"
    result=[];allowed={"vmlinux"};defined=set()
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        members=t.getmembers();assert len(members)==len({m.name for m in members})
        def read(name):
            m=t.getmember(prefix+name);assert m.isfile();return t.extractfile(m).read()
        dep=read("modules.dep")
        graph={}
        for l in dep.decode().splitlines():
            k,v=l.split(":",1);assert k not in graph;graph[k]=v.split()
        for i,rel in enumerate(FILES):
            name=Path(rel).name;b=read(rel);h=HASHES[i]
            assert graph[rel]==DEPS[i] and sha(b)==h
            assert b[:7]==b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH",b,16)==(1,183)
            tokens=b.split(b"\0")
            assert ("name="+name[:-3]).encode() in tokens
            assert ("vermagic="+REL+" SMP preempt mod_unload aarch64").encode() in tokens
            assert ("depends="+",".join(Path(d).stem for d in DEPS[i])).encode() in tokens
            p=out/name;p.write_bytes(b)
            undef=set();defs=set()
            for l in sp.check_output(["readelf","-Ws",str(p)],text=True,timeout=15).splitlines():
                a=l.split()
                if len(a)>=8 and a[0].endswith(":") and a[4]=="GLOBAL":
                    (undef if a[6]=="UND" else defs).add(a[7])
            for sym in undef:
                owner=symvers.get(sym);assert owner in allowed,(name,sym,owner)
                if owner!="vmlinux":assert sym in defined,(name,sym)
            allowed.add(rel.removeprefix("kernel/").removesuffix(".ko"));defined.update(defs)
            result.append(dict(name=name,path=prefix+rel,bytes=len(b),sha256=h,dependencies=DEPS[i],
                strong_imports=len(undef),export_owners=sorted({symvers[s] for s in undef})))
    report=dict(schema="oneli-uart-producer-audit-v1",release=REL,kernel=KERNEL,project=PROJECT,
        boot_handoff=BOOT_HANDOFF,producer=PRODUCER,producer_sha256=ARCHIVE,verification=VERIFICATION,
        verification_sha256=VERIFY_SHA,release_manifest=RELEASE,dt=dt,modules=result,
        modules_dep_sha256=sha(dep),scope="archive/ABI audit; prior selector evidence reused, UART virt serial only")
    (out/"producer-audit.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("UART_PRODUCER_AUDIT "+json.dumps(report,sort_keys=True))
if __name__=="__main__":audit(*map(Path,sys.argv[1:]))
