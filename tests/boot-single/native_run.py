#!/usr/bin/env python3
"""Round 39 actual native template, stock evidence projection and runtime fixtures.

The six-tree export does not contain every property. The positive fixtures
use only explicitly evidenced static identities and source-backed CMA
requests plus generated RAM/chosen/placement. Never call them a final FDT.
"""
import argparse
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import tempfile
import zipfile

from run import HERE, ZIP_SHA, DTB, check, digest, dt, intervals
from test_usb_delivery_r34 import Export, STOCK_SHA
from test_gcc_ownership_r35 import fixups, project

RM="/reserved-memory"
CH="/chosen"
MEM="/memory"
PAGE=4096
CAP=256*1024
IMAGE=(0xa8000000,0xaa800000)
SOURCE=0xab000000
BANKS=[(0x80000000,0xef000000),(0x100000000,0x140000000)]
INITRD=(0x100200000,0x100400000)
HEADER=(0x100600000,0x100800000)
# Generated fixture command line, using the existing native diagnostic UART.
ARGS="console=ttyMSM0,115200n8 loglevel=6 rdinit=/init"

def cells(*n): return struct.pack(">"+len(n)*"I",*n)
def num(*n): return struct.pack(">"+len(n)*"Q",*n)
def string(*s): return b"".join(x.encode()+b"\0" for x in s)
def spans(*r): return b"".join(num(a,b-a) for a,b in r)
def pad(b,n=4): return b+bytes((-len(b))%n)

def make_fdt(nodes, reservations=(), padding=0):
    """Independent FDT serialization with NOPs and optional section padding."""
    names={}
    strings=bytearray()
    data=bytearray()
    def token(n): data.extend(cells(n))
    def node(path):
        token(1)
        data.extend(pad(string(path.rsplit("/",1)[-1])))
        for key,value in nodes[path].items():
            if key not in names:
                names[key]=len(strings)
                strings.extend(string(key))
            token(3)
            data.extend(cells(len(value),names[key]))
            data.extend(pad(value))
        token(4) # legal NOP in real libfdt encodings
        for child in nodes:
            if child!="/" and child.rsplit("/",1)[0].rstrip("/")==path.rstrip("/"):
                node(child)
        token(2)
    node("/")
    token(9)
    rsv=b"".join(num(a,b-a) for a,b in reservations)+bytes(16)
    rs=40
    st=rs+len(rsv)+padding
    ss=st+len(data)+padding
    total=ss+len(strings)+padding
    return cells(0xd00dfeed,total,st,ss,rs,17,16,0,len(strings),len(data))+rsv+bytes(padding)+data+bytes(padding)+strings+bytes(padding)

