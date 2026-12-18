#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline staging of the unchanged, verified kernel module tree.

Never accesses a device, inserts a module, or changes the running system.
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import struct
import re
import subprocess
import tarfile
import tempfile

RELEASE = "7.3.0-rc6-dpdiag-g6ae444199945"
KERNEL = "6ae444199945eae07c5e3dccec9b9e6ed33e8dd1"
EXPECTED = "bce36c9ca3db9578b17e69aefb77510255eedc5b5f71ad048485e4e7b2bf2c5b"
PREFIX = pathlib.PurePosixPath("lib/modules") / RELEASE

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def demand(ok, why):
    if not ok:
        raise ValueError(why)

def unpack(archive, dst):
    seen = set()
    records = []
    skipped = []
    with subprocess.Popen(["zstd", "-dc", str(archive)], stdout=subprocess.PIPE) as proc:
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
                for member in tar:
                    name = pathlib.PurePosixPath(member.name)
                    demand(not name.is_absolute() and ".." not in name.parts, "unsafe path")
                    demand(name == PREFIX or name.is_relative_to(PREFIX) or (name in PREFIX.parents and member.isdir()), "unexpected release/path")
                    demand(name not in seen, "duplicate member")
                    seen.add(name)
                    if member.issym() and name == PREFIX/"build":
                        skipped.append(str(name))
                        continue
                    p = dst.joinpath(*name.parts)
                    if member.isdir():
                        p.mkdir(parents=True, exist_ok=True)
                        p.chmod(0o755)
                        continue
                    demand(member.isfile(), "unsupported member type")
                    p.parent.mkdir(parents=True, exist_ok=True)
                    with tar.extractfile(member) as src, p.open("xb") as out:
                        shutil.copyfileobj(src, out)
                    p.chmod(0o644)
                    demand(p.stat().st_size == member.size, "size mismatch")
                    records.append({"path":str(name),"bytes":member.size,"sha256":digest(p)})
            proc.stdout.read()
            demand(proc.wait()==0, "decompression failed")
        except BaseException:
            proc.kill()
            proc.wait()
            raise
    return sorted(records,key=lambda x:x["path"]), skipped

def validate(dst, records, closure):
    root = dst / PREFIX
    bypath = {r["path"]:r for r in records}
    for r in records:
        p = dst/r["path"]
        demand(p.is_file() and not p.is_symlink() and p.stat().st_size == r["bytes"] and digest(p)==r["sha256"], "staged byte mismatch")
    dep = {}
    for line in (root/"modules.dep").read_text().splitlines():
        name, rest = line.split(":",1)
        demand(name not in dep, "duplicate dependency")
        dep[name] = rest.split()
    names = {name for name in dep}
    actual = {str(p.relative_to(root)) for p in root.rglob("*.ko")}
    demand(names==actual,"module index/file set mismatch")
    for name in sorted(actual):
        p=root/name
        with p.open("rb") as f: h=f.read(20)
        demand(h[:6]==b"\x7fELF\x02\x01" and len(h)==20 and struct.unpack_from("<HH",h,16)==(1,183),"not AArch64 relocatable: "+name)
        info=subprocess.check_output(["readelf","-p",".modinfo",str(p)])
        v=re.findall(rb"\bvermagic=(.*)",info)
        demand(len(v)==1 and v[0].split()[0]==RELEASE.encode() and b"aarch64" in v[0].split(),"vermagic mismatch: "+name)
    for deps in dep.values():
        demand(set(deps)<=names,"missing dependency")
    demand(digest(root/"modules.dep")==closure["modules_dep_sha256"],"module index mismatch")
    for m in closure["modules"]:
        r = bypath.get(str(PREFIX/m["path"]))
        demand(r is not None and r["sha256"]==m["sha256"] and r["bytes"]==m["bytes"],"closure byte mismatch")
    return len(actual)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=pathlib.Path)
    p.add_argument("closure",type=pathlib.Path)
    p.add_argument("destination",type=pathlib.Path)
    a=p.parse_args()
    demand(digest(a.archive)==EXPECTED,"wrong producer archive")
    closure=json.loads(a.closure.read_text())
    demand(closure["release"]==RELEASE and closure["kernel"]==KERNEL and closure["modules_archive_sha256"]==EXPECTED,"closure identity mismatch")
    dst=a.destination.absolute()
    demand(not dst.exists() and not dst.is_symlink(),"destination must be new")
    demand(dst.parent.is_dir(),"destination parent missing")
    with tempfile.TemporaryDirectory(dir=dst.parent,prefix=".dock-stage-") as tmp:
        work=pathlib.Path(tmp)/"staged"
        work.mkdir()
        records, skipped=unpack(a.archive,work)
        count=validate(work,records,closure)
        report={"schema":"oneli-module-stage-v1","release":RELEASE,"kernel":KERNEL,"producer_modules_sha256":EXPECTED,
                "module_count":count,"file_count":len(records),"verified_closure_count":len(closure["modules"]),"omitted_nonruntime_symlinks":skipped,"files":records}
        (work/"module-stage-manifest.json").write_text(json.dumps(report,indent=2)+"\n")
        work.rename(dst)
    print(f"MODULE_STAGE_PASS {count} modules, {len(records)} files, {len(closure['modules'])} dock closure members")

if __name__=="__main__":
    main()
