#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Compile/link a source-review prefix ELF only. It never creates boot.img."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
PREFIX=2<<20
PAGE=4096
MAX_DTB=256<<10
MAX_IMAGE=96<<20
ADAPTER_HASHES={
    "src/dtc/libfdt/fdt.c":"3cbcd38b08f16025a81086dbf24fb920fb752435dcb9d852595d407b1d09dd9e",
    "src/dtc/libfdt/fdt.h":"60269146c0f49a3da5e260763f4c59ff3257bc1ca01d0b11784ded6d2cb07492",
    "src/dtc/libfdt/fdt_addresses.c":"11ac9fb9f20f798483bc1e9e2835b79ef110e55ed7114e20337e59a1b6f4125f",
    "src/dtc/libfdt/fdt_check.c":"17475451c6fece9b27097b3a3709540299e2316ca33a1c37605b97230ff31c7e",
    "src/dtc/libfdt/fdt_empty_tree.c":"f3cdbfa1bcc86cc841544fee5a16c2f66a4da86b1065eaadab9700addb858369",
    "src/dtc/libfdt/fdt_overlay.c":"7090d1ecd02dcb31c34e300ee2c7ca5d6bdd031cd913d8275670c6d817c14a0e",
    "src/dtc/libfdt/fdt_ro.c":"69e99486680db4aa7abc9e8a4bc64025084e84f1fb565f6efe8a9246f61fd936",
    "src/dtc/libfdt/fdt_rw.c":"dd7c00cd8c23638a934b20f902ac94dbd75c752455549f55b6a7baf30d51daea",
    "src/dtc/libfdt/fdt_strerror.c":"4a1de9eb7eadefe07cfe53c238785aa9bdd54e5387903c2faa7e42006027c137",
    "src/dtc/libfdt/fdt_sw.c":"e9d193f023880f4359c3ed9954d678b51a87b1d66b783318a9d69a8122378122",
    "src/dtc/libfdt/fdt_wip.c":"a26966b2d991b432473f5c7f6740a3db97ae51313da0ad9eba56048d56c06c73",
    "src/dtc/libfdt/libfdt.h":"86426da9fde87efb0ee21d026eab526f93ca567bb18dbf7ab6f2a600d519a232",
    "src/dtc/libfdt/libfdt_env.h":"273bb264cacd60bb005cfa558bee084558469b9107eaf40d7e1362571ed1bc94",
    "src/dtc/libfdt/libfdt_internal.h":"7c29a6e30115cdd0a30fb4014c7674ead0d4bd39b9989bed46acb4f838bbd4e8",
    "src/oneli-fdt-status.h":"ed790fce6fbb1771b4f6b8f998c1bc0bcb58a4cc8fb08ed92fb55c6c1c73b21a",
    "src/oneli-fdt-test.h":"8d0ad56538e75f740a986145092fb456a0821cb22076892fd220b7ce96641234",
}
LIBS="fdt fdt_ro fdt_rw fdt_wip fdt_addresses fdt_check fdt_sw fdt_empty_tree fdt_strerror".split()

def require(ok,why):
    if not ok: raise ValueError(why)

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def image_size(image):
    n=image.stat().st_size
    require(64<=n<=MAX_IMAGE,"invalid Image file length")
    with image.open("rb") as f: h=f.read(64)
    off,size,flags=struct.unpack_from("<QQQ",h,8)
    require(h[56:60]==b"ARMd" and off==0 and flags==10,
            "require movable little-endian 4K ARM64 Image with text_offset=0")
    require(n<=size<=MAX_IMAGE-PREFIX and not size%PAGE,
            "Image declared footprint is invalid or exceeds review size cap")
    return size

def dtb_check(p):
    b=p.read_bytes()
    require(40<=len(b)<=MAX_DTB and struct.unpack_from(">II",b)==(0xd00dfeed,len(b)),
            "template must be an exact bounded DTB")
    return b

def validate_contract(c,image,template):
    fields={"profile","load_base","image_max_end","fdt_allow_start","fdt_allow_end",
            "kernel_pa_bits","cma_alignment","entry_el","psci","image_sha256","template_sha256",
            "backing_assumption_acknowledged"}
    require(set(c)==fields,"wrong contract keys")
    require(c["backing_assumption_acknowledged"] is True,
            "no independently acknowledged physical backing/entry assumption")
    profile=c["profile"]
    require(profile in ("emulator","phone-source"),"invalid build profile")
    v=[c[k] for k in ("load_base","image_max_end","fdt_allow_start","fdt_allow_end")]
    require(all(type(x) is int and 0<x<=1<<32 and not x%PAGE for x in v),
            "initial review supports low-RAM page-aligned bounds only")
    base,end,start,stop=v
    require(not base%PREFIX and base<end and start<stop and stop-start<=2<<20,
            "invalid aligned wrapper or source window")
    require(end<=start or stop<=base,"approved wrapper and source windows overlap")
    size=image_size(image)
    require(size+PREFIX<=end-base,"entire serialized outer footprint exceeds review window")
    require(type(c["kernel_pa_bits"]) is int and 32<=c["kernel_pa_bits"]<=52,
            "invalid target kernel PA cap")
    align=c["cma_alignment"]
    require(type(align) is int and align>=PAGE and align<=1<<30 and not align&(align-1),
            "invalid kernel CMA minimum alignment")
    require(type(c["entry_el"]) is int and c["entry_el"] in (1,2) and c["psci"] in ("smc","hvc") and
            not(c["entry_el"]==2 and c["psci"]=="hvc"),"unsupported entry/PSCI contract")
    if profile=="phone-source":
        require(c["entry_el"]==1 and c["psci"]=="smc","phone source expects observed EL1/SMC")
        # Historical coordinates already documented in #177; no default.
        # Restrict the first experimental source profile to this evidence,
        # not all /proc/iomem RAM or a dynamically discovered address.
        require(base==0xa8000000 and end<=0xadfff000 and
                0xb6b06000<=start<stop<=0xb6ba2000,
                "phone-source window exceeds historical review boundaries")
    require(digest(image)==c["image_sha256"] and digest(template)==c["template_sha256"],
            "local input hash mismatch")
    dtb_check(template)
    return size