def evidence(stock, kernel):
    raw=gzip.decompress(stock.read_bytes())
    check(digest(raw)==STOCK_SHA,"retained six-tree export SHA")
    trees=json.loads(raw)["per_fdt"]
    b,=[x for x in trees if x["provenance"].get("offset_in_dtb_region")==0]
    p,=[x for x in trees if x["provenance"].get("table_entry")==3]
    base,pvt=Export(b),Export(p)
    _,_,targets=fixups(base,pvt)
    status,_,paths=project(base,pvt,targets)
    header=(kernel/"arch/arm64/kernel/pi/oneli-fdt-test.h").read_text()
    source_rows=re.findall(r'\{"([^"]+)",(0x[0-9a-f]+),(0x[0-9a-f]+)\}',header)
    check(len(source_rows)==32,"source static identity table")
    rows={}
    absent=[]
    for name,a,z in source_rows:
        path=RM+"/"+name
        n=base.nodes.get(path)
        a,z=int(a,16),int(z,16)
        if not n:
            absent.append(path)
            continue
        if n.get("reg_cells")!=[0,a,0,z]:
            absent.append(path)
            continue
        check(n["status"] in ("absent","ok","okay"),"stock reservation status")
        d={"reg":num(a,z),"no-map":b""}
        # no-map from pinned Cape source, not a claim that omitted
        # properties in the selected export are absent.
        if n["compatible"]:
            d["compatible"]=string(*n["compatible"])
        if "phandle" in n:
            d["phandle"]=cells(n["phandle"])
        rows[path]=d
    for name in ("adsp_region@85700000","video_region@9fd00000","xbl_ramdump_region@80640000"):
        check(RM+"/"+name in rows,"required stock identity "+name)
    check(len(rows)==32 and not absent,"all 32 source-backed stock static identities")
    overlay=[]
    for origin,(_,dest) in paths.items():
        n=pvt.nodes[origin]
        if dest.startswith(RM+"/") and n.get("reg_cells"):
            overlay.append((dest,n["reg_cells"],status.get(dest,"absent")))
    # Historical PVT evidence, verify exact projected reg values.
    for a,z in ((0xadfff000,0x1000),(0xae000000,0x60000),(0xb8000000,0x2b00000)):
        matches=[(path,reg,st) for path,reg,st in overlay if reg==[0,a,0,z]]
        check(matches,"PVT reservation reg")
    # Property names not retained for all nodes, especially size/alignment,
    # no-map, reusable and chosen fields. Record coverage instead of
    # constructing a false lossless composition.
    projection={
        "base_nodes":len(base.nodes),"overlay_nodes":len(pvt.nodes),
        "common_static_matches":len(rows),"source_rows_without_exact_match":absent,
        "projected_pvt_reservation_reg":overlay,
        "base_reserved_index":[{"path":path,"status":n["status"],
            "compatible":n["compatible"],"reg_cells":n.get("reg_cells"),
            "retained_keys":sorted(base.props.get(path,{}))}
            for path,n in base.nodes.items() if path==RM or path.startswith(RM+"/")],
        "chosen_retained_keys":sorted(base.props.get(CH,{})),
        "missing_lossless_fields":["complete chosen properties and runtime values",
            "all reserved-memory property names and bytes (size/alignment/reusable/no-map/vendor flags)",
            "final header reservations, runtime RAM banks and initialized backing",
            "full base+PVT overlay fixup result and firmware runtime edits"],
    }
    return rows,projection

def fixture(rows):
    nodes={
        "/":{"#address-cells":cells(2),"#size-cells":cells(2),
             "compatible":string("qcom,cape-mtp","qcom,cape","qcom,mtp","moto,oneli"),
             "qcom,board-id":cells(0x45,0xc000),
             "qcom,msm-id":cells(530,0x10000,531,0x10000,540,0x10000)},
        CH:{"bootargs":string(ARGS),"stdout-path":string("/soc/qcom,qup_uart@99c000:115200n8"),
            "linux,initrd-start":num(INITRD[0]),"linux,initrd-end":num(INITRD[1]),
            "kaslr-seed":num(0x123456789abcdef0),"rng-seed":bytes(range(1,33))},
        MEM:{"device_type":string("memory"),"reg":spans(*BANKS)},
        "/ddr-regions":{},
        RM:{"#address-cells":cells(2),"#size-cells":cells(2),"ranges":b""},
        "/soc":{"compatible":string("simple-bus")},
        "/soc/qcom,qup_uart@99c000":{"reg":cells(0x99c000,0x4000),"compatible":string("qcom,msm-geni-console")},
        "/soc/vendor-unrelated":{"compatible":string("qcom,fixture-irrelevant"),"unknown-vendor":cells(0xffffffff)},
        "/aliases":{"serial0":string("/soc/qcom,qup_uart@99c000")},
    }
    nodes.update(copy.deepcopy(rows))
    # Reg values are observed in PVT metadata; the simple exclusion
    # encoding here is a generated test fixture, not an asserted raw node.
    nodes[RM+"/mmi_annotate_mem_region"]={"reg":num(0xadfff000,0x1000),"no-map":b""}
    nodes[RM+"/ramoops_mem"]={"reg":num(0xae000000,0x60000),
        "compatible":string("ramoops"),"pmsg-size":cells(0x20000)}
    nodes[RM+"/splash_region"]={"reg":num(0xb8000000,0x2b00000),"no-map":b""}
    # Exact standard pool constraints from pinned Cape source.
    nodes[RM+"/linux,cma"]={"compatible":string("shared-dma-pool"),
        "alloc-ranges":num(0,0xffffffff),"reusable":b"",
        "alignment":num(0x400000),"size":num(0x2000000),"linux,cma-default":b""}
    nodes[RM+"/va_md_mem_region"]={"compatible":string("shared-dma-pool"),
        "alloc-ranges":num(0x100000000,0xfffffffeffffffff),
        "reusable":b"","size":num(0x1000000)}
    # Other standard pool requests from Cape and cape-reserved-memory.
    for name,size in (("sp_region",0x1000000),("user_contig_region",0x1000000),
        ("qseecom_region",0x1400000),("non_secure_display_region",0xa400000),
        ("demura_heap_region",0x2800000),("qseecom_ta_region",0x1000000),
        ("cnss_wlan_region",0x2000000),("audio_cma_region",0x1c00000),
        ("adsp_heap_region",0xc00000),("sdsp_region",0x800000),
        ("cdsp_eva_region",0x400000)):
        window=(0x100000000,0xfffffffeffffffff) if name=="demura_heap_region" else (0,0xffffffff)
        nodes[RM+"/"+name]={"compatible":string("shared-dma-pool"),
            "alloc-ranges":num(*window),"reusable":b"","alignment":num(0x400000),"size":num(size)}
    nodes[RM+"/qheebsp_reserved_region@e0000000"]={"no-map":b""}
    return nodes

