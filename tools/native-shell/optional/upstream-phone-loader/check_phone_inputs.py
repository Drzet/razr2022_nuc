#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline provenance/input checks for a future source-only phone prefix."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

RECIPE="46eccaf7ed0ee76dbd21c02932f74d0cc20ed2a417a08d034e5e464329757a87"
ACCEPTED="115eec612b41a186055a0dfb8795c1450c35036f3efc08045e3773586d697e59"
HOOK="CONFIG_ARM64_ONELI_FDT_TEST"

def need(ok,msg):
    if not ok: raise ValueError(msg)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def embedded_config(path):
    b=Path(path).read_bytes()
    begin=b"IKCFG_ST"; end=b"IKCFG_ED"
    need(b.count(begin)==1 and b.count(end)==1,"Image has missing/ambiguous IKCONFIG")
    i=b.index(begin)+len(begin); j=b.index(end)
    need(j>i,"Image IKCONFIG order invalid")
    return gzip.decompress(b[i:j]).decode()

def config_values(s):
    out={}
    for line in s.splitlines():
        m=re.fullmatch(r"(CONFIG_[A-Z0-9_]+)=(.+)",line)
        if m: name,val=m.groups()
        else:
            m=re.fullmatch(r"# (CONFIG_[A-Z0-9_]+) is not set",line)
            if not m: continue
            name,val=m.group(1),"n"
        need(name not in out,"duplicate config key")
        out[name]=val
    need(out,"empty config")
    return out

def verify_config(base,candidate,c):
    a,b=config_values(base),config_values(candidate)
    delta={k:(a.get(k,"n"),b.get(k,"n")) for k in a.keys()|b.keys()
           if a.get(k,"n")!=b.get(k,"n")}
    need(delta=={HOOK:("y","n")},"configuration differs beyond disabling early FDT hook")
    for k in ("CONFIG_ARM64_4K_PAGES","CONFIG_DMA_CMA","CONFIG_IKCONFIG"):
        need(b.get(k)=="y","required kernel config is absent")
    need(b.get("CONFIG_BOOT_CONFIG","n")=="n","Margay5 raw bootconfig policy must not change")
    need(int(b["CONFIG_ARM64_PA_BITS"])==c["kernel_pa_bits"],
         "contract PA cap differs from target config")
    need(c["cma_alignment"]==2<<20 and b.get("CONFIG_HUGETLB_PAGE_SIZE_VARIABLE","n")=="n",
         "not the previously reviewed 4 KiB kernel/CMA alignment")

def verify_recipe(recipe,kernel_tree):
    need(sha(recipe/"accepted")==ACCEPTED,"Margay5 accepted source list changed")
    need((recipe/"released-build").read_text().strip()==RECIPE,"not the pinned original recipe")
    res=subprocess.check_output(["python3","-I",str(recipe/"check-recipe"),"source"],text=True)
    need(f"RECIPE {RECIPE}\n" in res and re.search(r"^KERNEL [a-f0-9]{64}$",res,re.M),
         "Margay5 source recipe check failed")
    lines=(recipe/"accepted").read_text().splitlines()
    need(len(lines)==50,"unexpected accepted source inventory")
    for line in lines:
        expected,rel=line.split(" ",1)
        f=(kernel_tree/rel).resolve()
        need(f.is_relative_to(kernel_tree.resolve()),"source path left kernel checkout")
        data=f.read_bytes()
        blob=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
        need(blob==expected,"accepted Margay5 source blob mismatch: "+rel)

def verify_receipt(path,c,image,template):
    r=json.loads(path.read_text())
    need(r=={"recipe":RECIPE,"contract":c,"image_sha256":sha(image),
             "template_sha256":sha(template),"scope":"source checks only, not a release"},
         "local checked-inputs receipt does not match source inputs")

def check(a):
    c=json.loads(Path(a.contract).read_text())
    # Reuse the exact local header/geometry guard before reading other inputs.
    # build-prefix.py has a hyphen; load a local module without running main.
    import importlib.util
    spec=importlib.util.spec_from_file_location("prefix",Path(__file__).with_name("build-prefix.py"))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    image,template=Path(a.image),Path(a.template)
    m.validate_contract(c,image,template)
    need(c["profile"]=="phone-source","checked receipt reserved for phone-source profile")
    need(sha(a.baseline_image)==a.baseline_image_sha256 and sha(a.baseline_dtb)==a.baseline_dtb_sha256,
         "baseline local reference digest mismatch")
    need(sha(a.baseline_dtb)==sha(template),"compiled native board tree differs from known Margay5 DTB")
    verify_config(embedded_config(a.baseline_image),embedded_config(image),c)
    verify_recipe(Path(a.recipe).resolve(),Path(a.kernel_tree).resolve())
    nm=subprocess.check_output([a.cross+"nm",a.vmlinux],text=True)
    need(not re.search(r"\b(?:__pi_)?oneli_fdt_(?:test_|template|scratch|output)",nm),
         "in-kernel FDT hook symbols remain")
    sections=subprocess.check_output([a.cross+"readelf","-SW",a.vmlinux],text=True)
    need(".init.oneli_fdt" not in sections and ".data.oneli_fdt" not in sections,
         "in-kernel FDT adapter sections remain")
    # Match the original ARM64 Image make rule. This is a local conversion
    # and checksum comparison of supplied build products, not a build.
    with tempfile.TemporaryDirectory() as work:
        temp=Path(work)/"Image"
        subprocess.run([a.cross+"objcopy","-O","binary","-R",".note","-R",".note.gnu.build-id",
                        "-R",".comment","-S",a.vmlinux,str(temp)],check=True)
        need(sha(temp)==sha(image),"supplied inner Image is not generated from vmlinux")
    row={"recipe":RECIPE,"contract":c,"image_sha256":sha(image),
         "template_sha256":sha(template),"scope":"source checks only, not a release"}
    with Path(a.receipt).open("x") as f: json.dump(row,f,indent=2)
    print("PASS: local source inputs checked; not a phone trial or release.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("contract","image","template","baseline-image","baseline-dtb","recipe",
              "kernel-tree","vmlinux","receipt","baseline-image-sha256","baseline-dtb-sha256"):
        p.add_argument("--"+n,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    try: check(p.parse_args())
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        raise SystemExit("STOP: "+str(e)) from e

if __name__=="__main__": main()
