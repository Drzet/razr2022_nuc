#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Private, read-only oneli descriptor-image selector audit/replay.

Audit: exact saved bytes, image, manifest and producer; no runtime verdict.
Replay: additionally require genuine pre-selector entry capture bound to
this image. No address guesses, DT edits, QEMU boot, network or device I/O.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess as sp
import sys
import tempfile
import zipfile

import package_oneli_descriptor as d

base,v,rd,require=d.base,d.v,d.rd,d.require
KERNEL=base.KERNEL
RELEASE=base.RELEASE
DTC="2d10aa2afe35527728db30b35ec491ecb6959e5c"
IMAGE_PIN=(37527552,"57ce10b1616585bceece69ea57177cb381e1c1e61bada2418d3b53cc3e66fe21")
HEADER_BLOB="418e263cca5ea7a771d9460019ed345f00bcb422"
STATUS_BLOB="da76e43dd7ae4ba3f929ccd76fbada47a1bcb23d"
DESCRIPTOR_BLOB="b8317b18bfd0502a18eb15f4c430264e7ca02f80"
MAX_DT=2<<20
CAP=256<<10
PAGE=4096
SCHEMA="oneli-descriptor-entry-capture-v1"
FIELDS={"schema","capture_kind","capture_reference","image_sha256",
        "entry_fdt_sha256","loaded_kernel_sha256","loaded_initrd_sha256",
        "selector_bootargs_sha256","kernel_text_pa","fdt_x0_pa",
        "id_aa64mmfr0_el1","initrd_start_pa","initrd_end_pa"}
STATUS_NAMES=("UNRUN","SELECTED","BOUNDS","MALFORMED","IDENTITY","MEMORY",
              "CHOSEN","PLACEMENT","RESERVATION","UNSUPPORTED","DYNAMIC","SPACE","TEMPLATE")
REASONS=("NONE","ROOT_SHAPE","DDR_CHILDREN","DDR_KEYS","MEM_OFFLINE","EFI",
         "PLACEHOLDER_METADATA","PLACEHOLDER_DYNAMIC","DYNAMIC_POOL",
         "PLACEHOLDER_FIXED","RAMOOPS_LAYOUT","FIXED_PROPERTIES","FIXED_COMPATIBLE","UNKNOWN")
SITES=("NONE","SHAPE","KEYS","MMI","ARGS_SHAPE","ARGS_SYNTAX","ARGS_FORBIDDEN",
       "LINUX_STDOUT","STDOUT","TEMPLATE_CONSOLE","KASLR","RNG","INITRD_SHAPE",
       "INITRD_RANGE","INITRD_WINDOW")
class Gate(ValueError):
    pass
def need(ok,reason):
    if not ok:
        raise Gate(reason)
def sha(data):
    return hashlib.sha256(data).hexdigest()
def blob(data):
    return hashlib.sha1(("blob %d\0"%len(data)).encode()+data).hexdigest()
def read(path,cap,expected=None):
    # Read once, from a regular local file; no symlinks, FIFO or devices.
    before=path.lstat()
    need(stat.S_ISREG(before.st_mode) and 0<before.st_size<=cap,"regular_input_size")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and 0<s.st_size<=cap and
             (s.st_dev,s.st_ino)==(before.st_dev,before.st_ino),"regular_input_size")
        data=f.read(s.st_size+1)
        need(len(data)==s.st_size,"input_changed_size")
    if expected is not None:
        need((len(data),sha(data))==expected,"input_identity")
    return data
def unique_json(raw):
    def pairs(rows):
        result={}
        for k,val in rows:
            need(k not in result,"duplicate_json_key")
            result[k]=val
        return result
    return json.loads(raw,object_pairs_hook=pairs)
def config_value(cfg,key,default=None):
    return cfg.get("CONFIG_"+key,default)