def recovered_fixture(rows, report):
    # Reuse the old runtime fixture only for generated root/chosen/RAM
    # and unrelated peripheral data. Replace the entire reservation set
    # with all recovered property names, lengths and reported cell values.
    data=json.loads(report.read_text())
    check(data["sha256"]=="9fa210471b442d9cc2be41ae9480114ccb3e27e9f82742672ee000cafd42d6a1"
          and data["bytes"]==662242 and not data["header_reservations"],"composed report identity")
    check(data["memory"]==[{"path":"/memory","properties":{"device_type":7,"reg":16},
                           "cells":{"reg":[0,0,0,0]}}],"offline memory placeholder")
    check(data["chosen_property_lengths"]=={"bootargs":417,"phandle":4,"stdout-path":35},
          "offline chosen lengths")
    nodes={p:n for p,n in fixture(rows).items() if p!=RM and not p.startswith(RM+"/")}
    # Unknown VALUES in this sanitized report are not recovered bytes.
    # Gunyah label values below come from pinned Cape source. Other
    # unreported non-allocation metadata values are explicit fixtures.
    unknown={"label":string("fixture-splash-tag"),"console-size":cells(0x10000),
             "record-size":cells(0x10000)}
    labels={"trust_ui_vm_vblk0_ring@e55fc000":0x11,
            "trust_ui_vm_swiotlb@e5600000":0x12}
    counts=[0,0,0]
    requests=[]
    for row in data["reserved_memory"]:
        p=row["path"]
        check(row["status"]=="okay" and (p==RM or p.startswith(RM+"/")),"report path/status")
        d={}
        for k,length in row["properties"].items():
            if k in row["cells"]:v=cells(*row["cells"][k])
            elif k=="compatible":v=string(*row["compatible"])
            elif length==0:v=b""
            elif k=="gunyah-label":v=cells(labels[p.rsplit("/",1)[1]])
            elif k in unknown:v=unknown[k]
            else:raise ValueError("unrecovered property: "+p+" "+k)
            check(len(v)==length,"reported property length "+p+" "+k)
            d[k]=v
        check(("no-map" in d)==row["no_map"] and ("reusable" in d)==row["reusable"],
              "reported flags "+p)
        nodes[p]=d
        if p==RM:continue
        if "reg" in d:counts[0]+=1
        elif "size" in d:
            counts[1]+=1
            size=struct.unpack(">Q",d["size"])[0]
            align=max(2<<20,struct.unpack(">Q",d.get("alignment",num(0)))[0])
            check(size%(2<<20)==0 and align>=2<<20 and align&(align-1)==0,"CMA request")
            requests.append({"path":p,"size":size,"effective_alignment":align,
                             "alloc_ranges":row["cells"]["alloc-ranges"]})
        else:counts[2]+=1
    check(counts==[35,14,5],"all 54 recovered child definitions")
    check(sum(r["size"] for r in requests)==468<<20,"aggregate CMA request")
    for p,d in rows.items():
        check(nodes[p]["reg"]==d["reg"] and nodes[p]["no-map"]==d["no-map"],
              "historical identity versus composition "+p)
    check(nodes[RM+"/mem_dump_region"]["size"]==num(0x3000000) and
          nodes[RM+"/mem_dump_region"]["alignment"]==num(0x400000) and
          nodes[RM+"/mem_dump_region"]["alloc-ranges"]==num(0,0x1ffffffff),
          "recovered mem_dump_region")
    return nodes,{"counts":counts,"requests":requests,"unknown_value_scope":
        ["label string fixture","ramoops record/console-size fixtures",
         "gunyah-label values from pinned Cape source, not report",
         "generated root/chosen/RAM/placement; no final FDT"]}

