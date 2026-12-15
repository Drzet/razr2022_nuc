#!/usr/bin/env python3
"""Owner-run offline model of Claude's stock-derived replay. No device I/O.

Every placement is explicit and evidence-labeled. Synthetic RNG and
substituted bootargs/initrd mean this is NOT a captured live entry FDT.
"""
import argparse
import hashlib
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
import oneli_rng512_producer as rng
import package_oneli_indicator_combined as led
MAX_DT=2<<20
CAP=256<<10
PAGE=4096
DTC="2d10aa2afe35527728db30b35ec491ecb6959e5c"
OLD_HEADER="418e263cca5ea7a771d9460019ed345f00bcb422"
NEW_HEADER="3161849155a15c4924ed8c8b24779075ad9a0da4"
STATUS_BLOB="da76e43dd7ae4ba3f929ccd76fbada47a1bcb23d"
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
    need(sha(raw)==rng.CONFIG,"producer_config")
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
def git_bytes(tree,revision,name):
    env=dict(os.environ,GIT_NO_REPLACE_OBJECTS="1",GIT_OPTIONAL_LOCKS="0",
             GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL="",GIT_TERMINAL_PROMPT="0")
    return sp.run(["git","-C",str(tree),"show",revision+":"+name],env=env,
                  stdout=sp.PIPE,stderr=sp.DEVNULL,check=True,timeout=30).stdout
def compile_probe(kernel,dtc,work,revision,header_blob):
    sanitize=False
    # Read exact Git objects, not unverified working-tree files. No fetch.
    for tree,rev in ((kernel,revision),(dtc,DTC)):
        env=dict(os.environ,GIT_NO_REPLACE_OBJECTS="1",GIT_OPTIONAL_LOCKS="0",
             GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL="",GIT_TERMINAL_PROMPT="0")
        got=sp.run(["git","-C",str(tree),"rev-parse","--verify",rev+"^{commit}"],
                   env=env,stdout=sp.PIPE,stderr=sp.DEVNULL,check=True,timeout=30).stdout.strip()
        need(got==rev.encode(),"source_commit")
    pi=work/"pi"; lib=work/"libfdt"
    pi.mkdir();lib.mkdir()
    for name,expected in (("oneli-fdt-test.h",header_blob),("oneli-fdt-status.h",STATUS_BLOB)):
        data=git_bytes(kernel,revision,"arch/arm64/kernel/pi/"+name)
        need(blob(data)==expected,"selector_source_blob")
        (pi/name).write_bytes(data)
    sources=("fdt.c","fdt_ro.c","fdt_rw.c","fdt_wip.c","fdt_addresses.c","fdt_empty_tree.c","fdt_sw.c")
    for name in (*sources,"fdt.h","libfdt.h","libfdt_env.h","libfdt_internal.h"):
        (lib/name).write_bytes(git_bytes(kernel,revision,"scripts/dtc/libfdt/"+name))
    (lib/"fdt_check.c").write_bytes(git_bytes(dtc,DTC,"libfdt/fdt_check.c"))
    src=Path(__file__).resolve().parents[1]/"tests/boot-single/rng512_placement_probe.c"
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