def config_context(raw):
    need(sha(raw)==base.CONFIG,"producer_config")
    cfg={}
    for line in raw.decode("ascii").splitlines():
        if line.startswith("CONFIG_"):
            k,val=line.split("=",1)
            need(k not in cfg,"config_duplicate")
            cfg[k]=val
    get=lambda key,default=None:config_value(cfg,key,default)
    need(get("ARM64_4K_PAGES")=="y" and get("ARM64_ONELI_FDT_TEST")=="y" and
         get("BLK_DEV_INITRD")=="y" and get("RD_LZ4")=="y" and
         get("CMDLINE")=='""' and get("CMDLINE_FORCE")!="y" and
         get("BOOT_CONFIG")!="y" and get("INITRAMFS_SOURCE")=='""',
         "unexpected_config_policy")
    bits=int(get("ARM64_PA_BITS"))
    need(bits in (32,36,40,42,44,48,52),"configured_pa_bits")
    # Exact include/linux/pageblock-flags.h, mmzone.h and arm64 pgtable.h:
    # fixed 4K pages -> PMD_SHIFT 21, HUGETLB_PAGE_ORDER/HPAGE_PMD_ORDER 9.
    need(get("HUGETLB_PAGE_SIZE_VARIABLE")!="y","variable_pageblock_order")
    maxorder=int(get("ARCH_FORCE_MAX_ORDER","10"))
    pb=int(get("PAGE_BLOCK_MAX_ORDER",str(maxorder)))
    need(0<pb<=maxorder<=30,"pageblock_order")
    order=min(pb,9) if get("HUGETLB_PAGE")=="y" or get("TRANSPARENT_HUGEPAGE")=="y" else pb
    cma=PAGE<<order
    need(cma==2<<20,"unexpected_cma_alignment")
    return bits,cma
def symbols(raw):
    wanted={"_text","_end","__pi_oneli_fdt_template","__pi_oneli_fdt_template_end",
            "__pi_oneli_fdt_scratch","__pi_oneli_fdt_scratch_end",
            "__pi_oneli_fdt_output","__pi_oneli_fdt_output_end"}
    result={}
    for line in raw.decode("ascii").splitlines():
        fields=line.split()
        if len(fields)==3 and fields[2] in wanted:
            name=fields[2]
            need(name not in result,"symbol_duplicate")
            result[name]=int(fields[0],16)
    need(set(result)==wanted,"symbol_missing")
    start=result["_text"]
    rel={k:x-start for k,x in result.items()}
    need(rel["_end"]==base.IMAGE_HEADER[1] and
         rel["__pi_oneli_fdt_template"]==base.DTB_OFFSET and
         rel["__pi_oneli_fdt_template_end"]-base.DTB_OFFSET==base.DTB[0] and
         rel["__pi_oneli_fdt_scratch_end"]-rel["__pi_oneli_fdt_scratch"]==CAP and
         rel["__pi_oneli_fdt_output_end"]-rel["__pi_oneli_fdt_output"]==CAP and
         all(0<=x<=rel["_end"] for x in rel.values()),"linked_layout")
    need(rel["__pi_oneli_fdt_template_end"]<=rel["__pi_oneli_fdt_scratch"] and
         rel["__pi_oneli_fdt_scratch_end"]<=rel["__pi_oneli_fdt_output"],
         "linked_region_order")
    return rel
def producer(path):
    raw=read(path,128<<20,base.PRODUCER)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(len(z.namelist())==len(set(z.namelist()))==base.PRODUCER_MEMBERS and
             z.testzip() is None,"producer_members_crc")
        manifest=base.r43.manifest(z,"release/SHA256SUMS","release/",11)
        need(sha(manifest)==base.MANIFEST,"producer_manifest")
        source=(f"project={base.PROJECT}\nkernel={KERNEL}\ncoordinator={base.COORDINATOR}\n").encode()
        need(z.read("release/source-identity.txt")==source and
             z.read("evidence/kernel-sha.txt")==KERNEL.encode()+b"\n" and
             z.read("evidence/project-sha.txt")==base.PROJECT.encode()+b"\n" and
             z.read("release/kernel.release")==RELEASE.encode()+b"\n","producer_source_release")
        kernel=z.read("release/Image")
        base.ChosenDiscard.check_kernel(kernel)
        template=z.read("release/sm8475-motorola-oneli.dtb")
        need((len(template),sha(template))==base.DTB and
             kernel[base.DTB_OFFSET:base.DTB_OFFSET+len(template)]==template,"producer_template")
        bits,cma=config_context(z.read("release/kernel.config"))
        layout=symbols(z.read("release/System.map"))
    return kernel,template,bits,cma,layout