def oracle(raw,template,fw,reservations,source,source_len):
    out=dt["parse_fdt"](raw)
    # No stock peripheral graph and no changes to any original native
    # nodes outside chosen and placeholder memory. This includes all
    # native phandle targets, disabled storage and diagnostic USB.
    for p,n in template.items():
        if p not in (CH,"/memory@a0000000"):
            check(p in out and out[p].props==n.props,"native node changed "+p)
    check("/soc/vendor-unrelated" not in out and "/soc" not in out,"stock graph")
    for p in ("/soc@0/ufshc@1d84000","/soc@0/phy@1d80000","/soc@0/mmc@8804000"):
        check(out[p].status()=="disabled","storage enabled")
    check(out["/soc@0/usb@a600000"].effective,"USB topology")
    refs,errors=dt["phandle_report"](out)
    check(not errors and any(r["consumer"]=="/soc@0/remoteproc@3000000" and
          r["provider"]==RM+"/memory@85700000" for r in refs),"native ADSP reference")
    # Imported nodes never contain a raw stock phandle.
    for p,n in out.items():
        if p not in template:
            check("phandle" not in n.props and "linux,phandle" not in n.props,"stock phandle")
    chosen=out[CH].props
    check(chosen["bootargs"]==fw[CH]["bootargs"] and
          chosen["stdout-path"]==template[CH].props["stdout-path"],"chosen")
    check(chosen["linux,initrd-start"]==num(INITRD[0]) and
          chosen["linux,initrd-end"]==num(INITRD[1]),"initrd")
    check(("kaslr-seed" in chosen)==("kaslr-seed" in fw[CH] and b"nokaslr" not in fw[CH]["bootargs"]),
          "kaslr ownership policy")
    if "kaslr-seed" in chosen:
        check(chosen["kaslr-seed"]==fw[CH]["kaslr-seed"],"seed transfer")
    if "rng-seed" in fw[CH]:
        check(chosen["rng-seed"]==fw[CH]["rng-seed"],"rng transfer")
    else:
        check("rng-seed" not in chosen,"unexpected rng seed")
    expected=intervals(fw[CH]["linux,usable-memory-range"]) if "linux,usable-memory-range" in fw[CH] else [
        r for p,n in fw.items() if n.get("device_type")==string("memory")
        for r in intervals(n.get("linux,usable-memory",n["reg"]))]
    check(intervals(out[MEM].props["reg"])==sorted(expected),"effective banks")
    fixed=[]
    for p,n in out.items():
        if p.startswith(RM+"/") and "reg" in n.props:
            a,b=intervals(n.props["reg"])[0]
            fixed.append((a,b,p))
    fixed.sort()
    check(all(b<=c for (_,b,_),(c,_,_) in zip(fixed,fixed[1:])),"overlapping exclusions")
    def covered(a,b,nomap=False):
        for x,y,p in fixed:
            if x<=a<y and (not nomap or "no-map" in out[p].props):
                a=y
                if a>=b: return True
        return False
    for p,n in fw.items():
        if p.startswith(RM+"/") and "reg" in n:
            a,b=intervals(n["reg"])[0]
            check(covered(a,b,"no-map" in n),"lost stock exclusion/flag "+p)
            if p==RM+"/splash_region":
                match=[out[q].props for x,y,q in fixed if (x,y)==(a,b)]
                check(len(match)==1 and ("no-map" in match[0])==("no-map" in n) and
                      "label" not in match[0],"splash exclusion/metadata")
    for a,b in reservations:
        check(covered(a,b),"header mirror lost")
    check(covered(source,source+((source_len+PAGE-1)&~(PAGE-1))),"source ownership")
    keys={"size","compatible","reusable","alloc-ranges","alignment","linux,cma-default"}
    expected_pools=[p for p,n in fw.items() if p.startswith(RM+"/") and "size" in n and "reg" not in n]
    actual_pools=[p for p,n in out.items() if p.startswith(RM+"/") and "size" in n.props and "reg" not in n.props]
    check(expected_pools==actual_pools,"pool allocation order")
    for p in expected_pools:
        check(out[p].props=={k:v for k,v in fw[p].items() if k in keys},
              "dynamic request lost/changed "+p)
    for p,n in fw.items():
        if p.startswith(RM+"/") and "reg" not in n and "size" not in n:
            check(p not in out,"unallocated placeholder imported "+p)
    # Exact union of all static exclusions: original native spans,
    # explicit firmware ranges, source pages and mirrored header ranges.
    def union(ranges):
        result=[]
        for a,b in sorted(ranges):
            if result and a<=result[-1][1]:
                result[-1]=(result[-1][0],max(result[-1][1],b))
            else:result.append((a,b))
        return result
    expected=[r for p,n in template.items() if p.startswith(RM+"/") and "reg" in n.props
              for r in intervals(n.props["reg"])]
    expected += [r for p,n in fw.items() if p.startswith(RM+"/") and "reg" in n
                 for r in intervals(n["reg"])]
    expected += [(source,source+((source_len+PAGE-1)&~(PAGE-1)))]
    expected += [(a&~(PAGE-1),(b+PAGE-1)&~(PAGE-1)) for a,b in reservations]
    check(union(expected)==union((a,b) for a,b,_ in fixed),"exact exclusion union")
    offset=struct.unpack_from(">I",raw,16)[0]
    tuples=[]
    while True:
        a,z=struct.unpack_from(">QQ",raw,offset);offset+=16
        if not a and not z:break
        tuples.append((a,a+z))
    check(tuples==list(reservations),"header tuple preservation")