SCHEMA="oneli-rng512-placement-model-v1"
EVIDENCE_KEYS={"kernel_text","fdt_x0","initrd","bootargs","pa_bits"}
KINDS={"candidate_capture","loader_evidence","stock_reference","hypothesis"}
def context(raw,fdt,args,configured):
    obj=unique_json(raw)
    need(type(obj) is dict and set(obj)=={"schema","source_fdt_sha256","bootargs_sha256","cases"} and
         obj["schema"]==SCHEMA and obj["source_fdt_sha256"]==sha(fdt) and
         obj["bootargs_sha256"]==sha(args),"context_identity")
    cases=obj["cases"]
    need(type(cases) is list and 0<len(cases)<=64,"case_count")
    result=[]
    for row in cases:
        need(type(row) is dict and set(row)=={"kernel_text_pa","fdt_x0_pas","initrd_start_pa",
            "initrd_end_pa","pa_bits","evidence"},"case_schema")
        e=row["evidence"]
        need(type(e) is dict and set(e)==EVIDENCE_KEYS,"placement_provenance")
        for x in e.values():
            need(type(x) is dict and set(x)=={"kind","reference"} and x["kind"] in KINDS and
                type(x["reference"]) is str and 0<len(x["reference"])<=512,"evidence_reference")
        bits=row["pa_bits"]
        need(type(bits) is int and bits in (32,36,40,42,44,48,52) and bits<=configured,"pa_limit")
        text,start,end=map(addr,(row["kernel_text_pa"],row["initrd_start_pa"],row["initrd_end_pa"]))
        limit=1<<bits
        need(text>0 and text%PAGE==0 and text+rng.IMAGE_HEADER[1]<=limit and
             0<=start<end<=limit,"placement_range")
        xs=row["fdt_x0_pas"]
        need(type(xs) is list and 0<len(xs)<=512,"fdt_scan_count")
        xs=[addr(x) for x in xs]
        need(len(xs)==len(set(xs)),"duplicate_fdt_address")
        kinds={k:v["kind"] for k,v in e.items()}
        need(len(xs)==1 or kinds["fdt_x0"]=="hypothesis","scan_is_hypothetical")
        result.append((text,start,end,limit,xs,kinds))
    need(sum(len(x[4]) for x in result)<=1024,"total_scan_bound")
    return result
def overlap(a,b):
    return max(a[0],b[0])<min(a[1],b[1])
def placement(text,span,x0,limit):
    end=text+span
    can=x0!=0 and x0%8==0 and x0<=limit-MAX_DT and (x0<text or x0>=end)
    mapped=(min(text,x0+MAX_DT) if text>x0 else x0+MAX_DT) if can else x0
    return text,end,x0,mapped,limit
def layout_audit(image,vendor_boot,new_kernel,old_kernel):
    data=read(image,128<<20)
    _,k,generic,_=led.v.split(data)
    need(k in (new_kernel,old_kernel),"experimental_image_kernel")
    raw=read(vendor_boot,128<<20,led.n.PRIVATE[led.v.VENDOR])
    info=led.v.layout.inspect_vendor(raw)
    rows=info["ramdisk_table"];section=info["sections"][0]
    need(len(rows)==1 and rows[0]["type"]==1 and rows[0]["offset"]==0 and
         rows[0]["bytes"]==section["bytes"],"vendor_fragment")
    vendor=raw[section["offset"]:section["offset"]+section["bytes"]]
    return dict(image_kernel="RNG512" if k==new_kernel else "LED256",
                generic_bytes=len(generic),vendor_bytes=len(vendor),
                minimum_combined_bytes=len(generic)+len(vendor),
                exact_loaded_extent_proven=False),generic,vendor
