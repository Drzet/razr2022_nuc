#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import hashlib, importlib.util, json, pathlib, subprocess, tempfile
here=pathlib.Path(__file__).resolve().parent
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,here/file)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
fw=load("fw","check-firmware.py")
stage=load("stage","stage-modules.py")
def reject(f):
    try:f()
    except (ValueError,FileNotFoundError):return
    raise AssertionError("unexpected acceptance")
with tempfile.TemporaryDirectory() as tmp:
    d=pathlib.Path(tmp); fwdir=d/"firmware";fwdir.mkdir()
    data=b"synthetic only"
    entry={"name":"adsp.mdt","bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
    manifest={"schema":"oneli-adsp-firmware-hashes-v1","files":[entry]}
    p=fwdir/"adsp.mdt";p.write_bytes(data)
    assert fw.check(fwdir,manifest)["status"]=="SUPPLIED_FIRMWARE_HASHES_MATCH"
    p.write_bytes(b"changed")
    reject(lambda:fw.check(fwdir,manifest))
    p.unlink()
    reject(lambda:fw.check(fwdir,manifest))
    target=d/"target";target.write_bytes(data);p.symlink_to(target)
    reject(lambda:fw.check(fwdir,manifest))
    p.unlink();p.write_bytes(data)
    (fwdir/"adsp.b00").write_bytes(data)
    reject(lambda:fw.check(fwdir,manifest))
    reject(lambda:fw.check(fwdir,{"schema":manifest["schema"],"files":[dict(entry,name="../adsp.mdt")]}))
    p=d/"bad.tar.zst";p.write_bytes(b"bogus")
    c=d/"closure.json";c.write_text("{}")
    dst=d/"stage"
    r=subprocess.run(["python3",str(here/"stage-modules.py"),str(p),str(c),str(dst)],capture_output=True)
    assert r.returncode!=0 and not dst.exists()
    print("FIRMWARE_FIXTURES_PASS matching, changed, missing, symlink, unlisted segment, invalid name; wrong archive rejected without destination")
mount=load("mount","audit-mount.py")
line="10 9 1:1 / /fixture ro - ext4 mock-source ro,norecovery"
assert "MOUNT_OPTIONS_EVIDENCE_PASS" in mount.audit(line,"/fixture","mock-source")
for bad in (line.replace("ro,norecovery","rw,norecovery"),line.replace("ro,norecovery","ro"),line.replace("mock-source","wrong"),line+"\n"+line,""):
    reject(lambda:mount.audit(bad,"/fixture","mock-source"))
print("MOUNT_EVIDENCE_FIXTURES_PASS ro/no-recovery evidence, writable, missing option, wrong source, ambiguous and absent")
