#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check an independently supplied firmware directory against a trusted manifest.

Reads regular files only. Does not mount, discover storage, copy firmware,
start remoteproc, or modify the source.
"""
import argparse, hashlib, json, os, pathlib, re, stat

def check(directory, manifest):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("expected an ordinary supplied directory")
    if manifest.get("schema")!="oneli-adsp-firmware-hashes-v1":
        raise ValueError("wrong manifest schema")
    entries=manifest["files"]
    if not isinstance(entries,list) or not 1<=len(entries)<=256:
        raise ValueError("manifest file count")
    seen=set()
    result=[]
    for entry in entries:
        name=entry["name"]
        expected=entry["sha256"]
        size=entry["bytes"]
        if not isinstance(name,str) or not re.fullmatch(r"adsp\.(?:mdt|b[0-9]{2,3})",name) or name in seen:
            raise ValueError("invalid/duplicate firmware filename")
        if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected):
            raise ValueError("invalid digest")
        if type(size) is not int or not 0<size<=128*1024*1024:
            raise ValueError("invalid size")
        p=directory/name
        st=p.lstat()
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("firmware entry must be a regular file")
        fd=os.open(p,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as f:
            observed=os.fstat(f.fileno())
            if not stat.S_ISREG(observed.st_mode) or observed.st_size!=size:
                raise ValueError("firmware file size/type mismatch")
            actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=expected:
            raise ValueError("firmware digest mismatch")
        seen.add(name)
        result.append({"name":name,"bytes":size,"sha256":actual})
    if "adsp.mdt" not in seen:
        raise ValueError("manifest missing ADSP metadata")
    actual_names={p.name for p in directory.iterdir() if re.fullmatch(r"adsp\.(?:mdt|b[0-9]{2,3})",p.name)}
    if actual_names!=seen:
        raise ValueError("ADSP file set differs from manifest")
    return {"status":"SUPPLIED_FIRMWARE_HASHES_MATCH","files":result,
            "qualification":"File-integrity only; not provenance, filesystem mount history, signature validation, or PAS readiness."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=pathlib.Path)
    p.add_argument("manifest",type=pathlib.Path)
    a=p.parse_args()
    print(json.dumps(check(a.directory,json.loads(a.manifest.read_text())),indent=2))
