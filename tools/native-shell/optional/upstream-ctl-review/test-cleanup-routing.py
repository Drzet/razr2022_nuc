#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Execute command disable dispatch and CTL bit clearing, not hardware."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

def extract(source, name):
    start = re.search(r"^static .*\b" + name + r"\(", source, re.M).start()
    end = source.index("{", start) + 1
    depth = 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end]

def run(src, hw, adapted):
    source = Path(src).read_text()
    hw = Path(hw).read_text()
    preamble = r"""
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
typedef uint32_t u32;
#define BIT(n) (1U<<(n))
#define DPU_REG_READ(c,r) ((c)->regs[(r)])
#define DPU_REG_WRITE(c,r,v) ((c)->regs[(r)]=(v))
#define DPU_DEBUG_DRIVER(...) ((void)0)
#define DPU_ERROR(...) ((void)0)
#define DPU_ERROR_CMDENC(...) ((void)cmd_enc)
#define DRM_DEBUG_KMS(...) ((void)0)
#define DPU_ENC_DISABLED 0
#define ENC_ROLE_SLAVE 1
#define INTF_0 1
#define PINGPONG_NONE 0
#define MERGE_3D_0 1
#define WB_0 1
enum { CTL_INTF_ACTIVE,CTL_INTF_MASTER,CTL_MERGE_3D_ACTIVE,CTL_CWB_ACTIVE,
       CTL_WB_ACTIVE,CTL_DSC_ACTIVE,CTL_CDM_ACTIVE,REG_COUNT };
struct dpu_hw_blk_reg_map { u32 regs[REG_COUNT]; };
struct dpu_hw_ctl {
    struct dpu_hw_blk_reg_map hw;
    struct {
        void (*update_pending_flush_intf)(struct dpu_hw_ctl *,int);
        void (*clear_all_blendstages)(struct dpu_hw_ctl *);
        void (*set_active_lms)(struct dpu_hw_ctl *,unsigned long *);
        void (*set_active_fetch_pipes)(struct dpu_hw_ctl *,unsigned long *);
        void (*set_active_pipes)(struct dpu_hw_ctl *,unsigned long *);
    } ops;
};
struct dpu_hw_intf_cfg { unsigned merge_3d,intf,wb,cwb,dsc,cdm; };
struct dpu_hw_intf {
    int idx;
    struct {
        void (*disable_tearcheck)(struct dpu_hw_intf *);
        void (*bind_pingpong_blk)(struct dpu_hw_intf *,int);
    } ops;
};
struct dpu_hw_pp {
    struct { void (*disable_tearcheck)(struct dpu_hw_pp *); } ops;
};
struct dpu_encoder_phys_cmd { int unused; };
struct dpu_encoder_phys {
    int split_role, enable_state, has_intf_te;
    struct dpu_hw_ctl *hw_ctl;
    struct dpu_hw_intf *hw_intf;
    struct dpu_hw_pp *hw_pp;
    struct dpu_encoder_phys_cmd cmd;
};
static struct dpu_encoder_phys_cmd *to_dpu_encoder_phys_cmd(struct dpu_encoder_phys *p)
{ return &p->cmd; }
static int unbind, flush, cleanup, te, pte;
static void disable_intf_te(struct dpu_hw_intf *p) { te++; }
static void disable_pp_te(struct dpu_hw_pp *p) { pte++; }
static void bind(struct dpu_hw_intf *p,int n) { assert(n==PINGPONG_NONE); unbind++; }
static void mark(struct dpu_hw_ctl *p,int n) { flush++; }
/* Intentionally only a call witness. Not the real shared cleanup. */
static void dpu_encoder_helper_phys_cleanup(struct dpu_encoder_phys *p) { cleanup++; }
"""
    cases = r"""
static void dispatch(int slave,int intf_te)
{
    struct dpu_hw_ctl ctl={.ops={.update_pending_flush_intf=mark}};
    struct dpu_hw_intf intf={.idx=1,.ops={.disable_tearcheck=disable_intf_te,.bind_pingpong_blk=bind}};
    struct dpu_hw_pp pp={.ops={.disable_tearcheck=disable_pp_te}};
    struct dpu_encoder_phys phys={.split_role=slave,.enable_state=1,.has_intf_te=intf_te,
        .hw_ctl=&ctl,.hw_intf=&intf,.hw_pp=&pp};
    unbind=flush=cleanup=te=pte=0;
    dpu_encoder_phys_cmd_disable(&phys);
    assert(phys.enable_state==DPU_ENC_DISABLED);
    assert(te==intf_te && pte==!intf_te);
    if(ADAPTED) assert(cleanup==!slave && !unbind && !flush);
    else assert(!cleanup && unbind==1 && flush==1);
    /* Existing already-disabled guard stays effective. */
    dpu_encoder_phys_cmd_disable(&phys);
    if(ADAPTED) assert(cleanup==!slave);
    else assert(unbind==1 && flush==1);
}
int main(void)
{
    for(int slave=0;slave<2;slave++)
        for(int te=0;te<2;te++) dispatch(slave,te);
    struct dpu_hw_ctl ctl={0};
    struct dpu_hw_intf_cfg cfg={.intf=1};
    /* No hardware reset side-effects in this fixture. Actual helper
     * only clears its explicitly selected interface bit. */
    ctl.hw.regs[CTL_INTF_ACTIVE]=3;
    ctl.hw.regs[CTL_INTF_MASTER]=1;
    dpu_hw_ctl_reset_intf_cfg_v1(&ctl,&cfg);
    assert(ctl.hw.regs[CTL_INTF_ACTIVE]==2);
    assert(!ctl.hw.regs[CTL_INTF_MASTER]);
    cfg.intf=2;
    dpu_hw_ctl_reset_intf_cfg_v1(&ctl,&cfg);
    assert(!ctl.hw.regs[CTL_INTF_ACTIVE]);
    puts(ADAPTED ? "PASS: local adaptation master-only dispatch; per-interface mask" :
                   "PASS: baseline unbind/flush dispatch; per-interface mask");
    return 0;
}
"""
    functions = "\n".join(extract(source, n) for n in
                ("dpu_encoder_phys_cmd_is_master", "dpu_encoder_phys_cmd_disable"))
    functions += "\n" + extract(hw, "dpu_hw_ctl_reset_intf_cfg_v1")
    with tempfile.TemporaryDirectory() as tmp:
        c=Path(tmp)/"test.c"
        x=Path(tmp)/"test"
        c.write_text(preamble+functions+cases)
        subprocess.run(["cc","-Wall","-Wextra","-Werror",
                        "-Wno-unused-parameter","-Wno-unused-function",
                        f"-DADAPTED={int(adapted)}",str(c),"-o",str(x)],check=True)
        subprocess.run([str(x)],check=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",required=True)
    p.add_argument("--adapted",required=True)
    p.add_argument("--hw-ctl",required=True)
    a=p.parse_args()
    run(a.baseline,a.hw_ctl,False)
    run(a.adapted,a.hw_ctl,True)
