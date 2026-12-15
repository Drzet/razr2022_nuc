#!/usr/bin/env python3
"""Synthetic stock-derived fixture only, actual pinned producer templates."""
import argparse
import json
from pathlib import Path
import tempfile
import replay_oneli_rng512_placement as r
from native_run import evidence,recovered_fixture,make_fdt,num,string,CH,MEM,HEADER
from chosen_discard_fixture import full
from loader_candidate import REGION,TEXT,TYPE
def main():
    import sys
    kernel,dtc,producer,old,stock,report=map(Path,sys.argv[1:])
    rows,_=evidence(stock,kernel)
    base,_=recovered_fixture(rows,report)
    base["/ddr-regions"]["region0"]=REGION
    base[CH]["mmi,bootconfig"]=TEXT
    base[MEM]["ddr_device_type"]=TYPE
    full(base)
    # Synthetic addresses are known-good from previous host fixtures,
    # not physical handset observations. Second x0 deliberately overlaps.
    text=0xa8000000; start=0x100200000; end=start+0x10000
    raw=make_fdt(base,[HEADER]);args=string("rdinit=/init fixture=synthetic")
    with tempfile.TemporaryDirectory(prefix="rng512-model-fixture-") as tmp:
        root=Path(tmp);f=root/"source";f.write_bytes(raw)
        a=root/"args";a.write_bytes(args)
        c=root/"context.json"
        row=dict(kernel_text_pa=hex(text),fdt_x0_pas=["0xab000000",hex(text),"0x85700000"],
            initrd_start_pa=hex(start),initrd_end_pa=hex(end),pa_bits=48,
            evidence={k:dict(kind="hypothesis",reference="synthetic only") for k in r.EVIDENCE_KEYS})
        obj=dict(schema=r.SCHEMA,source_fdt_sha256=r.sha(raw),bootargs_sha256=r.sha(args),cases=[row])
        c.write_text(json.dumps(obj))
        ns=argparse.Namespace(producer=producer,led_producer=old,fdt=f,bootargs=a,context=c,
                              kernel_tree=kernel,dtc_tree=dtc,image=None,vendor_boot=None,loaded_initrd=None)
        got=r.run(ns)
        assert got["old_linked_span"]==got["new_linked_span"]==37814272 and not got["all_placements_owner_labeled_evidenced"]
        assert got["physical_boot_validated"] is False and got["actual_pre_selector_capture_replayed"] is False
        results=got["results"]
        tup=lambda v:tuple(v[k] for k in ("status","valid","reason","site"))
        assert tup(results[0]["old"])==(6,1,0,11) and tup(results[0]["corrected"])==(1,1,0,0),results[0]
        assert tup(results[1]["corrected"])==(2,0,0,0) and results[1]["overlaps"]["kernel_fdt"]
        assert tup(results[2]["old"])==(6,1,0,11) and tup(results[2]["corrected"])==(7,1,0,0),results[2]
        assert f.read_bytes()==raw and a.read_bytes()==args
        for change in (dict(fdt_x0_pas=[]),dict(pa_bits=99),dict(initrd_end_pa=hex(start)),
                       dict(evidence={})):
            bad=dict(obj,cases=[dict(row,**change)])
            try:r.context(json.dumps(bad).encode(),raw,args,52)
            except r.Gate:pass
            else:raise AssertionError("bad context accepted")
        print("PASS actual producer identities, exact linked spans and synthetic old site11/new SELECTED, BOUNDS, PLACEMENT; four context rejects")
if __name__=="__main__":main()
