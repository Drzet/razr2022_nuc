#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""N1 targeted generated fixtures; compare exact baseline and candidate."""
import argparse
import copy
import hashlib
import os
from pathlib import Path
import subprocess as sp
import tempfile

from native_run import (RM, CH, MEM, IMAGE, SOURCE, PAGE, CAP, HEADER,
                        cells, num, string, make_fdt, recovered_fixture,
                        evidence, dt, oracle, check, digest)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("kernel", "stock", "report", "template", "baseline", "probe"):
        p.add_argument(arg, type=lambda x: Path(x).resolve())
    a = p.parse_args()
    rows, _ = evidence(a.stock, a.kernel)
    base, _ = recovered_fixture(rows, a.report)
    template = a.template.read_bytes()
    template_nodes = dt["parse_fdt"](template)
    env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
               UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    sp.run([str(a.probe), "--reason-selftest"], check=True, env=env)
    cases = []
    ram = RM + "/ramoops_mem"
    placeholder = RM + "/trust_ui_vm_vblk0_ring@e55fc000"
    annotation = RM + "/mmi_annotate_mem_region"
    pool = RM + "/linux,cma"
    def add(name, status, reason, edit=lambda n:None, **kw):
        nodes = copy.deepcopy(base)
        edit(nodes)
        cases.append((name, status, reason, nodes, kw))
    add("selected", 1, 0)
    add("root-chosen-alias", 9, 1, lambda n:n.update({"/chosen@0":{}}))
    add("root-rm-alias", 9, 1, lambda n:n.update({"/reserved-memory@0":{}}))
    add("root-missing-chosen", 9, 1, lambda n:n.pop(CH))
    add("root-missing-rm", 9, 1,
        lambda n:[n.pop(k) for k in list(n) if k==RM or k.startswith(RM+"/")])
    add("ddr-children", 9, 2, lambda n:n.update({"/ddr-regions/fixture":{}}))
    add("ddr-keys", 9, 3, lambda n:n["/ddr-regions"].update({"fixture":b""}))
    add("mem-offline-active", 9, 4, lambda n:n.update({"/mem-offline":{}}))
    add("mem-offline-disabled", 1, 0, lambda n:n.update({"/mem-offline":{"status":string("disabled")}}))
    add("efi", 9, 5, lambda n:n.update({"/firmware":{},"/firmware/efi":{}}))
    add("placeholder-metadata", 9, 6, lambda n:n[placeholder].update({"gunyah-label":cells(99)}))
    add("placeholder-dynamic", 9, 7, lambda n:n[placeholder].update(size=num(0x100000)))
    add("dynamic-grammar", 9, 8, lambda n:n[pool].pop("reusable"))
    add("placeholder-fixed", 9, 9, lambda n:n[placeholder].update(reg=num(0xe55fc000,0x4000)))
    add("ramoops-extra-key", 9, 10, lambda n:n[ram].update({"fixture":b""}))
    add("fixed-properties", 9, 11, lambda n:n[annotation].update({"fixture":b""}))
    add("fixed-compatible", 9, 12, lambda n:n[annotation].update(compatible=string("fixture,unknown")))
    add("first-root-over-reservation", 9, 1,
        lambda n:(n.update({"/chosen@0":{}}),n[ram].update({"fixture":b""})))
    add("first-ddr-child-over-keys", 9, 2,
        lambda n:(n.update({"/ddr-regions/fixture":{}}),n["/ddr-regions"].update({"fixture":b""})))
    add("first-ddr-over-mem-offline", 9, 3,
        lambda n:(n["/ddr-regions"].update({"fixture":b""}),n.update({"/mem-offline":{}})))
    add("first-reservation-before-later", 9, 12,
        lambda n:(n[annotation].update(compatible=string("fixture,unknown")),n[pool].pop("reusable")))
    add("early-identity", 4, 0, lambda n:n["/"].update({"qcom,board-id":cells(0x45,0xc1a0)}))
    add("early-malformed", 3, 0, corrupt=True, valid=0)
    add("early-bounds", 2, 0, scratch=8*1024, valid=0)
    add("early-chosen-before-reservation", 6, 0,
        lambda n:(n[CH].pop("linux,initrd-end"),n[ram].update({"fixture":b""})))
    # Ramoops remains an exclusion, never a driver activation. Some unsafe
    # layouts intentionally pass the old exclusion-only policy.
    add("ramoops-absent", 1, 0, lambda n:n.pop(ram))
    add("ramoops-bad-reg-length", 8, 0, lambda n:n[ram].update(reg=cells(1)))
    add("ramoops-duplicate-span", 8, 0, lambda n:n.update({RM+"/duplicate-ramoops":copy.deepcopy(n[ram])}))
    add("ramoops-conflicting-image", 8, 0, image=(0xae000000,0xae060000))
    add("ramoops-wrong-address", 9, 10, lambda n:n[ram].update(reg=num(0xae100000,0x60000)))
    add("ramoops-wrong-size", 9, 10, lambda n:n[ram].update(reg=num(0xae000000,0x50000)))
    add("ramoops-wrong-layout", 1, 0, lambda n:n[ram].update({"record-size":cells(0x80000)}))
    add("ramoops-malformed-layout", 1, 0, lambda n:n[ram].update({"record-size":b"\x01"}))
    add("ramoops-no-map-missing", 1, 0, lambda n:n[ram].pop("no-map"))
    add("ramoops-no-map-malformed", 8, 0, lambda n:n[ram].update({"no-map":cells(1)}))
    with tempfile.TemporaryDirectory() as directory:
        d = Path(directory)
        for name, status, reason, nodes, opt in cases:
            raw=make_fdt(nodes,[HEADER])
            if opt.get("corrupt"): raw=b"\0"*4+raw[4:]
            firmware=d/"firmware"
            firmware.write_bytes(raw)
            image=opt.get("image",IMAGE)
            source_end=SOURCE+((len(raw)+PAGE-1)&~(PAGE-1))
            common=[str(a.template),str(firmware)]
            tail=[str(status),str(opt.get("valid",1)),hex(image[0]),hex(image[1]),
                  hex(SOURCE),hex(source_end),str(CAP-16),str(opt.get("scratch",CAP)),str(len(raw))]
            old=d/"old"; new=d/"new"
            for file in (old,new):
                file.unlink(missing_ok=True)
            previous=sp.check_output([str(a.baseline),*common,str(old),*tail],text=True,env=env).strip()
            result=sp.check_output([str(a.probe),*common,str(new),*tail,str(reason)],text=True,env=env).strip()
            check(result==f"reason={reason} {previous}",name+" status/reason")
            if status==1:
                check(old.read_bytes()==new.read_bytes(),name+" exact selected bytes")
                oracle(new.read_bytes(),template_nodes,nodes,[HEADER],SOURCE,len(raw))
                print(name,result,"output_sha256="+digest(new.read_bytes()),flush=True)
            else:
                check(not old.exists() and not new.exists(),name+" fallback/no output")
                print(name,result,flush=True)
    print("PASS N1",len(cases),"targeted generated controls; baseline decision/bytes unchanged",flush=True)

if __name__=="__main__":main()