def run(a):
    new,template,cfg,new_layout=rng.producer_context(a.producer)
    old=led.producer(a.led_producer)
    with zipfile.ZipFile(a.led_producer) as z:
        old_layout=rng.layout(z.read("release/System.map"))
        need(z.read("release/sm8475-motorola-oneli.dtb")==template,"old_new_template")
    need(old_layout==new_layout,"unchanged_linked_layout")
    bits,cma=config_context(cfg)
    saved=read(a.fdt,MAX_DT);args=read(a.bootargs,2048)
    need(args[-1:]==b"\0" and b"\0" not in args[:-1],"candidate_bootargs_shape")
    cases=context(read(a.context,256<<10),saved,args,bits)
    audit=None;loaded_verified=False
    if a.image:
        audit,generic,vendor=layout_audit(a.image,a.vendor_boot,new,old)
        if a.loaded_initrd:
            loaded=read(a.loaded_initrd,128<<20)
            need(loaded.startswith(vendor) and loaded.count(vendor)==1 and loaded.count(generic)==1,"captured_fragments")
            offset=loaded.find(generic,len(vendor))
            need(offset>=len(vendor) and not any(loaded[len(vendor):offset]),"captured_fragment_order")
            kind=tail_kind(loaded[offset+len(generic):])
            need(kind!="unclassified","captured_tail")
            audit.update(loaded_bytes=len(loaded),tail_kind=kind,loaded_content_consistent=True)
            loaded_verified=True
    results=[]
    with tempfile.TemporaryDirectory(prefix="oneli-rng512-private-") as tmp:
        work=Path(tmp)
        o,n=work/"old",work/"new";o.mkdir();n.mkdir()
        op=compile_probe(a.kernel_tree,a.dtc_tree,o,led.KERNEL,OLD_HEADER)
        np=compile_probe(a.kernel_tree,a.dtc_tree,n,rng.KERNEL,NEW_HEADER)
        native=work/"template";native.write_bytes(template)
        src=work/"stock";src.write_bytes(saved)
        argfile=work/"args";argfile.write_bytes(args)
        model=work/"model"
        for index,(text,start,end,limit,xs,kinds) in enumerate(cases):
            if audit:
                need(end-start>=audit["minimum_combined_bytes"],"initrd_smaller_than_image_fragments")
                if loaded_verified:need(end-start==audit["loaded_bytes"],"loaded_extent_mismatch")
            sp.run([str(np),"prepare",str(src),str(model),str(argfile),hex(start),hex(end)],
                check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=30)
            total=model.stat().st_size
            need(0<total<=MAX_DT,"model_size")
            for x0 in xs:
                p=placement(text,new_layout["_end"],x0,limit)
                old_result=replay(op,native,model,p,cma,old_layout)
                new_result=replay(np,native,model,p,cma,new_layout)
                # This is geometry only; selector handles memory/reservation rules.
                fdt_span=(x0&~(PAGE-1),(x0+total+PAGE-1)&~(PAGE-1))
                image_span=(text,p[1]);ir=(start,end)
                results.append(dict(case=index,provenance=kinds,kernel_span=list(map(hex,image_span)),
                    model_fdt_span=list(map(hex,fdt_span)),initrd_span=list(map(hex,ir)),
                    mapped_end=hex(p[3]),pa_bits=limit.bit_length()-1,
                    overlaps=dict(kernel_fdt=overlap(image_span,fdt_span),
                                  kernel_initrd=overlap(image_span,ir),fdt_initrd=overlap(fdt_span,ir)),
                    old=old_result,corrected=new_result,
                    old_site11_control=(old_result["status"],old_result["valid"],old_result["reason"],old_result["site"])==(6,1,0,11)))
    need(read(a.fdt,MAX_DT)==saved and read(a.bootargs,2048)==args,"source_changed")
    evidenced=all(all(k in ("candidate_capture","loader_evidence") for k in row["provenance"].values()) for row in results)
    return dict(status="OFFLINE_MODEL_REPLAY",physical_boot_validated=False,
        actual_pre_selector_capture_replayed=False,all_placements_owner_labeled_evidenced=evidenced,
        evidence_authenticated=False,synthetic_rng_bytes=512,source_tree_kind="owner_supplied_stock_derived",
        substituted=["bootargs","rng-seed","linux,initrd-start","linux,initrd-end"],
        old_linked_span=old_layout["_end"],new_linked_span=new_layout["_end"],
        template_bytes=len(template),image_layout=audit,loaded_initrd_content_consistent=loaded_verified,
        # This cannot certify the actual runtime tree or validate the
        # physical capture. The coordinator reviews provenance and results.
        results=results)
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("producer","led-producer","fdt","bootargs","context","kernel-tree","dtc-tree"):
        p.add_argument("--"+key,type=Path,required=True)
    for key in ("image","vendor-boot","loaded-initrd"):
        p.add_argument("--"+key,type=Path)
    a=p.parse_args()
    try:
        need(bool(a.image)==bool(a.vendor_boot) and (not a.loaded_initrd or a.image),"layout_arguments")
        result=run(a)
    except Gate as e:
        print(json.dumps(dict(status="HOLD",diagnostic=str(e),physical_boot_validated=False)))
        return 2
    except Exception:
        print(json.dumps(dict(status="HOLD",diagnostic="input_source_or_probe_validation_failed",physical_boot_validated=False)))
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0 if all(r["corrected"]["status"]==1 and r["old_site11_control"] for r in result["results"]) else 3
if __name__=="__main__":sys.exit(main())