def image_context(image,manifest,expected_kernel):
    data=read(image,128<<20,IMAGE_PIN)
    m=unique_json(read(manifest,16<<20))
    report,kernel,generic,raw=v.split(data)
    need(kernel==expected_kernel,"image_kernel")
    # The exact accepted digest also fixes header and padding. Independently
    # cross-check actual saved manifest, ramdisk and original v4 layout.
    ks,rs=struct.unpack_from("<II",data,8)
    ro=PAGE+((ks+PAGE-1)//PAGE)*PAGE
    end=ro+((rs+PAGE-1)//PAGE)*PAGE
    need(ks==len(kernel) and rs==len(generic) and len(data)==end and
         not any(data[1584:PAGE]) and not any(data[PAGE+ks:ro]) and
         not any(data[ro+rs:end]) and struct.unpack_from("<I",data,1580)[0]==0 and
         generic.startswith(rd.MAGIC),"image_v4_layout")
    report["release"]=RELEASE
    report.pop("cmdline",None)
    need(m.get("output")==report and m.get("status")=="PASS" and
         m.get("private_in_house_only") is True and m.get("private_unsigned") is True and
         m.get("runtime_validated") is False and
         all(m.get(k)=="pass" for k in ("independent_unpack","independent_record_validation",
                                        "independent_libarchive")) and
         m.get("unchanged_non_init_records")==20 and m.get("added_records")==4,
         "saved_manifest_output")
    ident=m.get("accepted_inputs",{})
    pins={"kernel":KERNEL,"release":RELEASE,"producer":base.PRODUCER_ID,
          "producer_zip_sha256":base.PRODUCER[1],"config_sha256":base.CONFIG,
          "dtb_sha256":base.DTB[1],"image_sha256":base.IMAGE[1],
          "descriptor_source":d.SOURCE,"identity_review":d.IDENTITY_REVIEW,
          "init_bytes":d.INIT[0],"init_sha256":d.INIT[1],"marker":d.MARKER.decode(),
          "module_archive_sha256":d.MODULE_ARCHIVE,
          "modules":[dict(name=k,bytes=p[0],sha256=p[1]) for k,p in d.MODULES.items()],
          "stock_archive_sha256":d.n.STOCK_ARCHIVE[1],
          "partners":{k:dict(bytes=p[0],sha256=p[1]) for k,p in d.n.PRIVATE.items()},
          "old_packager_blob":d.BASE_BLOB,"old_packager_sha256":d.BASE_SHA}
    need(ident==pins,"saved_manifest_accepted_inputs")
    need(m.get("wrapper_sha256")==sha(Path(d.__file__).read_bytes()),
         "saved_manifest_wrapper")
    entries,_=rd.parse(raw)
    need(len(entries)==25 and d.ROOT in entries and entries[d.ROOT].mode==stat.S_IFDIR|0o700 and
         not any(k==d.CFG or k.startswith(d.CFG+"/") for k in entries),
         "image_ramdisk_names")
    init=entries["init"].payload(raw)
    d.check_init(init)
    names={d.ROOT+"/"+k for k in d.MODULES}
    need({k for k in entries if k.startswith(d.ROOT+"/")}==names,"image_module_names")
    for name in d.MODULES:
        entry=entries[d.ROOT+"/"+name]
        need(entry.mode==stat.S_IFREG|0o400,"image_module_mode")
        d.check_module(name,entry.payload(raw))
    need(all(k=="init" or stat.S_ISDIR(e.mode) or
             (stat.S_ISREG(e.mode) and not e.mode&0o111 and
              (k in names or not e.payload(raw).startswith((b"\x7fELF",b"#!"))))
             for k,e in entries.items()),"image_extra_opener")
    d.independent_archive(generic,d.independent_records(raw))
    # The raw 1536-byte boot-header field is fixed, not the final loader args.
    cmd=data[44:1580]
    pos=cmd.find(b"\0")
    need(pos>=0 and not any(cmd[pos:]),"image_header_cmdline_padding")
    return generic,cmd[:pos+1],len(raw)
def vendor_fragment(path):
    raw=read(path,128<<20,d.n.PRIVATE[v.VENDOR])
    info=v.layout.inspect_vendor(raw)
    rows=info["ramdisk_table"]; section=info["sections"][0]
    need(len(rows)==1 and rows[0]["type"]==1 and rows[0]["offset"]==0 and
         rows[0]["bytes"]==section["bytes"],"vendor_platform_fragment")
    return raw[section["offset"]:section["offset"]+section["bytes"]]
def git_bytes(tree,revision,name):
    env=dict(os.environ,GIT_NO_REPLACE_OBJECTS="1",GIT_OPTIONAL_LOCKS="0",
             GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL="",GIT_TERMINAL_PROMPT="0")
    return sp.run(["git","-C",str(tree),"show",revision+":"+name],env=env,
                  stdout=sp.PIPE,stderr=sp.DEVNULL,check=True,timeout=30).stdout
def compile_probe(kernel,dtc,work,sanitize=False):
    # Read exact Git objects, not unverified working-tree files. No fetch.
    for tree,revision in ((kernel,KERNEL),(dtc,DTC)):
        env=dict(os.environ,GIT_NO_REPLACE_OBJECTS="1",GIT_OPTIONAL_LOCKS="0",
             GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL="",GIT_TERMINAL_PROMPT="0")
        got=sp.run(["git","-C",str(tree),"rev-parse","--verify",revision+"^{commit}"],
                   env=env,stdout=sp.PIPE,stderr=sp.DEVNULL,check=True,timeout=30).stdout.strip()
        need(got==revision.encode(),"source_commit")
    pi=work/"pi"; lib=work/"libfdt"
    pi.mkdir();lib.mkdir()
    for name,expected in (("oneli-fdt-test.h",HEADER_BLOB),("oneli-fdt-status.h",STATUS_BLOB)):
        data=git_bytes(kernel,KERNEL,"arch/arm64/kernel/pi/"+name)
        need(blob(data)==expected,"selector_source_blob")
        (pi/name).write_bytes(data)
    sources=("fdt.c","fdt_ro.c","fdt_rw.c","fdt_wip.c","fdt_addresses.c","fdt_empty_tree.c","fdt_sw.c")
    for name in (*sources,"fdt.h","libfdt.h","libfdt_env.h","libfdt_internal.h"):
        (lib/name).write_bytes(git_bytes(kernel,KERNEL,"scripts/dtc/libfdt/"+name))
    (lib/"fdt_check.c").write_bytes(git_bytes(dtc,DTC,"libfdt/fdt_check.c"))
    src=Path(__file__).resolve().parents[1]/"tests/boot-single/descriptor_selector_probe.c"
    exe=work/"probe"
    cmd=["gcc","-O1","-Wall","-Wextra","-Werror","-no-pie"]
    if sanitize:
        cmd+=["-fsanitize=address,undefined","-fno-sanitize-recover=all","-fno-omit-frame-pointer"]
    cmd+=["-I",str(lib),"-I",str(pi),str(src),*[str(lib/x) for x in (*sources,"fdt_check.c")],"-o",str(exe)]
    sp.run(cmd,check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=90)
    return exe
def probe(exe,*args):
    env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
             UBSAN_OPTIONS="halt_on_error=1")
    raw=sp.run([str(exe),*map(str,args)],check=True,stdout=sp.PIPE,
               stderr=sp.DEVNULL,timeout=30,env=env).stdout
    need(len(raw)<=(MAX_DT*2+1024),"probe_output_bound")
    return unique_json(raw)
def inspect(exe,path):
    result=probe(exe,"inspect",path)
    need(type(result.get("valid")) is bool,"probe_inspect")
    return result
def args_bytes(meta):
    if meta.get("args_hex") is None:
        return None
    return bytes.fromhex(meta["args_hex"])
def sanitized(meta,header):
    args=args_bytes(meta)
    start,end=meta.get("initrd_start",0),meta.get("initrd_end",0)
    return dict(tree_valid=meta["valid"],fdt_total_bytes=meta.get("total"),
                native_identity=meta.get("identity"),
                chosen_metadata_shape=meta.get("metadata_shape"),
                chosen_metadata_keys=meta.get("metadata_keys"),
                bootargs_grammar=meta.get("args_grammar"),
                bootargs_grammar_site=meta.get("args_site"),
                saved_bootargs_bytes_including_nul=None if args is None else len(args),
                header_equals_saved_bootargs=None if args is None else args==header,
                saved_initrd_shape=meta.get("initrd_shape"),
                saved_initrd_span_bytes=end-start if meta.get("initrd_shape") and end>start else None)
def addr(value):
    need(type(value) is str and re.fullmatch(r"0x[0-9a-fA-F]{1,16}",value) is not None,
         "capture_address_format")
    return int(value,16)
def phys_limit(mmfr0,bits):
    enc=mmfr0&15
    actual=(32,36,40,42,44,48,52)[enc] if enc<7 else bits
    return 1<<min(actual,bits)
def tail_kind(tail):
    if not tail:return "none"
    if not any(tail):return "zero_padding"
    magic=b"#BOOTCONFIG\n"
    # Kernel scans last 0..3 padding bytes for magic; verify trailer
    # checksum and range, without publishing or interpreting its contents.
    for pad in range(4):
        end=len(tail)-pad
        if end<20 or any(tail[end:]) or tail[end-len(magic):end]!=magic:
            continue
        hdr=end-len(magic)-8
        size,csum=struct.unpack_from("<II",tail,hdr)
        if 0<size<=32767 and size<=hdr:
            start=hdr-size
            if not any(tail[:start]) and sum(tail[start:hdr])&0xffffffff==csum:
                return "checksum_valid_bootconfig"
    return "unclassified"
def validate_capture(context,entry,meta,loaded,generic,vendor,bits,layout):
    c=unique_json(context)
    need(type(c) is dict and set(c)==FIELDS and c["schema"]==SCHEMA and
         c["capture_kind"]=="actual-pre-selector-entry" and
         type(c["capture_reference"]) is str and 1<=len(c["capture_reference"])<=512,
         "capture_schema_or_provenance")
    need(c["image_sha256"]==IMAGE_PIN[1] and
         c["loaded_kernel_sha256"]==base.IMAGE[1] and
         c["entry_fdt_sha256"]==sha(entry) and
         c["loaded_initrd_sha256"]==sha(loaded),"capture_image_fdt_initrd_identity")
    args=args_bytes(meta)
    need(meta["valid"] and meta.get("total")==len(entry) and args is not None and
         c["selector_bootargs_sha256"]==sha(args),"capture_fdt_bootargs_identity")
    text,x0,mmfr0,start,end=(addr(c[k]) for k in (
        "kernel_text_pa","fdt_x0_pa","id_aa64mmfr0_el1","initrd_start_pa","initrd_end_pa"))
    need(meta.get("initrd_shape") and (start,end)==(meta["initrd_start"],meta["initrd_end"]) and
         end>start and end-start==len(loaded),"capture_initrd_extent")
    # Check actual captured bytes, never reconstruct or reuse a stock span.
    need(loaded.startswith(vendor) and loaded.count(vendor)==1,"capture_vendor_fragment")
    offset=loaded.find(generic,len(vendor))
    need(offset>=len(vendor) and loaded.count(generic)==1 and
         not any(loaded[len(vendor):offset]),"capture_generic_fragment")
    tail=loaded[offset+len(generic):]
    kind=tail_kind(tail)
    need(kind!="unclassified","capture_unclassified_initrd_tail")
    limit=phys_limit(mmfr0,bits)
    image_end=text+layout["_end"]
    need(text>0 and text%PAGE==0 and image_end<=limit and 0<=x0<1<<64 and
         0<=start<end<=limit,"capture_physical_range")
    # Exact map_fdt() arithmetic; no inferred physical addresses from file.
    can_map=x0!=0 and x0%8==0 and x0<=limit-MAX_DT and (x0<text or x0>=image_end)
    mapped=(min(text,x0+MAX_DT) if text>x0 else x0+MAX_DT) if can_map else x0
    return (text,image_end,x0,mapped,limit),dict(
        capture_identity="consistent_not_authenticated",
        loaded_initrd_bytes=len(loaded),vendor_fragment_bytes=len(vendor),
        generic_fragment_bytes=len(generic),inter_fragment_zero_bytes=offset-len(vendor),
        initrd_tail_bytes=len(tail),initrd_tail_kind=kind,
        selector_phys_limit_bits=limit.bit_length()-1,
        placement_provenance="capture_x0_text_mmfr0_plus_pinned_linked_offsets",
        source_rounding="production_4KiB_rounding",
        mapped_end_provenance="exact_map_fdt_formula",
        mapping_backing_physically_verified=False)
def replay(exe,template,source,placement,cma,layout):
    text,end,x0,mapped,limit=placement
    result=probe(exe,"replay",template,source,*map(hex,(text,end,x0,mapped,limit,cma)),CAP-16)
    s,valid,r,site=(result[k] for k in ("status","valid","reason","site"))
    need(type(s) is int and 0<=s<len(STATUS_NAMES) and valid in (0,1) and
         type(r) is int and 0<=r<len(REASONS) and type(site) is int and
         0<=site<len(SITES) and (s==6)==(site!=0) and (s==9)==(r!=0) and
         (s==1)==(result["selected_bytes"]>0),"selector_report")
    result.update(status_name=STATUS_NAMES[s],reason_name=REASONS[r],site_name=SITES[site])
    return result
def run(a):
    need(blob(Path(d.__file__).read_bytes())==DESCRIPTOR_BLOB,"descriptor_wrapper_source")
    kernel,template,bits,cma,layout=producer(a.producer)
    generic,header,raw_bytes=image_context(a.image,a.manifest or a.image.with_name("manifest.json"),kernel)
    vendor=vendor_fragment(a.vendor_boot)
    saved=read(a.fdt,MAX_DT)
    need(re.fullmatch(r"[0-9a-f]{64}",a.fdt_sha256) is not None and
         sha(saved)==a.fdt_sha256,"saved_fdt_identity")
    # Only this private ephemeral copy is passed to the host probe; no
    # source modification and no output DTB written anywhere.
    with tempfile.TemporaryDirectory(prefix="oneli-private-selector-") as tmp:
        work=Path(tmp)
        exe=compile_probe(a.kernel_tree,a.dtc_tree,work)
        src=work/"saved.dtb";src.write_bytes(saved)
        native=work/"template.dtb";native.write_bytes(template)
        meta=inspect(exe,src)
        summary=dict(scope="offline_host_only",image_identity="pass",producer_identity="pass",
                     manifest_identity="pass",saved_fdt_identity="pass",kernel_release=RELEASE,
                     header_bootargs_bytes_including_nul=len(header),
                     header_bootargs_field_bytes=1536,generic_initrd_compressed_bytes=len(generic),
                     generic_initrd_newc_bytes=raw_bytes,vendor_ramdisk_bytes=len(vendor),
                     linked_kernel_footprint_bytes=layout["_end"],
                     selector_output_capacity_bytes=CAP-16,selector_scratch_bytes=CAP,
                     cma_alignment_bytes=cma,config_pa_bits=bits,
                     configured_cmdline_empty=True,kernel_bootconfig_parse_enabled=False,
                     saved_fdt=sanitized(meta,header),
                     physical_boot_validated=False,selector=None)
        if a.command=="audit":
            need(meta["valid"] and meta.get("total")==len(saved),"saved_fdt_structure_or_extent")
            summary.update(result="AUDIT_ONLY",runtime_context="missing",
                           blocker="need_actual_entry_capture_for_exact_image",
                           bootargs_provenance="header_and_saved_fdt_only_not_final_entry")
            need(sha(read(a.fdt,MAX_DT))==a.fdt_sha256,"saved_fdt_changed")
            return summary
        entry=read(a.entry_fdt,MAX_DT) if a.entry_fdt else saved
        entry_file=work/"entry.dtb";entry_file.write_bytes(entry)
        entry_meta=inspect(exe,entry_file)
        capture=read(a.context,64<<10)
        loaded=read(a.loaded_initrd,128<<20)
        placement,validation=validate_capture(capture,entry,entry_meta,loaded,generic,vendor,bits,layout)
        summary.update(result="HOST_REPLAY",runtime_context=validation,
                       replay_uses_original_saved_fdt=entry==saved,
                       entry_fdt=sanitized(entry_meta,header),
                       bootargs_provenance="captured_pre_selector_chosen_not_late_kernel",
                       selector=replay(exe,native,entry_file,placement,cma,layout))
        need(sha(read(a.fdt,MAX_DT))==a.fdt_sha256,"saved_fdt_changed")
        if a.entry_fdt:
            need(read(a.entry_fdt,MAX_DT)==entry,"entry_fdt_changed")
        return summary
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("audit","replay"))
    for k in ("fdt","image","producer","vendor-boot","kernel-tree","dtc-tree"):
        p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--fdt-sha256",required=True,help="owner-local expected saved FDT digest")
    for k in ("manifest","entry-fdt","context","loaded-initrd"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        need((a.command=="audit" and not any((a.entry_fdt,a.context,a.loaded_initrd))) or
             (a.command=="replay" and a.context is not None and a.loaded_initrd is not None),
             "capture_arguments")
        result=run(a)
    except Gate as e:
        # Gate codes are constants, never paths, bootargs, addresses or digests.
        print(json.dumps({"result":"HOLD","diagnostic":str(e),"physical_boot_validated":False}))
        return 2
    except (Exception,AssertionError):
        # Shared inherited helpers may contain sensitive paths/values.
        print(json.dumps({"result":"HOLD","diagnostic":"local_input_source_or_probe_validation_failed",
                          "physical_boot_validated":False}))
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if a.command=="audit" or result["selector"]["status"]==1 else 3

if __name__=="__main__":
    sys.exit(main())
