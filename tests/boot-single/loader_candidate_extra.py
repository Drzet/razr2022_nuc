#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exact duplicate node controls on original and candidate production parsers."""
import copy
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from native_run import (evidence,recovered_fixture,make_fdt,RM,CH,MEM,CAP,PAGE,HEADER,IMAGE,SOURCE,cells,num,string)
from loader_candidate import DDR,REGION,TEXT,TYPE

class DuplicateNodes(dict):
    def __init__(self,nodes,path):
        super().__init__(nodes)
        self.path=path
    def __iter__(self):
        return iter(list(super().__iter__())+[self.path])

kernel,stock,report,template,baseline,probe=(Path(x).resolve() for x in sys.argv[1:])
rows,_=evidence(stock,kernel)
base,_=recovered_fixture(rows,report)
env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
         UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
cases=[]
def add(name,path,edit,old,new):
    n=copy.deepcopy(base)
    edit(n)
    cases.append((name,DuplicateNodes(n,path),old,new))
add("duplicate-ddr",DDR,lambda n:n[DDR].update(region0=REGION),(9,3),(9,3))
add("duplicate-offline","/mem-offline",lambda n:(n[DDR].update(region0=REGION),
    n.update({"/mem-offline":{"status":string("disabled")}})),(9,3),(9,4))
add("duplicate-memory",MEM,lambda n:n[MEM].update(ddr_device_type=TYPE),(5,0),(5,0))
add("duplicate-chosen",CH,lambda n:n[CH].update({"mmi,bootconfig":TEXT}),(9,1),(9,1))
with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    for name,n,old,new in cases:
        raw=make_fdt(n,[HEADER])
        (d/"input").write_bytes(raw)
        for exe,(status,reason) in ((baseline,old),(probe,new)):
            out=d/"out"
            args=[str(exe),str(template),str(d/"input"),str(out),str(status),"1",
                  hex(IMAGE[0]),hex(IMAGE[1]),hex(SOURCE),hex(SOURCE+((len(raw)+PAGE-1)&~(PAGE-1))),
                  str(CAP-16),str(CAP),str(len(raw)),str(reason)]
            sp.run(args,env=env,check=True,stdout=sp.PIPE)
            assert not out.exists()
        print("PASS",name,"N1",old,"candidate",new,flush=True)
print("PASS 4 exact duplicate-node production parser controls",flush=True)
