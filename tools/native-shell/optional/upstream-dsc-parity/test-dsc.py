#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the pinned actual DPU DSC allocator functions with synthetic maps."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

NAMES = ("reserved_by_other", "_dpu_rm_pingpong_next_index",
         "_dpu_rm_pingpong_dsc_check", "_dpu_rm_dsc_alloc",
         "_dpu_rm_dsc_alloc_pair", "_dpu_rm_reserve_dsc")

def extract(source, name):
    start = re.search(r"^static .*\b" + name + r"\(", source, re.M).start()
    end = source.index("{", start) + 1
    depth = 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end]

def run(source):
    source = Path(source).read_text()
    functions = "\n".join(extract(source, name) for name in NAMES)
    preamble = r"""
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
#define DPU_ERROR(...) ((void)0)
enum { PINGPONG_0=1, PINGPONG_MAX=14, DSC_0=1, DSC_MAX=9 };
struct dpu_rm { void *dsc_blks[DSC_MAX-DSC_0]; };
struct dpu_global_state {
    uint32_t dsc_to_crtc_id[DSC_MAX-DSC_0];
    uint32_t pingpong_to_crtc_id[PINGPONG_MAX-PINGPONG_0];
};
struct msm_display_topology { int num_dsc, num_intf; };
"""
    cases = r"""
int main(void)
{
    const int ns[]={1,2,4};
    int block=1;
    for(int mode=0;mode<2;mode++)
    for(int occupied=0;occupied<2;occupied++)
    for(unsigned pm=0;pm<16;pm++)
    for(unsigned dm=0;dm<16;dm++)
    for(unsigned n=0;n<3;n++) {
        struct dpu_rm rm={0};
        struct dpu_global_state s={0};
        struct msm_display_topology t={ns[n],mode?1:ns[n]};
        if(mode && n==0) continue;
        for(int i=0;i<4;i++) {
            s.pingpong_to_crtc_id[i]=(pm&(1<<i))?1:2;
            if(dm&(1<<i)) rm.dsc_blks[i]=&block;
            else if(occupied) { rm.dsc_blks[i]=&block; s.dsc_to_crtc_id[i]=2; }
        }
        int ret=_dpu_rm_reserve_dsc(&rm,&s,1,&t);
        unsigned got=0, other=0;
        for(int i=0;i<DSC_MAX-DSC_0;i++) {
            if(s.dsc_to_crtc_id[i]==1) got|=1u<<i;
            if(s.dsc_to_crtc_id[i]==2) other|=1u<<i;
        }
        printf("%d %d %u %u %d %d %u %u\n",mode,occupied,pm,dm,ns[n],ret,got,other);
    }
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp)/"test.c"
        x = Path(tmp)/"test"
        c.write_text(preamble + functions + cases)
        subprocess.run(["cc", "-Wall", "-Wextra", "-Werror",
                        "-Wno-sign-compare", str(c), "-o", str(x)], check=True)
        return [tuple(map(int, line.split())) for line in
                subprocess.check_output([str(x)], text=True).splitlines()]

def bits(mask):
    return [i for i in range(8) if mask & (1 << i)]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", required=True)
    p.add_argument("--candidate", required=True)
    a = p.parse_args()
    old, new = run(a.baseline), run(a.candidate)
    assert len(old) == len(new) == 2560
    before=after=pair_count=0
    for o, v in zip(old,new):
        mode, occupied, pp, avail, num, ret, got, other = v
        assert o[:5] == v[:5]
        assert other == ((15 ^ avail) if occupied else 0)
        assert not got & ~avail
        if mode:
            assert o == v, "paired allocator changed"
            pair_count += 1
            continue
        if o[5] == 0:
            before += 1
            assert v == o, "lost or changed baseline success"
        if ret == 0:
            after += 1
            assert len(bits(got)) == num
            assert all((d & 1) == (p & 1) for d,p in
                       zip(bits(got),bits(pp)))
        else:
            assert ret == -119, "unexpected return, expected ENAVAIL"
        # Named odd and even cases and exhaustion explicitly.
        if pp==2 and avail==15 and num==1:
            assert o[5]==-119 and ret==0 and got==2
        if pp==1 and avail==14 and num==1:
            assert o[5]==-119 and ret==0 and got==4
        if pp==2 and avail==5 and num==1:
            assert ret==-119 and got==0
        if pp==0:
            assert ret==-119 and got==0
    assert (before,after,pair_count)==(342,498,1024)
    print(f"PASS: {len(old)-pair_count} single cases: {before} -> {after} successes, "
          f"no old success lost; {pair_count} paired cases unchanged.")

if __name__ == "__main__":
    main()
