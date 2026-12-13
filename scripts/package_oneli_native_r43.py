#!/usr/bin/env python3
"""Round 43: exact accepted native Image and actual-release PID 1.

Only the original Test 5 archive recipe is exposed. Stock bytes stay local.
No downloads, device access, signing, or firmware output. No pin overrides.
"""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import struct
import sys
import zipfile

import package_oneli_v4 as v
from oneli_v4_ramdisk import require, static_init

KERNEL_SHA="87a3382fb72119e68536469e615ea9bc8d94f3e0"
PROJECT_SHA="749d4adb668eebbef467bf473b148c7db19f88fd"
COORDINATOR_SHA="6826cea0ba7b824df454936af2fa1aa8c51481ea"
USERSPACE_SHA="34738cd0963c9adb653ed0d96f08b5f31605cdd9"
TESTED_SHA="b5d8a35e7f31be2e8cdd81ea4b85fba6a9015409"
KZIP="a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279"
UZIP="3fb7a12262f4941f61603986a1eb5fd0055395e8e7b3a008938a9b4cd60a80f9"
IMAGE="f5ff647bbea02133103d72c0e81220296d6e893438c09f01f6f28825422b71dd"
INIT="c31e90e6a082360f543040aeacb7f981a66257bec2c5c196f67e4a7444b37327"
RELEASE="7.3.0-rc6-g87a3382fb721"
TEST5_INIT="a34a8e7b32c6864455907c16abb8df819bf12e874e7acbf22239610739056da6"
TEST5_SIZE=36502016
TEST5_RAMDISK=300049
TEST5_OFFSET=36507648
TEST5_MEMBERS=21
TEST5_METADATA=19
SOURCE_ID=("project="+PROJECT_SHA+"\nkernel="+KERNEL_SHA+"\ncoordinator="+COORDINATOR_SHA+"\n").encode()
def hashfile(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def check_archive(path,digest,count):
    require(hashfile(path)==digest,"accepted ZIP SHA-256 mismatch: "+path.name)
    z=zipfile.ZipFile(path)
    try:
        require(len(z.namelist())==count==len(set(z.namelist())) and z.testzip() is None,
                "ZIP members/CRC")
    except BaseException:
        z.close();raise
    return z
def manifest(z,name,prefix,count):
    rows=z.read(name).decode("ascii").splitlines()
    require(len(rows)==count,"checksum count "+name)
    seen=set()
    for row in rows:
        digest, member=row.split(None,1)
        member=member.removeprefix("./")
        require(member not in seen and not member.startswith("/") and ".." not in Path(member).parts,
                "checksum member path "+member)
        seen.add(member)
        require(v.sha(z.read(prefix+member))==digest,"checksum mismatch "+member)
    return z.read(name)

class Native:
    release=RELEASE
    def __init__(self,kernel,init):
        self.kernel=kernel
        self.check_kernel(kernel)
        self.check_init(init)
        self.tool_sha=v.sha(Path(__file__).read_bytes())
        self.tool_name=Path(__file__).name
    @staticmethod
    def check_kernel(kernel):
        require(len(kernel)==37091840 and v.sha(kernel)==IMAGE,"wrong accepted native Image digest or length")
        require(kernel[56:60]==b"ARM\x64" and struct.unpack_from("<Q",kernel,16)[0]==37814272,
                "native ARM64 Image header")
        require(b"Linux version "+RELEASE.encode()+b" " in kernel,"native kernel release mismatch")
    @staticmethod
    def check_init(init):
        require(len(init)==532320 and v.sha(init)==INIT,"wrong actual-release init digest or length")
        static_init(init)
        require(RELEASE.encode()+b"\0" in init and b"oneli-round40-fixture-not-a-kernel" not in init,
                "PID1 release mismatch")
    @staticmethod
    def check_template(t):
        k,r=t["sections"][1:3]
        require(t["stock_header_compared"] and k["bytes"]==TEST5_SIZE and k["sha256"]==v.IMAGE
                and r["offset"]==TEST5_OFFSET and r["bytes"]==TEST5_RAMDISK,
                "Test 5 historical kernel/ramdisk identity")
        require(t["generic"]["init_sha256"]==TEST5_INIT and len(t["generic"]["members"])==TEST5_MEMBERS
                and len(t["other_metadata_delta"])==TEST5_METADATA,
                "Test 5 reviewed init/member/metadata identity")
    @staticmethod
    def identity():
        return dict(round=43,kernel=KERNEL_SHA,project=PROJECT_SHA,kernel_artifact=16652458123,
                    kernel_zip_sha256=KZIP,image_sha256=IMAGE,release=RELEASE,
                    userspace=USERSPACE_SHA,userspace_tested=TESTED_SHA,
                    userspace_artifact=16666361769,userspace_zip_sha256=UZIP,init_sha256=INIT)
def extract_accepted(kpath,upath,out):
    with check_archive(kpath,KZIP,47) as k,check_archive(upath,UZIP,28) as u:
        km=manifest(k,"release/SHA256SUMS","release/",9)
        manifest(u,"SHA256SUMS","",7)
        manifest(u,"source-sha256.txt","source/",6)
        release=(RELEASE+"\n").encode()
        require(k.read("release/source-identity.txt")==SOURCE_ID and
                k.read("evidence/kernel-sha.txt")== (KERNEL_SHA+"\n").encode() and
                k.read("evidence/project-sha.txt")== (PROJECT_SHA+"\n").encode(),
                "producer source identity")
        require(u.read("tested-sha.txt")== (TESTED_SHA+"\n").encode(),
                "consumer tested source identity")
        require(k.read("release/kernel.release")==u.read("producer/kernel.release")==
                u.read("expected-release.txt")==release,"producer/consumer release mismatch")
        require(u.read("producer/SHA256SUMS")==km and
                u.read("producer/source-identity.txt")==SOURCE_ID and
                u.read("producer/producer-zip-sha256.txt").decode().split()[0]==KZIP,
                "consumer producer binding mismatch")
        require(u.read("expected-release.h")==b'#define EXPECTED_RELEASE "'+release[:-1]+b'"\n',
                "consumer release header mismatch")
        kernel,init=k.read("release/Image"),u.read("init")
        require(stat.S_IMODE(u.getinfo("init").external_attr>>16)==0o755,"init archive mode")
        Native(kernel,init)
        out.mkdir(mode=0o700,exist_ok=False)
        (out/"Image").write_bytes(kernel)
        (out/"init").write_bytes(init)
        (out/"accepted.json").write_text(json.dumps(Native.identity(),indent=2,sort_keys=True)+"\n")
def pack(inputs,out,payload,aosp):
    kernel=v.read(payload/"Image")
    init=v.read(payload/"init",16<<20)
    n=Native(kernel,init)
    require(json.loads((payload/"accepted.json").read_text())==n.identity(),"bundle identity mismatch")
    args=argparse.Namespace(command="pack",inputs=inputs,image=None,init=payload/"init",
                            init_sha256=INIT,aosp=aosp,out=out)
    first=v.process(args,native=n)
    args.command="verify"
    args.candidate=out/v.OUTPUT
    second=v.process(args,native=n)
    require(first==second==json.loads((out/"manifest.json").read_text()),
            "saved candidate/manifest verification mismatch")
    return first
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    try:
        result=pack(a.inputs.resolve(),a.out.resolve(),root/"payload",root/"aosp")
    except (ValueError,OSError) as exc:p.error(str(exc))
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":main()
