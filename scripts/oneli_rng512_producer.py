#!/usr/bin/env python3
"""Read-only accepted RNG512 producer identity and linked placement."""
import struct
import zipfile
from pathlib import Path
from types import MappingProxyType
import package_oneli_indicator_combined as led
n,v,require=led.n,led.v,led.require
KERNEL="25d4c756069c175c5bb37905d8a713cb826f741d"
RELEASE="7.3.0-rc6-g25d4c756069c"
PROJECT="46994d70778bcca5a28fec7d4eefa124c3e1a45c"
COORDINATOR="6c1c1845cd28a3a8d51e04c102427f7c622ee7c3"
PRODUCER_ID=16931975840
PRODUCER=(84888241,"7a05af79cda90dd35f5e9d3be8e80f6e850d7836bb0c9337627b4d5f2ebb3b48")
IMAGE=(37095936,"0afa6b10e1518114404dac3d40963ba4e520eef48dbac0adf352d49c3204231f")
IMAGE_HEADER=(0,37814272,10)
DTB=led.DTB
DTB_OFFSET=led.DTB_OFFSET
CONFIG=led.CONFIG
RELEASE_HASHES=MappingProxyType(dict(led.RELEASE_HASHES,**{
    "Image":IMAGE[1],
    "System.map":"563c5822b2e613c6d7980e1c4440085ba35db1ad0172b8d7661377693945b021",
    "kernel.release":"36325ed7912c74d8b0a4f13bdf37c6e4cd06627e8545894ca264a2f15ec58ad8",
    "modules.tar.zst":"307080f3768e049ac7252d7bdb6ff5cb9c4199c7c5925a03dab462b62b946109",
    "source-identity.txt":"af5b054a19a96e9fcc333f4c881002d7886d53c9b472971742a2edfdd67d0d23"}))
def check_kernel(k):
    n.pinned_bytes(k,IMAGE,"RNG512 Image")
    require(k[56:60]==b"ARM\x64" and struct.unpack_from("<QQQ",k,8)==IMAGE_HEADER,
            "RNG512 ARM64 header")
    require(b"Linux version "+RELEASE.encode()+b" " in k,"RNG512 release")
    dtb=k[DTB_OFFSET:DTB_OFFSET+DTB[0]]
    n.pinned_bytes(dtb,DTB,"RNG512 embedded DTB")
    require(k.count(dtb)==1,"template multiplicity")
def layout(raw):
    names={"_text","_end","__pi_oneli_fdt_template","__pi_oneli_fdt_template_end",
           "__pi_oneli_fdt_scratch","__pi_oneli_fdt_scratch_end",
           "__pi_oneli_fdt_output","__pi_oneli_fdt_output_end"}
    syms={}
    for line in raw.decode("ascii").splitlines():
        row=line.split()
        if len(row)==3 and row[2] in names:
            require(row[2] not in syms,"duplicate linked symbol")
            syms[row[2]]=int(row[0],16)
    require(set(syms)==names,"linked symbols")
    offsets={name:val-syms["_text"] for name,val in syms.items()}
    require(offsets["_end"]==IMAGE_HEADER[1] and
            offsets["__pi_oneli_fdt_template"]==DTB_OFFSET and
            offsets["__pi_oneli_fdt_template_end"]==DTB_OFFSET+DTB[0] and
            offsets["__pi_oneli_fdt_scratch_end"]-offsets["__pi_oneli_fdt_scratch"]==262144 and
            offsets["__pi_oneli_fdt_output_end"]-offsets["__pi_oneli_fdt_output"]==262144 and
            0<offsets["__pi_oneli_fdt_template_end"]<=offsets["__pi_oneli_fdt_scratch"]<
            offsets["__pi_oneli_fdt_scratch_end"]<=offsets["__pi_oneli_fdt_output"]<
            offsets["__pi_oneli_fdt_output_end"]<=offsets["_end"],"linked layout")
    return offsets
def producer_context(path):
    n.pinned_file(path,PRODUCER,"RNG512 producer ZIP")
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and z.testzip() is None and
                all(not x.startswith("/") and ".." not in Path(x).parts for x in names),"ZIP members/CRC")
        raw=led.base.r43.manifest(z,"release/SHA256SUMS","release/",11)
        got={line.split()[1].removeprefix("./"):line.split()[0] for line in raw.decode("ascii").splitlines()}
        require(got==RELEASE_HASHES,"RNG512 release manifest")
        logs=z.read("evidence/log-hashes.txt").decode("ascii").splitlines()
        require(len(logs)>0 and len(logs)==len({l.split()[1] for l in logs}),"producer log manifest")
        for line in logs:
            digest,name=line.split()
            require(name.startswith("evidence/") and ".." not in Path(name).parts and
                    v.sha(z.read(name))==digest,"producer evidence hash")
        require(z.read("release/kernel.release")== (RELEASE+"\n").encode() and
                z.read("evidence/kernel-sha.txt")== (KERNEL+"\n").encode() and
                z.read("evidence/project-sha.txt")== (PROJECT+"\n").encode() and
                z.read("release/source-identity.txt")==f"project={PROJECT}\nkernel={KERNEL}\ncoordinator={COORDINATOR}\n".encode(),
                "RNG512 source/release")
        k=z.read("release/Image");check_kernel(k)
        t=z.read("release/sm8475-motorola-oneli.dtb")
        require(k[DTB_OFFSET:DTB_OFFSET+DTB[0]]==t,"embedded template")
        return k,t,z.read("release/kernel.config"),layout(z.read("release/System.map"))
def producer(path):
    return producer_context(path)[0]
