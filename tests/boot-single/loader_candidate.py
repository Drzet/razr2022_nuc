#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Direct tests of the isolated loader-fixup PI parser against N1.
No production input is stripped: metadata-free copies are baseline oracles only.
"""
import argparse
import copy
import os
from pathlib import Path
import struct
import subprocess as sp
import tempfile

from native_run import (RM, CH, MEM, IMAGE, SOURCE, PAGE, CAP, HEADER, BANKS,
                        cells, num, string, make_fdt, recovered_fixture,
                        evidence, dt, oracle, check, digest)

DDR = "/ddr-regions"
REGION_KEYS = ("region0", "region1", "region2", "region3")
# Corrected reviewer writer analysis: four records; vendor reader supports ten.
CHOSEN_KEY = "mmi,bootconfig"
TYPE_KEY = "ddr_device_type"
# Negative controls only: corrected reviewer analysis reports no rank/HBB writes.
RANK_UNKNOWN = "ddr_device_rank_ch_FIXTURE"
HBB_UNKNOWN = "ddr_device_hbb_ch_FIXTURE_rank"
LIMIT = 1 << 48
TEXT_LIMIT = 4096  # proposed conservative bound, not a verified loader maximum
REGION = num(BANKS[0][0], 0x2000000, 0, 0, 2)
REGION2 = num(BANKS[0][0]+0x2000000, 0x2000000, 0, 16, 2)
TEXT = string("androidboot.device=fixture\nandroidboot.radio=fixture\n")
TYPE = cells(8)


class Duplicate(dict):
    """make_fdt uses items(); keep a second identical property in the FDT."""
    def __init__(self, props, key):
        super().__init__(props)
        self.key = key

    def items(self):
        return list(super().items()) + [(self.key, self[self.key])]


def padded(raw, target):
    check(len(raw) <= target, "synthetic padding")
    return raw[:4]+cells(target)+raw[8:]+bytes(target-len(raw))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("kernel", "stock", "report", "template", "baseline", "probe"):
        p.add_argument(arg, type=lambda x: Path(x).resolve())
    a = p.parse_args()
    rows, _ = evidence(a.stock, a.kernel)
    base, _ = recovered_fixture(rows, a.report)
    template = a.template.read_bytes()
    check(digest(template) == "4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065", "template pin")
    template_nodes = dt["parse_fdt"](template)
    env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
               UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    sp.run([str(a.probe), "--reason-selftest"], check=True, env=env)

    def combined(n):
        n[DDR].update(region0=REGION, region1=REGION2)
        n[CH][CHOSEN_KEY] = TEXT
        n[MEM][TYPE_KEY] = TYPE

    cases = []
    def add(name, status, reason, edit=lambda n:None, model=None, **kw):
        n = copy.deepcopy(base)
        edit(n)
        cases.append((name,status,reason,n,model,kw))

    # Isolate each existing gate and exercise first-failure order.
    add("baseline",1,0,model=1)
    add("combined",9,3,combined,model=1)
    add("four-regions",9,3,lambda n:(combined(n),n[DDR].update({
        "region2":num(BANKS[0][0]+0x4000000,0x2000000,0,32,2),
        "region3":num(BANKS[0][0]+0x6000000,0x2000000,0,48,2)})),model=1)
    add("five-regions",9,3,lambda n:n[DDR].update({
        "region"+str(i):num(BANKS[0][0]+i*0x2000000,0x2000000,0,i*16,2) for i in range(5)}),model="reject")
    add("combined-with-unreviewed-rank-hbb",9,3,
        lambda n:(combined(n),n[MEM].update({RANK_UNKNOWN:cells(1),HBB_UNKNOWN:cells(1)})),model=5)
    add("chosen-plus-memory",6,0,lambda n:(n[CH].update({CHOSEN_KEY:TEXT}),n[MEM].update({TYPE_KEY:TYPE})),model=1)
    add("DDR-only",9,3,lambda n:n[DDR].update(region0=REGION),model=1)
    add("chosen-only",6,0,lambda n:n[CH].update({CHOSEN_KEY:TEXT}),model=1)
    add("memory-only",5,0,lambda n:n[MEM].update({TYPE_KEY:TYPE}),model=1)
    add("memory-type7",5,0,lambda n:n[MEM].update({TYPE_KEY:cells(7)}),model=1)
    add("rank-unknown-only",5,0,lambda n:n[MEM].update({RANK_UNKNOWN:cells(1)}),model="reject")
    add("hbb-unknown-only",5,0,lambda n:n[MEM].update({HBB_UNKNOWN:cells(1)}),model="reject")
    for name,b in (("empty",b""),("39bytes",REGION[:-1]),("41bytes",REGION+b"x"),("oversized",REGION*2),
                   ("zero-size",num(BANKS[0][0],0,0,0,2)),
                   ("wrap",num((1<<64)-PAGE,2*PAGE,0,0,2)),
                   ("offset",num(BANKS[0][0],PAGE,PAGE,0,2)),
                   ("index-over-byte",num(BANKS[0][0],0x2000000,0,256,2)),
                   ("granule-over-u32",num(BANKS[0][0],0x2000000,0,0,1<<32)),
                   ("granule",num(BANKS[0][0],0x2000000,0,0,3)),
                   ("past-PA-limit",num(LIMIT,0x2000000,0,0,2))):
        add("DDR-"+name,9,3,lambda n,b=b:n[DDR].update(region0=b),model="reject")
    add("DDR-gap",9,3,lambda n:n[DDR].update(region1=REGION),model="reject")
    add("DDR-index4",9,3,lambda n:n[DDR].update(region4=REGION),model="reject")
    add("DDR-index10",9,3,lambda n:n[DDR].update(region10=REGION),model="reject")
    add("DDR-noncanonical",9,3,lambda n:n[DDR].update(region00=REGION),model="reject")
    add("DDR-overlap",9,3,lambda n:n[DDR].update(region0=REGION,region1=REGION),model="reject")
    add("DDR-mixed",9,3,lambda n:n[DDR].update(region0=REGION,unknown=b""),model="reject")
    add("DDR-duplicate",9,3,lambda n:n.update({DDR:Duplicate({"region0":REGION},"region0")}),model="reject")
    add("DDR-child-first",9,2,lambda n:(combined(n),n.update({DDR+"/child":{}})),model="reject")
    # libfdt can resolve a name without an @ suffix to a suffixed node.
    add("DDR-alias",9,3,lambda n:(n.pop(DDR),n.update({DDR+"@0":{"region0":REGION}})),model="reject")
    for name,b in (("empty",b""),("unterminated",TEXT[:-1]),("embedded-NUL",b"x\0y\0"),
                   ("control-byte",b"x\x01\0"),("oversized",b"x"*TEXT_LIMIT+b"\0")):
        add("chosen-"+name,6,0,lambda n,b=b:n[CH].update({CHOSEN_KEY:b}),model="reject")
    add("chosen-discard-not-merge",6,0,lambda n:n[CH].update({CHOSEN_KEY:string("mem=256M\nrdinit=/fixture\n")}),model=1)
    add("chosen-mixed",6,0,lambda n:n[CH].update({CHOSEN_KEY:TEXT,"fixture,unknown":b""}),model=6)
    add("chosen-duplicate",6,0,lambda n:n.update({CH:Duplicate(dict(n[CH],**{CHOSEN_KEY:TEXT}),CHOSEN_KEY)}),model="reject")
    for name,b in (("empty",b""),("3bytes",b"\0"*3),("8bytes",num(8)),("unknown-type",cells(9)),
                   ("oversized",cells(*([8]*16)))):
        add("memory-"+name,5,0,lambda n,b=b:n[MEM].update({TYPE_KEY:b}),model="reject")
    add("memory-mixed",5,0,lambda n:n[MEM].update({TYPE_KEY:TYPE,"hotpluggable":b""}),model=5)
    add("memory-duplicate",5,0,lambda n:n.update({MEM:Duplicate(dict(n[MEM],**{TYPE_KEY:TYPE}),TYPE_KEY)}),model="reject")
    # Original first-rejection order and later protection must survive hypothetical discard.
    add("root-first",9,1,lambda n:(combined(n),n.update({"/chosen@0":{}})),model=9,model_reason=1)
    add("active-offline-masked",9,3,lambda n:(combined(n),n.update({"/mem-offline":{}})),model=9,model_reason=4)
    add("active-offline-alone",9,4,lambda n:n.update({"/mem-offline":{}}),model=9,model_reason=4)
    add("EFI-masked",9,3,lambda n:(combined(n),n.update({"/firmware":{},"/firmware/efi":{}})),model=9,model_reason=5)
    add("forbidden-bootargs",9,3,lambda n:(combined(n),n[CH].update(bootargs=string("mem=256M"))),model=6)
    add("bad-seed",9,3,lambda n:(combined(n),n[CH].update({"kaslr-seed":cells(1)})),model=6)
    add("bad-initrd",9,3,lambda n:(combined(n),n[CH].pop("linux,initrd-end")),model=6)
    add("usable-outside",9,3,lambda n:(combined(n),n[CH].update({"linux,usable-memory-range":num(0xf0000000,0x1000000)})),model=5)
    add("protected-image-overlap",9,3,combined,model=7,source=IMAGE[0])
    add("protected-reservation-overlap",9,3,lambda n:(combined(n),n.update({RM+"/fixture-conflict":{"reg":num(IMAGE[0],PAGE)}})),model=8)
    add("dynamic-fit-failure",9,3,lambda n:(combined(n),n[RM+"/mem_dump_region"].update({"alloc-ranges":num(0x100800000,0x200000)})),model=10)
    add("nokaslr",9,3,lambda n:(combined(n),n[CH].update(bootargs=string("console=ttyMSM0,115200n8 nokaslr"))),model=1)
    add("disabled-offline",9,3,lambda n:(combined(n),n.update({"/mem-offline":{"status":string("disabled")}})),model=1)

    add("DDR-topology-not-allocator",9,3,lambda n:n[DDR].update(region0=num(0x40000000,0x2000000,0,0,2)),model=1)
    add("DDR-two-nodes",9,3,lambda n:(n[DDR].update(region0=REGION),n.update({DDR+"@0":{}})),model="reject")
    add("DDR-zero-granule",9,3,lambda n:n[DDR].update(region0=num(BANKS[0][0],0x2000000,0,0,0)),model=1)
    add("DDR-zero-granule-offset",9,3,lambda n:n[DDR].update(region0=num(BANKS[0][0],0x2000000,PAGE,0,0)),model="reject")
    add("DDR-bad-first-over-offline",9,3,lambda n:(n[DDR].update(region0=b"x"),n.update({"/mem-offline":{}})),model="reject")
    add("offline-duplicate-status",9,3,lambda n:(combined(n),n.update({"/mem-offline":Duplicate({"status":string("disabled")},"status")})),model=9,model_reason=4)
    add("offline-alias",9,3,lambda n:(combined(n),n.update({"/mem-offline@0":{"status":string("disabled")}})),model=9,model_reason=4)
    add("offline-other-compatible",9,3,lambda n:(combined(n),n.update({"/soc/fixture-offline":{"compatible":string("qcom,mem-offline")}})),model=9,model_reason=4)
    add("offline-two-nodes",9,3,lambda n:(combined(n),n.update({"/mem-offline":{"status":string("disabled")},"/mem-offline@0":{}})),model=9,model_reason=4)
    add("offline-malformed-status",9,3,lambda n:(combined(n),n.update({"/mem-offline":{"status":b"disabled"}})),model=9,model_reason=4)
    add("offline-nested",9,3,lambda n:(combined(n),n.update({"/soc/mem-offline":{"status":string("disabled")}})),model=9,model_reason=4)
    add("memory-type-wrong-node",5,0,lambda n:(n[MEM].update(reg=num(BANKS[0][0],BANKS[0][1]-BANKS[0][0])),n.update({"/memory@100000000":{"device_type":string("memory"),"reg":num(0x100000000,0x40000000),TYPE_KEY:TYPE}})),model=5)
    add("chosen-at-limit",6,0,lambda n:n[CH].update({CHOSEN_KEY:b"x"*4095+b"\0"}),model=1)
    add("chosen-non-ascii",6,0,lambda n:n[CH].update({CHOSEN_KEY:b"\xff\0"}),model="reject")
    with tempfile.TemporaryDirectory(prefix="loader-fixup-direct-") as directory:
        d = Path(directory)
        fw, out = d/"fixture", d/"out"
        def run(raw, status, reason, source=SOURCE, probe=a.probe):
            fw.write_bytes(raw)
            out.unlink(missing_ok=True)
            end = source+((len(raw)+PAGE-1)&~(PAGE-1))
            args=[str(probe),str(a.template),str(fw),str(out),str(status),"1",
                  hex(IMAGE[0]),hex(IMAGE[1]),hex(source),hex(end),str(CAP-16),str(CAP),str(len(raw)),str(reason)]
            result=sp.check_output(args,text=True,env=env).strip()
            check(result==f"reason={reason} status={status} valid=1","exact producer result")
            check(fw.read_bytes()==raw,"fixture file changed")
            check(out.exists()==(status==1),"fallback output")
            return out.read_bytes() if status==1 else None
        counts=[0,0,0]
        for name,status,reason,n,model,kw in cases:
            src=kw.get("source",SOURCE)
            raw=make_fdt(n,[HEADER])
            run(raw,status,reason,src,probe=a.baseline)
            if model=="reject":
                expected,why=status,reason
            else:
                expected,why=model,kw.get("model_reason",0)
            got=run(raw,expected,why,src)
            counts[0]+=1
            if expected==1:
                reference=copy.deepcopy(n)
                reference[DDR]={k:v for k,v in reference.get(DDR,{}).items() if k not in REGION_KEYS}
                reference[CH].pop(CHOSEN_KEY,None)
                reference[MEM].pop(TYPE_KEY,None)
                ref=make_fdt(reference,[HEADER])
                check(len(ref)<=len(raw),name+" reference extent")
                want=run(padded(ref,len(raw)),1,0,src,probe=a.baseline)
                check(got==want,name+" exact selected bytes")
                oracle(got,template_nodes,reference,[HEADER],src,len(raw))
                counts[1]+=1
                print(name,f"N1={status}/1/{reason} candidate=1/1/0 output_sha256="+digest(got),flush=True)
            else:
                counts[2]+=1
                print(name,f"N1={status}/1/{reason} candidate={expected}/1/{why}",flush=True)
        print(f"PASS direct parser {counts[0]} controls; {counts[1]} byte-identical selections, {counts[2]} rejections",flush=True)

if __name__=="__main__":
    main()
