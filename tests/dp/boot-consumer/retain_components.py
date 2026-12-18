#!/usr/bin/env python3
"""Retain validated data-only component ZIP; no boot image or activation."""
import argparse
import io
import json
from pathlib import Path
import stat
import tarfile
import zipfile
from verify_components import verify, sha, check, zip_data, PREFIX

def build(producer, diagnostic, stage, out):
    verification=verify(producer, diagnostic, stage)
    payload = {}
    with zip_data(stage) as z:
        for n in z.namelist():
            if n.startswith("staged/" + PREFIX):
                payload["components/" + n.removeprefix("staged/")]=(z.read(n),0o644)
    with zip_data(diagnostic) as z:
        with tarfile.open(fileobj=io.BytesIO(z.read("dock-overlay.tar")),mode="r:") as t:
            for m in t:
                if m.isfile():
                    name="components/" + m.name
                    check(name not in payload,"component path collision")
                    payload[name]=(t.extractfile(m).read(),m.mode)
        payload["evidence/diagnostic-manifest.json"]=(z.read("manifest.json"),0o644)
        payload["evidence/module-closure.json"]=(z.read("evidence/module-closure.json"),0o644)
    payload["evidence/verification.json"]=(json.dumps(verification,sort_keys=True,indent=2).encode()+b"\n",0o644)
    payload["README.txt"]=(b"Verified data-only components for the pinned Oneli CPU-display release.\n"
                           b"Not an initramfs, boot image or installer. No PID1, login, firmware, boot carrier,\n"
                           b"network-service activation or storage operation. Runtime qualification remains open.\n",0o644)
    manifest={n:{"bytes":len(v),"sha256":sha(v),"mode":f"{m:04o}"} for n,(v,m) in sorted(payload.items())}
    payload["manifest.json"]=(json.dumps(manifest,sort_keys=True,indent=2).encode()+b"\n",0o644)
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,(data,mode) in sorted(payload.items()):
            i=zipfile.ZipInfo(name,date_time=(2026,12,18,0,0,0))
            i.create_system=3
            i.external_attr=(stat.S_IFREG|mode)<<16
            i.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(i,data,compresslevel=6)
    with zip_data(out.read_bytes()) as z:
        check(set(z.namelist())==set(payload),"archive member coverage")
        for n,(data,mode) in payload.items():
            check(z.read(n)==data and stat.S_IMODE(z.getinfo(n).external_attr>>16)==mode,"archive readback: "+n)
    print("COMPONENT_BUNDLE_READBACK_PASS",len(payload),out.stat().st_size,sha(out.read_bytes()))

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("producer","diagnostics","stage","output"):p.add_argument(x,type=Path)
    a=p.parse_args()
    build(a.producer.read_bytes(),a.diagnostics.read_bytes(),a.stage.read_bytes(),a.output)