def verify_adapter(adapter):
    manifest={}
    for line in (adapter/"SHA256SUMS").read_text().splitlines():
        h,n=line.split("  ",1); manifest[n.removeprefix("./")]=h
    names=["src/oneli-fdt-test.h","src/oneli-fdt-status.h"]
    names+=["src/dtc/libfdt/"+name+".c" for name in LIBS]
    names+=["src/dtc/libfdt/"+name for name in ("fdt.h","libfdt.h","libfdt_env.h","libfdt_internal.h")]
    for n in names:
        h=digest(adapter/n)
        require(h==manifest.get(n),"reviewed adapter/libfdt source checksum mismatch")
        require(h==ADAPTER_HASHES.get(n),"adapter/libfdt differs from pinned accepted source")

def build(args):
    image,template,adapter,out=(Path(p).resolve() for p in (args.image,args.template,args.adapter,args.out))
    c=json.loads(Path(args.contract).read_text())
    size=validate_contract(c,image,template)
    if c["profile"]=="phone-source":
        from check_phone_inputs import verify_receipt
        require(args.checked_inputs,"phone-source requires local checked-inputs receipt")
        verify_receipt(Path(args.checked_inputs),c,image,template)
        require(args.expect_cache is None,"cache expectation instrumentation is emulator-only")
    verify_adapter(adapter)
    out.mkdir(parents=True,exist_ok=False)
    (out/"template.dtb").write_bytes(template.read_bytes())
    vals={"LOAD_BASE":c["load_base"],"IMAGE_MAX_END":c["image_max_end"],
          "FDT_ALLOW_START":c["fdt_allow_start"],"FDT_ALLOW_END":c["fdt_allow_end"],
          "ENTRY_EL":c["entry_el"]*4,"PSCI_HVC":int(c["psci"]=="hvc"),
          "KERNEL_PA_BITS":c["kernel_pa_bits"],"CMA_ALIGNMENT":c["cma_alignment"]}
    if args.expect_cache is not None: vals["TEST_EXPECT_C"]=args.expect_cache
    (out/"contract.h").write_text("".join(f"#define {k} {v}\n" for k,v in vals.items()))
    cc=args.cross+"gcc"; ld=args.cross+"ld"; readelf=args.cross+"readelf"; objcopy=args.cross+"objcopy"
    flags=["-Os","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-pic",
           "-fno-pie","-mgeneral-regs-only","-mstrict-align","-ffunction-sections","-fdata-sections",
           "-I",str(out),"-I",str(adapter/"src"),"-I",str(adapter/"src/dtc/libfdt")]
    objects=[]
    sources=[HERE/"src/entry.S",HERE/"src/phone-select.c"]
    sources += [adapter/"src/dtc/libfdt"/(n+".c") for n in LIBS]
    for src in sources:
        obj=out/(src.stem+".o")
        subprocess.run([cc,*flags,"-c",str(src),"-o",str(obj)],cwd=out,check=True)
        objects.append(str(obj))
    elf=out/"prefix.elf"
    subprocess.run([ld,"-T",str(HERE/"src/link.ld"),"--gc-sections",
                    "--defsym",f"INNER_SIZE={size}",*objects,"-o",str(elf)],check=True)
    rel=subprocess.check_output([readelf,"-r",str(elf)],text=True)
    require("There are no relocations in this file." in rel,"unexpected ELF relocations")
    # Validate the exact serialized prefix header, but deliver only ELF
    # for inspection. No wrapper or Android/flash image in phone-source.
    with tempfile.TemporaryDirectory(dir=out) as w:
        raw=Path(w)/"prefix.bin"
        subprocess.run([objcopy,"-O","binary",str(elf),str(raw)],check=True)
        b=raw.read_bytes()
        require(64<=len(b)<PREFIX and b[56:60]==b"ARMd" and
                struct.unpack_from("<QQQ",b,8)==(0,size+PREFIX,10),
                "invalid outer header/serialized prefix")
    print("PASS: source prefix ELF compiled, no relocations; no boot image produced.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image",required=True);p.add_argument("--template",required=True)
    p.add_argument("--contract",required=True);p.add_argument("--out",required=True)
    p.add_argument("--adapter",default=str(HERE.parent/"upstream-fdt-loader"))
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    p.add_argument("--checked-inputs")
    p.add_argument("--expect-cache",type=int,choices=(0,1))
    try: build(p.parse_args())
    except (ValueError,OSError,subprocess.CalledProcessError,KeyError,TypeError) as e:
        raise SystemExit("STOP: "+str(e)) from e

if __name__=="__main__": main()
