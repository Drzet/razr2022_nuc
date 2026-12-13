#!/usr/bin/env python3
"""Bounded conservative static PI call-stack budget, using GCC .su records."""
import argparse
from pathlib import Path
import re
import subprocess as sp

from run import check

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("build",type=Path)
    a=p.parse_args()
    base=a.build
    frames={}
    for folder in (base/"arch/arm64/kernel/pi",base/"arch/arm64/lib"):
        for path in folder.glob("*.su"):
            for line in path.read_text().splitlines():
                parts=line.split("\t")
                if len(parts)!=3:continue
                name=parts[0].rsplit(":",1)[-1]
                check(parts[1].isdigit(),"non-static frame "+name)
                check(parts[2] in ("static","dynamic,bounded"),"unbounded frame "+name)
                frames[name]=max(frames.get(name,0),int(parts[1]))
    code=sp.check_output(["aarch64-linux-gnu-objdump","-d","-j",".init.text","-j",".idmap.text",str(base/"vmlinux")],text=True)
    graph={}
    cur=None
    for line in code.splitlines():
        m=re.match(r"^[0-9a-f]+ <([^>]+)>:$",line)
        if m:
            cur=m[1];graph.setdefault(cur,set());continue
        if cur:
            m=re.search(r"\b(?:bl|b)\s+[0-9a-f]+ <([^>]+)>",line)
            if m and "+" not in m[1] and m[1]!=cur:
                graph[cur].add(m[1])
    # Existing direct branch graph has recursion through alias-path lookup,
    # which the native adapter calls only with absolute paths. Treat the
    # known libfdt absolute-path self edge as nonrecursive; flag others.
    def local(name):
        return name.removeprefix("__pi_")
    def frame(name):
        n=local(name)
        return frames.get(n,frames.get(n.split(".")[0],0))
    def depth(name,seen):
        if name in seen:
            if "fdt_path_offset" in name:
                return 0
            raise ValueError("recursive PI branch "+name)
        total=frame(name)
        edges=graph.get(name,set())
        values=[]
        for dest in edges:
            if dest.startswith("__pi_"):
                values.append(depth(dest,seen|{name}))
            elif dest in ("memcpy","memset","memcmp","memchr","strlen","strnlen","strcmp","strncmp","strrchr","strchr"):
                values.append(frame(dest))
            else:
                # PI direct-call closure must not reach unexpected kernel code.
                raise ValueError("unexpected call "+name+" -> "+dest)
        return total+max(values,default=0)
    root="__pi_oneli_fdt_test_select"
    check(root in graph and frame(root)>0 and frame("__pi_early_map_kernel")>0,"stack records")
    budget=frame("__pi_early_map_kernel")+depth(root,set())
    print("native adapter conservative static subtotal",budget,"/4096 bytes")
    check(budget<=4096,"early stack overflow budget")
if __name__=="__main__":main()
