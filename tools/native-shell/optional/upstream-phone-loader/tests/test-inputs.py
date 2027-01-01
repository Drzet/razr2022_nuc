#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Host-only input boundary and config-delta tests, no hardware or builds."""
import copy
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

SOURCE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE))
import check_phone_inputs as phone
spec=importlib.util.spec_from_file_location("prefix",SOURCE/"build-prefix.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def rejected(f):
    try:f()
    except ValueError:return
    raise AssertionError("negative input accepted")

with tempfile.TemporaryDirectory() as work:
    w=Path(work)
    image=w/"Image"; template=w/"template.dtb"
    b=bytearray(4096); struct.pack_into("<QQQ",b,8,0,4096,10); b[56:60]=b"ARMd";image.write_bytes(b)
    # Shape-only host hash/contract test. Full libfdt shape is checked by
    # source loader, independently covered by actual QEMU tests.
    template.write_bytes(struct.pack(">II",0xd00dfeed,40)+bytes(32))
    c={"profile":"emulator","load_base":0xa8000000,"image_max_end":0xadfff000,
       "fdt_allow_start":0xb0000000,"fdt_allow_end":0xb8000000,"kernel_pa_bits":48,
       "cma_alignment":0x200000,"entry_el":1,"psci":"hvc",
       "image_sha256":m.digest(image),"template_sha256":m.digest(template),
       "backing_assumption_acknowledged":True}
    assert m.validate_contract(c,image,template)==4096
    for edit in ({"backing_assumption_acknowledged":False},{"load_base":c["load_base"]+4096},
                 {"fdt_allow_start":c["load_base"],"fdt_allow_end":c["load_base"]+4096},
                 {"fdt_allow_end":c["fdt_allow_start"]+0x100000},{"kernel_pa_bits":63},
                 {"entry_el":2,"psci":"hvc"},{"cma_alignment":12345},
                 {"image_max_end":c["load_base"]+4096},{"image_sha256":"bad"},
                 {"template_sha256":"bad"},{"profile":"phone-source"}):
        x=c|edit;rejected(lambda:m.validate_contract(x,image,template))
    # No default phone window or active release. The accepted source profile
    # only validates explicitly acknowledged ABL placement bounds; no device test.
    p=c|{"profile":"phone-source","psci":"smc","fdt_allow_start":c["image_max_end"],
         "fdt_allow_end":0xb8000000}
    assert m.validate_contract(p,image,template)==4096
    rejected(lambda:m.validate_contract(p|{"fdt_allow_start":p["fdt_allow_start"]+4096},image,template))
    rejected(lambda:m.validate_contract(p|{"fdt_allow_end":0xb8001000},image,template))
    b[56]=0; image.write_bytes(b);rejected(lambda:m.image_size(image))
    base="CONFIG_ARM64_ONELI_FDT_TEST=y\nCONFIG_ARM64_4K_PAGES=y\nCONFIG_DMA_CMA=y\nCONFIG_IKCONFIG=y\nCONFIG_ARM64_PA_BITS=48\n# CONFIG_BOOT_CONFIG is not set\n"
    candidate=base.replace("CONFIG_ARM64_ONELI_FDT_TEST=y","# CONFIG_ARM64_ONELI_FDT_TEST is not set")
    phone.verify_config(base,candidate,p)
    for wrong in (base,candidate+"CONFIG_USB=y\n",candidate.replace("DMA_CMA=y","DMA_CMA=n"),
                  candidate.replace("PA_BITS=48","PA_BITS=40")):
        rejected(lambda:phone.verify_config(base,wrong,p))
    data=b"IKCFG_ST"+gzip.compress(candidate.encode())+b"IKCFG_ED";image.write_bytes(data)
    assert phone.embedded_config(image)==candidate
    image.write_bytes(data+data);rejected(lambda:phone.embedded_config(image))
    baseline=w/"baseline.Image"
    baseline.write_bytes(b"IKCFG_ST"+gzip.compress(base.encode())+b"IKCFG_ED")
    out=w/"next.config"
    cmd=[sys.executable,SOURCE/"make-config.py","--baseline-image",baseline,
         "--baseline-sha256",m.digest(baseline),"--out",out]
    subprocess.run(cmd,check=True)
    assert out.read_text()==candidate
    assert subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode!=0
    print("PASS: host header/hash/bounds, phone profile, IKCONFIG and sole hook-off config delta checks.")