def run_tests(args):
    with zipfile.ZipFile(args.producer) as z:
        historical=z.read("release/sm8475-motorola-oneli.dtb")
    expected_zip = ("a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279"
                    if args.candidate_dtb else ZIP_SHA)
    with args.producer.open("rb") as stream:
        check(hashlib.file_digest(stream,"sha256").hexdigest()==expected_zip and
              digest(historical)==DTB,"pinned historical native input")
    native=historical
    if args.candidate_dtb:
        native=args.candidate_dtb.read_bytes()
        check(digest(native)=="4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065",
              "exact accepted compiled GPIO7 candidate")
        check(native!=historical,"candidate must not be historical DTB")
        print("PASS historical and approved GPIO7 DTB identities",flush=True)
    template=dt["parse_fdt"](native)
    rows,projection=evidence(args.stock,args.kernel)
    args.evidence.mkdir(exist_ok=True,parents=True)
    (args.evidence/"stock-projection.json").write_text(json.dumps(projection,indent=2)+"\n")
    base,coverage=recovered_fixture(rows,args.report)
    (args.evidence/"recovered-coverage.json").write_text(json.dumps(coverage,indent=2)+"\n")
    print("PASS recovered 54 children: 35 fixed, 14 dynamic (468 MiB), 5 unallocated",flush=True)
    cases=[]
    def case(name,expected,edit=None,**kw):
        n=copy.deepcopy(base)
        if edit:edit(n)
        cases.append((name,expected,n,kw))
    case("base-pvt-source-backed",1)
    case("padded-real-encoding",1,padding=16)
    case("multiple-memory-nodes",1,lambda n:(n[MEM].update(reg=spans(BANKS[0])),
        n.update({"/memory@100000000":{"device_type":string("memory"),"reg":spans(BANKS[1])}})))
    case("chosen-usable-limit",1,lambda n:n[CH].update({"linux,usable-memory-range":spans(*BANKS)}))
    case("per-node-usable",1,lambda n:n[MEM].update({"linux,usable-memory":spans(*BANKS)}))
    case("nokaslr-retire",1,lambda n:n[CH].update(bootargs=string(ARGS+" nokaslr")))
    case("no-entropy",1,lambda n:(n[CH].pop("kaslr-seed"),n[CH].pop("rng-seed")))
    case("header-existing-covered",1,reservations=[HEADER,(0x80640000,0x80800000)])
    case("malformed-magic",3,corrupt="magic",valid=0)
    case("malformed-rsv",3,corrupt="rsv",valid=0)
    case("truncated",3,corrupt="truncate",valid=0)
    case("wrong-board",4,lambda n:n["/"].update({"qcom,board-id":cells(0x45,0xc1a0)}))
    case("zero-memory",5,lambda n:n[MEM].update(reg=num(0x80000000,0)))
    case("overlap-banks",5,lambda n:n[MEM].update(reg=spans(BANKS[0],(0x90000000,0xa0000000))))
    case("usable-outside",5,lambda n:n[CH].update({"linux,usable-memory-range":num(0xf0000000,0x1000000)}))
    case("hotpluggable",5,lambda n:n[MEM].update(hotpluggable=b""))
    case("unknown-chosen",6,lambda n:n[CH].update({"linux,uefi-system-table":num(0x80000000)}))
    case("memory-override",6,lambda n:n[CH].update(bootargs=string(ARGS+" mem=256M")))
    case("bad-seed-length",6,lambda n:n[CH].update({"kaslr-seed":cells(1)}))
    case("wrong-console",6,lambda n:n[CH].update({"stdout-path":string("/soc/other")}))
    case("missing-initrd",6,lambda n:n[CH].pop("linux,initrd-end"))
    case("source-outside",7,source=0xf0000000)
    case("source-in-image",7,source=IMAGE[0])
    case("source-adsp",7,source=0x85700000)
    case("image-adsp",7,image=(0x85700000,0x85800000))
    case("initrd-in-carveout",7,lambda n:n[CH].update({"linux,initrd-start":num(0x85700000),
        "linux,initrd-end":num(0x85710000)}))
    case("xbl-partial-conflict",8,lambda n:n[RM+"/xbl_ramdump_region@80640000"].update(reg=num(0x80640000,0x100000)))
    case("old-rmtfs-overlaps-video",8,lambda n:n.update({RM+"/rmtfs_region@9fd00000":{
        "reg":num(0x9fd00000,0x280000),"no-map":b""}}))
    case("old-adsp-overlap",8,lambda n:n[RM+"/adsp_region@85700000"].update(reg=num(0x85e00000,0x2100000)))
    case("header-continuous-covered",1,reservations=[HEADER,(0x80700000,0x80810000)])
    case("header-partial-overlap",8,reservations=[(0x808e0000,0x80910000)])
    case("source-block-nomap",7,source=0x808f8000)
    case("image-pvt-ramoops",8,image=(0xae000000,0xae060000))
    case("vendor-memory-label",9,lambda n:n.update({RM+"/trust_ui_vm_vblk0_ring@e55fc000":{
        "no-map":b"","gunyah-label":cells(0x99)}}))
    case("splash-label-wrong-span",9,lambda n:n[RM+"/splash_region"].update(reg=num(0xb8000000,0x2a00000)))
    case("splash-label-bad-length",9,lambda n:n[RM+"/splash_region"].update(label=string("bad")))
    case("splash-label-bad-string",9,lambda n:n[RM+"/splash_region"].update(label=b"x"*19))
    case("splash-label-other-node",9,lambda n:n[RM+"/mmi_annotate_mem_region"].update(label=string("fixture-splash-tag")))
    case("splash-nomap-preserved",1,lambda n:n[RM+"/splash_region"].update({"no-map":b""}))
    case("labelled-placeholder-allocated",9,lambda n:n[RM+"/trust_ui_vm_vblk0_ring@e55fc000"].update(reg=num(0xe55fc000,0x4000)))
    case("unlabelled-placeholder-allocated",9,lambda n:(n[RM+"/trust_ui_vm_vblk0_ring@e55fc000"].pop("gunyah-label"),
         n[RM+"/trust_ui_vm_vblk0_ring@e55fc000"].update(reg=num(0xe55fc000,0x4000))))
    case("labelled-placeholder-dynamic",9,lambda n:n[RM+"/trust_ui_vm_swiotlb@e5600000"].update(size=num(0x100000)))
    case("wrong-second-label",9,lambda n:n[RM+"/trust_ui_vm_swiotlb@e5600000"].update({"gunyah-label":cells(0x11)}))
    case("label-wrong-node",9,lambda n:n[RM+"/qheebsp_reserved_region@e0000000"].update({"gunyah-label":cells(0x11)}))
    case("labelled-placeholder-no-nomap",9,lambda n:n[RM+"/trust_ui_vm_swiotlb@e5600000"].pop("no-map"))
    case("memdump-insufficient-window",10,lambda n:n[RM+"/mem_dump_region"].update({"alloc-ranges":num(0x100800000,0x200000)}))
    case("memdump-invalid-alignment",10,lambda n:n[RM+"/mem_dump_region"].update(alignment=num(0x300000)))
    case("actual-cma-min-alignment",1,lambda n:n[RM+"/va_md_mem_region"].update(size=num(0x200000),
        **{"alloc-ranges":num(0x100a00000,0x200000)}))
    case("unknown-reservation-reference",9,lambda n:n[RM+"/adsp_region@85700000"].update({"memory-region":cells(0x96)}))
    case("ddr-vendor-runtime",9,lambda n:n["/ddr-regions"].update({"vendor-memory":cells(1)}))
    case("extra-chosen",9,lambda n:n.update({"/chosen@0":{}}))
    case("duplicate-cma",9,lambda n:n[RM+"/va_md_mem_region"].update({"linux,cma-default":b""}))
    blocked=(0x100800000,0x100c00000)
    pool_edit=lambda n:n[RM+"/linux,cma"].update(size=num(0x400000),
        **{"alloc-ranges":spans(blocked)})
    case("pool-window-without-header",1,pool_edit)
    case("pool-only-header",10,pool_edit,reservations=[HEADER,blocked])
    case("pool-overflow",10,lambda n:n[RM+"/linux,cma"].update(**{"alloc-ranges":num(0x100000000,0xffffffffffffffff)}))
    case("small-output",11,os=len(native))
    case("missing-source-page",7,source=SOURCE,source_end=SOURCE+PAGE)
    case("small-scratch",11,ss=32*1024)
    case("no-scratch-workspace",2,ss=8*1024,valid=0)
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        (d/"template").write_bytes(native)
        for name,expected,n,opt in cases:
            reservations=opt.get("reservations",[HEADER])
            raw=make_fdt(n,reservations,opt.get("padding",0))
            if opt.get("corrupt")=="magic":raw=b"\0"*4+raw[4:]
            if opt.get("corrupt")=="rsv":
                raw=raw[:16]+cells(0x7ffffff8)+raw[20:]
            extent=len(raw)-(1 if opt.get("corrupt")=="truncate" else 0)
            source=opt.get("source",SOURCE)
            image=opt.get("image",IMAGE)
            src_end=opt.get("source_end",source+((len(raw)+PAGE-1)&~(PAGE-1)))
            (d/"firmware").write_bytes(raw)
            cmd=[str(args.probe),str(d/"template"),str(d/"firmware"),str(d/"out"),
                 str(expected),str(opt.get("valid",1)),hex(image[0]),hex(image[1]),
                 hex(source),hex(src_end),str(opt.get("os",CAP-16)),str(opt.get("ss",CAP)),str(extent)]
            env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
                     UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
            result=sp.check_output(cmd,text=True,env=env)
            if expected==1:
                output=(d/"out").read_bytes()
                oracle(output,template,n,reservations,source,len(raw))
                print(name,result.strip(),"output_sha256="+digest(output),flush=True)
            else:
                print(name,result.strip(),flush=True)
    print("PASS native transaction",len(cases),"generated runtime controls; no final firmware FDT")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("kernel","producer","stock","probe","evidence","report"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("--candidate-dtb",type=lambda s:Path(s).resolve())
    run_tests(p.parse_args())
if __name__=="__main__":main()
