#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Synthetic fixtures for the exact host selector and capture binding.
All addresses/bootargs/initrd bytes below are invented test values.
"""
import copy
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from unittest.mock import patch

import run_oneli_descriptor_selector as r
from native_run import evidence,recovered_fixture,make_fdt,num,string,cells,CH,RM,MEM,HEADER
from chosen_discard_fixture import full
from loader_candidate import REGION,TEXT,TYPE


def image_fixture(root,kernel):
    """Full manifest check using synthetic init/modules, actual public kernel.
    Never creates an image with an enabled consumer.
    """
    d,v,rd=r.d,r.v,r.rd
    # Structurally inert ELF fixture. No executable production code.
    def elf():
        return b"\x7fELF"+bytes(1020)
    init=elf()
    mods={k:("fixture-"+k).encode() for k in d.MODULES}
    pin=lambda b:(len(b),r.sha(b))
    data=bytearray()
    data+=d.record(".",0o40755,1)
    data+=d.record("init",0o100755,2,init)
    for i in range(19):
        data+=d.record("dir"+str(i),0o40755,3+i)
    data+=d.record(d.ROOT,0o40700,22,links=2)
    for i,(name,mod) in enumerate(mods.items()):
        data+=d.record(d.ROOT+"/"+name,0o100400,23+i,mod)
    data+=d.record("TRAILER!!!",0,0)
    raw=bytes(data)
    ram=rd.compress(raw)
    header=bytearray(4096)
    header[:8]=b"ANDROID!"
    struct.pack_into("<II",header,8,len(kernel),len(ram))
    struct.pack_into("<I",header,20,1584)
    struct.pack_into("<I",header,40,4)
    header[44:44+len(b"fixture=1")]=b"fixture=1"
    image=bytes(header)+v.padded(kernel,4096)+v.padded(ram,4096)
    im=root/"fixture.img";mf=root/"fixture.json"
    im.write_bytes(image)
    report,_,_,_=v.split(image)
    report["release"]=r.RELEASE
    report.pop("cmdline",None)
    with patch.object(r,"IMAGE_PIN",pin(image)),patch.object(d,"INIT",pin(init)), \
         patch.object(d,"MODULES",{k:pin(x) for k,x in mods.items()}), \
         patch.object(d,"check_init",lambda b:r.need(b==init,"fixture_init")), \
         patch.object(d,"check_module",lambda k,b:r.need(b==mods[k],"fixture_module")):
        ident={"kernel":r.KERNEL,"release":r.RELEASE,"producer":r.base.PRODUCER_ID,
               "producer_zip_sha256":r.base.PRODUCER[1],"config_sha256":r.base.CONFIG,
               "dtb_sha256":r.base.DTB[1],"image_sha256":r.base.IMAGE[1],
               "descriptor_source":d.SOURCE,"identity_review":d.IDENTITY_REVIEW,
               "init_bytes":d.INIT[0],"init_sha256":d.INIT[1],"marker":d.MARKER.decode(),
               "module_archive_sha256":d.MODULE_ARCHIVE,
               "modules":[dict(name=k,bytes=p[0],sha256=p[1]) for k,p in d.MODULES.items()],
               "stock_archive_sha256":d.n.STOCK_ARCHIVE[1],
               "partners":{k:dict(bytes=p[0],sha256=p[1]) for k,p in d.n.PRIVATE.items()},
               "old_packager_blob":d.BASE_BLOB,"old_packager_sha256":d.BASE_SHA}
        m=dict(output=report,status="PASS",private_in_house_only=True,private_unsigned=True,
               runtime_validated=False,independent_unpack="pass",
               independent_record_validation="pass",independent_libarchive="pass",
               unchanged_non_init_records=20,added_records=4,accepted_inputs=ident,
               wrapper_sha256=r.sha(Path(d.__file__).read_bytes()))
        mf.write_text(json.dumps(m))
        assert r.image_context(im,mf,kernel)==(ram,b"fixture=1\0",len(raw))
        print("PASS full synthetic image/header/manifest/archive context")
        for key,value in (("runtime_validated",True),("added_records",5),
                          ("wrapper_sha256","0"*64),("accepted_inputs",{}),("output",{})):
            mf.write_text(json.dumps(dict(m,**{key:value})))
            try:r.image_context(im,mf,kernel)
            except r.Gate:pass
            else:raise AssertionError(key)
            print("PASS reject synthetic manifest",key)
        mf.write_text(json.dumps(m))
        im.write_bytes(image[:-1]+bytes([image[-1]^1]))
        try:r.image_context(im,mf,kernel)
        except r.Gate as e:assert str(e)=="input_identity"
        else:raise AssertionError("image mutation")
        print("PASS reject synthetic image mutation")


def main():
    kernel,dtc,archive,stock,report=map(Path,sys.argv[1:])
    image,template,bits,cma,layout=r.producer(archive)
    print("PASS retained producer identity, actual config and linked placement spans",bits,cma,layout["_end"])
    assert r.blob(Path(r.d.__file__).read_bytes())==r.DESCRIPTOR_BLOB
    rows,_=evidence(stock,kernel)
    base,_=recovered_fixture(rows,report)
    base["/ddr-regions"]["region0"]=REGION
    base[CH]["mmi,bootconfig"]=TEXT
    base[MEM]["ddr_device_type"]=TYPE
    full(base)
    # Synthetic placements deliberately separate from real input.
    text=0xa8000000
    x0=0xab000000
    start=0x100200000
    vendor=b"synthetic-vendor"
    generic=b"synthetic-generic"
    loaded=vendor+generic
    end=start+len(loaded)
    base[CH]["linux,initrd-start"]=num(start)
    base[CH]["linux,initrd-end"]=num(end)
    base[CH]["bootargs"]=string("rdinit=/init fixture=synthetic")
    # Only for fixtures: production initrd bytes are not available.
    def context(raw):
        return dict(schema=r.SCHEMA,capture_kind="actual-pre-selector-entry",
                    capture_reference="SYNTHETIC ONLY",image_sha256=r.IMAGE_PIN[1],
                    entry_fdt_sha256=r.sha(raw),loaded_kernel_sha256=r.base.IMAGE[1],
                    loaded_initrd_sha256=r.sha(loaded),
                    selector_bootargs_sha256=r.sha(base[CH]["bootargs"]),
                    kernel_text_pa=hex(text),fdt_x0_pa=hex(x0),
                    id_aa64mmfr0_el1="0x5",initrd_start_pa=hex(start),initrd_end_pa=hex(end))
    def enc(c):return json.dumps(c).encode()
    checks=0
    def reject(label,reason,fn):
        nonlocal checks
        try:fn()
        except r.Gate as e:assert str(e)==reason,(label,str(e))
        else:raise AssertionError(label)
        checks+=1
        print("PASS reject",label)
    with tempfile.TemporaryDirectory(prefix="synthetic-selector-") as td:
        work=Path(td); native=work/"template";native.write_bytes(template)
        image_fixture(work,image)
        f=work/"source"
        raw=make_fdt(base,[HEADER]);f.write_bytes(raw)
        c=context(raw)
        # Exact same source/header, normal and ASan/UBSan.
        results=[]
        for mode in ("normal","sanitize"):
            b=work/mode;b.mkdir()
            exe=r.compile_probe(kernel,dtc,b,sanitize=mode=="sanitize")
            meta=r.inspect(exe,f)
            assert meta["valid"] and meta["identity"] and meta["metadata_shape"] and meta["metadata_keys"]
            assert r.args_bytes(meta)==base[CH]["bootargs"]
            place,validation=r.validate_capture(enc(c),raw,meta,loaded,generic,vendor,bits,layout)
            assert validation["loaded_initrd_bytes"]==len(loaded)
            assert place==(text,text+layout["_end"],x0,x0+r.MAX_DT,r.phys_limit(5,bits))
            result=r.replay(exe,native,f,place,cma,layout)
            assert (result["status"],result["valid"],result["reason"],result["site"])==(1,1,0,0),result
            assert f.read_bytes()==raw
            results.append(result)
            print("PASS",mode,"exact selected host transaction; source file unchanged")
            # Each fixture rebinds the real bytes, not a projected edited input.
            cases=[
                ("identity",lambda n:n["/"].update({"qcom,board-id":cells(0,0)}),(4,1,0,0)),
                ("ddr",lambda n:n["/ddr-regions"].update(region0=b"x"),(9,1,3,0)),
                ("unknown-key",lambda n:n[CH].update({"fixture,unknown":b""}),(6,1,0,2)),
                ("forbidden-args",lambda n:n[CH].update(bootargs=string("mem=1")),(6,1,0,6)),
                ("memory",lambda n:n[MEM].pop("reg"),(5,1,0,0)),
                ("reservation",lambda n:n.update({RM+"/fixture-conflict":{"reg":num(text,4096)}}),(8,1,0,0)),
            ]
            for label,edit,expected in cases:
                n=copy.deepcopy(base);edit(n)
                payload=make_fdt(n,[HEADER]);f.write_bytes(payload)
                m=r.inspect(exe,f);ctx=context(payload)
                ctx["selector_bootargs_sha256"]=r.sha(n[CH]["bootargs"])
                p,_=r.validate_capture(enc(ctx),payload,m,loaded,generic,vendor,bits,layout)
                got=r.replay(exe,native,f,p,cma,layout)
                assert tuple(got[k] for k in ("status","valid","reason","site"))==expected,(label,got)
                assert f.read_bytes()==payload
                print("PASS",mode,label,*expected)
            f.write_bytes(raw)
            for label,source,expected in (
                ("source-in-image",text,(2,0,0,0)),
                ("unaligned-x0",x0+1,(2,0,0,0)),
                ("source-before-image-truncated-map",text-8,(2,0,0,0)),
                ("source-in-carveout",0x85700000,(7,1,0,0))):
                ctx=dict(c,fdt_x0_pa=hex(source))
                p,_=r.validate_capture(enc(ctx),raw,meta,loaded,generic,vendor,bits,layout)
                got=r.replay(exe,native,f,p,cma,layout)
                assert tuple(got[k] for k in ("status","valid","reason","site"))==expected,(label,got)
                print("PASS",mode,label,*expected)
            assert f.read_bytes()==raw
        assert results[0]==results[1]
        # Trace fields cannot substitute stock FDT or invented test length.
        for label,updates,reason in (
            ("wrong image",{"image_sha256":"0"*64},"capture_image_fdt_initrd_identity"),
            ("wrong kernel",{"loaded_kernel_sha256":"0"*64},"capture_image_fdt_initrd_identity"),
            ("wrong FDT",{"entry_fdt_sha256":"0"*64},"capture_image_fdt_initrd_identity"),
            ("wrong loaded initrd",{"loaded_initrd_sha256":"0"*64},"capture_image_fdt_initrd_identity"),
            ("wrong bootargs",{"selector_bootargs_sha256":"0"*64},"capture_fdt_bootargs_identity"),
            ("stock extent",{"initrd_end_pa":hex(end+4096)},"capture_initrd_extent"),
            ("numeric address",{"fdt_x0_pa":x0},"capture_address_format"),
            ("synthetic declaration",{"capture_kind":"predicted"},"capture_schema_or_provenance"),
            ("extra field",{"guess":True},"capture_schema_or_provenance"),
            ("empty reference",{"capture_reference":""},"capture_schema_or_provenance"),
            ("out of PA range",{"kernel_text_pa":"0xfffffffffffff000"},"capture_physical_range"),
        ):
            reject(label,reason,lambda:r.validate_capture(enc(dict(c,**updates)),raw,meta,loaded,generic,vendor,bits,layout))
        reject("missing field","capture_schema_or_provenance",lambda:r.validate_capture(enc({k:v for k,v in c.items() if k!="fdt_x0_pa"}),raw,meta,loaded,generic,vendor,bits,layout))
        reject("duplicate JSON key","duplicate_json_key",lambda:r.validate_capture(enc(c)[:-1]+b',"schema":"other"}',raw,meta,loaded,generic,vendor,bits,layout))
        reject("changed raw source","capture_image_fdt_initrd_identity",lambda:r.validate_capture(enc(c),raw+b"x",meta,loaded,generic,vendor,bits,layout))
        reject("incomplete loaded span","capture_image_fdt_initrd_identity",lambda:r.validate_capture(enc(c),raw,meta,loaded[:-1],generic,vendor,bits,layout))
        reject("wrong vendor fragment","capture_vendor_fragment",lambda:r.validate_capture(enc(c),raw,meta,loaded,generic,b"wrong",bits,layout))
        reject("wrong generic fragment","capture_generic_fragment",lambda:r.validate_capture(enc(c),raw,meta,loaded,b"wrong",vendor,bits,layout))
        reject("not actual descriptor image","input_identity",lambda:r.read(f,128<<20,r.IMAGE_PIN))
        reject("wrong producer identity","input_identity",lambda:r.producer(f))
        assert r.tail_kind(b"")=="none" and r.tail_kind(bytes(4))=="zero_padding"
        bc=b"fixture=1\n"; trailer=bc+struct.pack("<II",len(bc),sum(bc))+b"#BOOTCONFIG\n"
        assert r.tail_kind(trailer)=="checksum_valid_bootconfig"
        assert r.tail_kind(trailer+bytes(3))=="checksum_valid_bootconfig"
        assert r.tail_kind(b"X"+trailer)=="unclassified"
        assert r.tail_kind(trailer[:-1])=="unclassified"
        assert r.phys_limit(0,bits)==1<<32 and r.phys_limit(15,bits)==1<<bits
        # Real file checks, no symlink or FIFO opens.
        symlink=work/"link";symlink.symlink_to(f)
        try:r.read(symlink,r.MAX_DT)
        except (OSError,r.Gate):pass
        else:raise AssertionError("symlink")
        fifo=work/"fifo";os.mkfifo(fifo)
        reject("FIFO","regular_input_size",lambda:r.read(fifo,r.MAX_DT))
        assert f.read_bytes()==raw
    print("PASS",checks,"capture/input rejections; exact normal/sanitizer results agree; synthetic only")

if __name__=="__main__":main()
