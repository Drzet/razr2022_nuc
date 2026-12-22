#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host test: compile the real GMU functions of two kernel trees against a fake GMU.

usage: test_patches.py CONTROL_TREE CANDIDATE_TREE [CANDIDATE_DTB]
CONTROL has the default patches, CANDIDATE has g01-g11 on top. The control must
show each problem and the candidate must not. It models registers and message
queues only and says nothing about the phone. g06 and g08 are compile-only.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

A = "drivers/gpu/drm/msm/adreno/"
MHZ = [0, 200, 451, 547, 681, 768, 1555, 1708, 2092, 2736, 3196, 3350]  # qcom,bus-table-ddr
KBPS = [m * 4000000 // 1024 for m in MHZ]
# qcom,bus-freq per GPU MHz, cape-gpu.dtsi 90fa7be1db5b
LEVEL = {900: 11, 862: 11, 815: 11, 765: 10, 710: 10, 645: 8, 580: 8, 515: 6, 439: 6, 364: 3, 324: 2, 285: 2, 220: 2}


def func(tree, path, name, optional=False):
    s = (Path(tree) / A / path).read_text()
    m = re.search(r"^[a-z][^\n;{}#]*\b" + name + r"\([^;{]*\)\n\{.*?^\}\n", s, re.M | re.S)
    if not m and not optional:
        raise SystemExit(f"{name} not found in {path}")
    return m.group(0) if m else ""


def run(*parts):
    with tempfile.TemporaryDirectory() as d:
        c = Path(d) / "t.c"
        c.write_text("\n".join(parts))
        subprocess.run(["gcc", "-Wall", "-Wno-unused", "-Wno-misleading-indentation", "-Werror", "-o", d + "/t", str(c)], check=True)
        out = subprocess.run([d + "/t"], check=True, capture_output=True, text=True).stdout
        return out.split("\n")[:-1]


BASE = r"""
#include <stdio.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
typedef uint32_t u32; typedef uint16_t u16; typedef uint8_t u8; typedef uint64_t u64; typedef int32_t s32;
typedef u32 __le32; typedef u16 __le16;
#define BIT(n) (1u << (n))
#define ARRAY_SIZE(a) (sizeof(a) / sizeof(*(a)))
#define container_of(p, t, m) ((t *)((char *)(p) - __builtin_offsetof(t, m)))
#define IS_ERR(p) ((unsigned long)(p) > (unsigned long)-4096)
#define PTR_ERR(p) ((long)(p))
#define WARN(c, ...) (c)
#define min_t(t, a, b) ((t)(a) < (t)(b) ? (t)(a) : (t)(b))
#define DRM_DEV_ERROR(d, ...) printf(__VA_ARGS__)
#define dev_err_ratelimited(d, ...) printf(__VA_ARGS__)
#define dev_err(d, ...) printf(__VA_ARGS__)
"""

HFI = r"""
#define REG_A6XX_GMU_GMU2HOST_INTR_INFO 1
#define REG_A6XX_GMU_GMU2HOST_INTR_CLR 2
#define REG_A6XX_GMU_GMU2HOST_INTR_MASK 3
#define REG_A6XX_GMU_HOST2GMU_INTR_SET 4
#define A6XX_GMU_GMU2HOST_INTR_INFO_MSGQ BIT(0)
#define A6XX_GMU_GMU2HOST_INTR_INFO_CM3_FAULT BIT(23)
#define A6XX_HFI_IRQ_MASK A6XX_GMU_GMU2HOST_INTR_INFO_CM3_FAULT
#define HFI_HEADER_SIZE(h) (((h) >> 8) & 0xff)
#define HFI_HEADER_ID(h) ((h) & 0xff)
#define HFI_HEADER_SEQNUM(h) (((h) >> 20) & 0xfff)
#define HFI_F2H_MSG_ERROR 100
#define HFI_RESPONSE_QUEUE 1
#define HFI_HISTORY_SZ 8
#define ALIGN(x, a) (((x) + (a) - 1) & ~((a) - 1))
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x, v) ((x) = (v))
#define dma_mb()
#define BUG_ON(x) do { if (x) return -1; } while (0)
#define msecs_to_jiffies(x) (x)
#define IRQ_HANDLED 1
#define IRQ_NONE 0
typedef int irqreturn_t;
struct a6xx_hfi_queue_header { u32 read_index, write_index, size, rx_request; };
struct a6xx_hfi_queue { struct a6xx_hfi_queue_header *header; u32 *data; s32 history[8]; u8 history_idx; };
struct a6xx_hfi_msg_response { u32 header, ret_header, error, payload[16]; };
struct a6xx_hfi_msg_error { u32 header, code; };
struct completion { bool done; };
struct a6xx_gmu { bool legacy; void *dev; struct a6xx_hfi_queue queues[2]; };
struct a6xx_gpu { struct a6xx_gmu gmu; struct { struct completion fault_coredump_done; } base; };
static const char *a6xx_hfi_msg_id[] = { [30] = "HFI_H2F_MSG_GX_BW_PERF_VOTE" };
static u32 info, mask; static int faults, late_irq; static struct a6xx_gpu g;
static irqreturn_t a6xx_hfi_irq(int irq, void *data);
static u32 gmu_read(struct a6xx_gmu *x, u32 r) { return info; }
static void gmu_write(struct a6xx_gmu *x, u32 r, u32 v)
{ if (r == REG_A6XX_GMU_GMU2HOST_INTR_CLR) info &= ~v; if (r == REG_A6XX_GMU_GMU2HOST_INTR_MASK) mask = v; }
static void a6xx_gmu_fault(struct a6xx_gmu *x) { faults++; }
static bool completion_done(struct completion *c) { return c->done; }
static int unbounded;
static void wait_for_completion(struct completion *c) { unbounded = 1; c->done = true; }
static unsigned long wait_for_completion_timeout(struct completion *c, unsigned long t) { return c->done; }
/* the late interrupt is taken after the GMU set its bit, before the poll reads it */
#define gmu_poll_timeout(gmu, reg, val, cond, us, tmo) ({ int _r = -ETIMEDOUT; \
 if (late_irq) { late_irq = 0; a6xx_hfi_irq(0, gmu); } \
 for (int _i = 0; _i < 10; _i++) { val = info; if (cond) { _r = 0; break; } } _r; })
"""

HFI_MAIN = r"""
static struct a6xx_hfi_queue_header hdr = { .size = 1024 }; static u32 buf[1024];
static void answer(u32 seq)
{ u32 i = hdr.write_index; buf[i] = 4 << 8; buf[i + 1] = seq << 20; buf[i + 2] = 0; buf[i + 3] = 0;
  hdr.write_index = (i + 4) % 1024; info |= BIT(0); }
int main(void)
{ g.gmu.queues[1].header = &hdr; g.gmu.queues[1].data = buf; g.base.fault_coredump_done.done = true;
  answer(3553); late_irq = 1;
  printf("vote: %d\n", a6xx_hfi_wait_for_ack(&g.gmu, 30, 3553, NULL, 0));
  answer(3554);
  printf("next: %d\n", a6xx_hfi_wait_for_ack(&g.gmu, 30, 3554, NULL, 0));
  info = BIT(15) | BIT(0); a6xx_hfi_irq(0, &g.gmu); printf("bit 15: faults %d, answer %s\n", faults, info & 1 ? "kept" : "lost");
  faults = 0; info = BIT(23); g.gmu.legacy = true; a6xx_hfi_irq(0, &g.gmu); printf("v1 bit 23: faults %d\n", faults);
  info = 0; g.base.fault_coredump_done.done = false;
  int r = a6xx_hfi_wait_for_msg_interrupt(&g.gmu, 30, 1); printf("dump: %d, %s\n", r, unbounded ? "waits for ever" : "bounded");
  return 0; }
"""


def hfi(t):
    return run(BASE, HFI, func(t, "a6xx_gmu.c", "a6xx_gmu_cm3_fault_bit", True), func(t, "a6xx_gmu.c", "a6xx_hfi_irq"),
               *(func(t, "a6xx_hfi.c", n) for n in ("a6xx_hfi_queue_read", "a6xx_hfi_wait_for_msg_interrupt",
                                                  "a6xx_hfi_wait_for_ack")), HFI_MAIN)


RESUME = r"""
#define REG_A6XX_GMU_AO_HOST_INTERRUPT_CLR 10
#define REG_A6XX_GMU_AO_HOST_INTERRUPT_MASK 11
#define REG_A6XX_GMU_GENERAL_7 12
#define REG_A7XX_CX_MISC_TCM_RET_CNTL 13
#define A6XX_GMU_IRQ_MASK 0
#define GMU_WARM_BOOT 0
#define GMU_COLD_BOOT 1
struct msm_gpu { struct { int dev; } *pdev; }; struct adreno_gpu { struct msm_gpu base; };
"""

RESUME_MAIN = r"""
#define REG_A6XX_GMU_GMU2HOST_INTR_CLR 2
#define REG_A6XX_GMU_GMU2HOST_INTR_MASK 3
#define A6XX_GMU_GMU2HOST_INTR_INFO_CM3_FAULT BIT(23)
#define A6XX_HFI_IRQ_MASK A6XX_GMU_GMU2HOST_INTR_INFO_CM3_FAULT
struct a6xx_gmu { bool initialized, hung, legacy; void *dev, *core_clk, *hub_clk, *clocks; int nr_clocks, gmu_irq, hfi_irq; };
struct a6xx_gpu { struct adreno_gpu base; struct a6xx_gmu gmu; bool hung; };
static u32 mask; static int raised, boot;
static void gmu_write(struct a6xx_gmu *g, u32 r, u32 v) { if (r == 3) mask = v; }
static u32 gmu_read(struct a6xx_gmu *g, u32 r) { return 0; }
static u32 a6xx_cx_misc_read(struct a6xx_gpu *g, u32 r) { return 1; /* flag says TCM is retained */ }
#define pm_runtime_get_sync(d) 0
#define pm_runtime_put(d)
#define clk_set_rate(c, r)
#define clk_bulk_prepare_enable(n, c) 0
#define clk_bulk_disable_unprepare(n, c)
#define a6xx_gmu_gxpd_get(g)
#define a6xx_gmu_gxpd_put(g)
#define a6xx_gmu_secure_init(g) 0
#define a8xx_gpu_get_slice_info(g)
#define a6xx_gmu_set_initial_bw(a, b)
#define a6xx_gmu_set_initial_freq(a, b)
#define a6xx_gmu_scales_bw(g) false
#define dev_pm_opp_set_opp(a, b)
#define a6xx_rpmh_stop(g)
#define enable_irq(i)
#define disable_irq(i)
#define adreno_is_a740_family(g) 0
#define adreno_is_a7xx(g) 1
#define adreno_is_a8xx(g) 0
static int a6xx_gmu_fw_start(struct a6xx_gmu *g, int s) { boot = s; return 0; }
/* four HFI replies during start: BIT(0) raises the line unless masked */
static int a6xx_hfi_start(struct a6xx_gmu *g, int s) { for (int i = 0; i < 4; i++) raised += !(mask & BIT(0)); return 0; }
"""

RESUME_END = r"""
int main(void)
{ static struct a6xx_gpu g; static struct { int dev; } pd; g.base.base.pdev = (void *)&pd; g.gmu.initialized = true;
  mask = 0; a6xx_gmu_resume(&g); printf("start raised %d, fault bit 15 %s, boot %s\n", raised, mask & BIT(15) ? "masked" : "on", boot ? "cold" : "warm");
  g.hung = true; mask = 0; a6xx_gmu_resume(&g); printf("recovery boot %s\n", boot ? "cold" : "warm"); return 0; }
"""


def resume(t):
    return run(BASE, RESUME, RESUME_MAIN, func(t, "a6xx_gmu.c", "a6xx_gmu_cm3_fault_bit", True),
               func(t, "a6xx_gmu.c", "a6xx_gmu_resume"), RESUME_END)


# Made-up rails: the primary has no 56, so 56 becomes 64. The secondary does have 56.
ARC = r"""
struct device; static const u16 gfx[] = { 0, 48, 64, 128, 0, 0 }, mx[] = { 0, 48, 56, 64, 128, 0 };
static const void *cmd_db_read_aux_data(const char *id, size_t *n) { *n = sizeof(gfx); return *id == 'g' ? gfx : mx; }
static unsigned int a6xx_gmu_get_arc_level(struct device *d, unsigned long f) { return f; }
"""
ARC_END = r"""
int main(void) { unsigned long f[] = { 0, 48, 56, 128 }; u32 v[4]; a6xx_gmu_rpmh_arc_votes_init(NULL, v, f, 4, "gfx.lvl", "mx.lvl");
 for (int i = 0; i < 4; i++) printf("%u>%u/%u ", (u32)f[i], gfx[v[i] & 0xff], mx[(v[i] >> 8) & 0xff]); printf("\n"); return 0; }
"""


def arc(t):
    return run(BASE, ARC, func(t, "a6xx_gmu.c", "a6xx_gmu_rpmh_arc_votes_init"), ARC_END)


BW = r"""
#define le16_to_cpu(x) (x)
#define le32_to_cpu(x) (x)
#define do_div(n, d) ((n) /= (d))
#define clamp(v, l, h) ((v) < (l) ? (l) : (v) > (h) ? (h) : (v))
#define BCM_TCS_CMD_VOTE_MASK 0x3fff
#define BCM_TCS_CMD(c, v, x, y) ((c) << 30 | (v) << 29 | (u32)(x) << 14 | (u32)(y))
#define GMU_MAX_BCMS 3
#define MAX_AB_VOTE 0xffff
#define AB_VOTE(x) 0
#define AB_VOTE_ENABLE 0
struct a6xx_bcm { char *name; unsigned int buswidth; bool fixed; unsigned int perfmode, perfmode_bw; };
struct a6xx_info { const struct a6xx_bcm *bcms; };
struct device { int x; }; struct pdev { struct device dev; }; struct dev_pm_opp { unsigned long hz; unsigned int bw; };
struct msm_gpu { struct pdev *pdev; }; struct ainfo { const struct a6xx_info *a6xx; };
struct adreno_gpu { struct msm_gpu base; const struct ainfo *info; };
struct a6xx_gmu { void *dev; bool legacy; int nr_gpu_freqs, nr_gpu_bws, current_perf_index; unsigned long freq, gpu_freqs[32], gpu_bw_table[32]; u32 gpu_ib_votes[32][3]; };
struct a6xx_gpu { struct adreno_gpu base; struct a6xx_gmu gmu; };
#define to_adreno_gpu(g) ((struct adreno_gpu *)(g))
#define to_a6xx_gpu(g) ((struct a6xx_gpu *)(g))
struct a6xx_hfi_msg_bw_table { u32 bw_level_num, cnoc_cmds_num, ddr_cmds_num, cnoc_wait_bitmask, ddr_wait_bitmask; u32 cnoc_cmds_addrs[6], cnoc_cmds_data[2][6], ddr_cmds_addrs[8], ddr_cmds_data[16][8]; };
/* unit and width that reproduce the kernel's fixed table, see bcm_fit() */
struct bcm_db { __le32 unit; __le16 width; u8 vcd, reserved; };
static const struct bcm_db sh0 = { 1050000, 16, 0 }, mc0 = { 800000, 4, 1 }, acv = { 0, 0, 2 };
static const void *cmd_db_read_aux_data(const char *id, size_t *n) { *n = 8; return *id == 'S' ? &sh0 : *id == 'M' ? &mc0 : &acv; }
static u32 cmd_db_read_addr(const char *id) { return 0; }
#define adreno_is_a7xx(g) 1
#define adreno_is_a8xx(g) 0
#define adreno_is_a6xx(g) 0
#define adreno_is_a750_family(g) 0
static struct a6xx_gpu g; static int sent, icc;
static unsigned long dev_pm_opp_get_freq(struct dev_pm_opp *o) { return o->hz; }
static unsigned int dev_pm_opp_get_bw(struct dev_pm_opp *o, bool p, int i) { return o->bw; }
static int dev_pm_opp_set_opp(struct device *d, struct dev_pm_opp *o) { icc = o && o->bw; return 0; }
#define trace_msm_gmu_freq_change(a, b)
static int a6xx_hfi_set_freq(struct a6xx_gmu *x, u32 f, u32 b) { sent = b; return 0; }
#define gmu_write(a, b, c)
#define gmu_read(a, b) 0
#define a6xx_gmu_set_oob(a, b)
#define a6xx_gmu_clear_oob(a, b)
"""


def bcms(t):
    """The A730 record's .bcms from the catalog, or none."""
    s = (Path(t) / A / "a6xx_catalog.c").read_text()
    s = s[s.index("ADRENO_CHIP_IDS(0x07030001"):]
    s = s[:s.index(".chip_ids", 10)]
    m = re.search(r"\.bcms = \(const struct a6xx_bcm\[\]\) (\{.*?/\* sentinel \*/ \},\n\t*\})", s, re.S)
    return m.group(1) if m else ""


def bw(t, opps):
    b = bcms(t)
    lv = sorted({k for _, k in opps if k})
    init = "".join(f"o[{i}] = (struct dev_pm_opp){{ {h}ul, {k} }}; g.gmu.gpu_freqs[{i + 1}] = {h}ul;" for i, (h, k) in enumerate(opps))
    init += "".join(f"g.gmu.gpu_bw_table[{i + 1}] = {k};" for i, k in enumerate(lv))
    main = (f"static const struct a6xx_bcm tbl[] = {b or '{ { 0 } }'};\n"
            f"static const struct a6xx_info ai = {{ {'tbl' if b else '0'} }}; static const struct ainfo in = {{ &ai }};\n"
            "int main(void) { static struct dev_pm_opp o[32]; static struct pdev pd; static struct a6xx_hfi_msg_bw_table m;"
            f"g.base.info = &in; g.base.base.pdev = &pd; g.gmu.nr_gpu_freqs = {len(opps) + 1}; g.gmu.nr_gpu_bws = {len(lv) + 1}; {init}"
            "a730_build_bw_table(&m); for (int i = 0; i < 12; i++) printf(\"T %d %x %x %x\\n\", i, m.ddr_cmds_data[i][0], m.ddr_cmds_data[i][1], m.ddr_cmds_data[i][2]);"
            "if (ai.bcms && g.gmu.nr_gpu_bws > 1) a6xx_gmu_rpmh_bw_votes_init(&g.base, &ai, &g.gmu);"
            f"for (int i = 0; i < {len(opps)}; i++) {{ g.gmu.freq = 0; a6xx_gmu_set_freq(&g.base.base, &o[i], false);"
            "u32 *v = g.gmu.gpu_ib_votes[sent]; printf(\"O %lu %d %d %x %x %x\\n\", o[i].hz / 1000000, sent, icc, v[0], v[1], v[2]); } return 0; }")
    regs = "".join(f"#define {r} 0\n" for r in ("REG_A6XX_GMU_DCVS_ACK_OPTION", "REG_A6XX_GMU_DCVS_PERF_SETTING",
                                               "REG_A6XX_GMU_DCVS_BW_SETTING", "REG_A6XX_GMU_DCVS_RETURN", "GMU_OOB_DCVS_SET"))
    r = run(BASE, BW, regs, func(t, "a6xx_gmu.c", "a6xx_gmu_scales_bw", True), func(t, "a6xx_hfi.c", "a730_build_bw_table"),
            func(t, "a6xx_gmu.c", "a6xx_gmu_rpmh_bw_votes_init"), func(t, "a6xx_gmu.c", "a6xx_gmu_set_freq"), main)
    table = [[int(x, 16) for x in l.split()[2:]] for l in r if l[0] == "T"]
    votes = {int(l.split()[1]): (int(l.split()[2]), int(l.split()[3]), [int(x, 16) for x in l.split()[4:]]) for l in r if l[0] == "O"}
    return table, votes


def bcm_fit(table):
    """Which cmd-db unit and width give the fixed table from Motorola's bus table."""
    def fit(col, bus):
        return [(w, u) for w in (4, 8, 16, 32) for u in range(5000, 2000001, 1000)
                if all(KBPS[i] * w // bus * 1000 // u == table[i][col] & 0x3fff for i in range(1, 12))]
    return fit(0, 16), fit(1, 4)


def dtb_opps(dtb):
    """(Hz, kBps) of every GPU OPP in the built device tree."""
    def get(*a):
        return subprocess.run(["fdtget", *a], capture_output=True, text=True).stdout.split()
    n = "/soc@0/gpu@3d00000/opp-table"
    r = []
    for o in get("-l", dtb, n):
        hi, lo = map(int, get(dtb, f"{n}/{o}", "opp-hz"))
        k = get(dtb, f"{n}/{o}", "opp-peak-kBps")
        r.append((hi << 32 | lo, int(k[0]) if k else 0))
    return sorted(r)


def main():
    ctl, new = sys.argv[1:3]
    n = 0

    def check(what, got, want):
        nonlocal n
        n += 1
        print(f"{'ok' if got == want else 'FAIL'} {n} {what}")
        if got != want:
            raise SystemExit(f"  got  {got}\n  want {want}")

    lost = "Message HFI_H2F_MSG_GX_BW_PERF_VOTE id 3553 timed out waiting for response"
    c, p = hfi(ctl), hfi(new)
    check("control: late interrupt gives both recorded log lines, then goes on by itself",
          c[:4], [lost, "vote: -110", "Unexpected message id 3553 on the response queue", "next: 0"])
    check("g01: the vote is answered, nothing is logged", p[:2], ["vote: 0", "next: 0"])
    check("control: a crashed GMU (bit 15) is not reported and the answer is lost", c[4], "bit 15: faults 0, answer lost")
    check("g03: it is reported and the answer is kept", p[2:4], ["GMU firmware fault", "bit 15: faults 1, answer kept"])
    check("control, g03: HFI v1 GPUs keep bit 23", [c[-3], p[-3]], ["v1 bit 23: faults 1"] * 2)
    check("control: waits for ever for a dump that needs the lock it holds", c[-1], "dump: -110, waits for ever")
    check("g05: gives up", p[-1], "dump: -110, bounded")
    c, p = resume(ctl), resume(new)
    check("control: each start raises the interrupt, bit 15 off, warm recovery",
          c, ["start raised 4, fault bit 15 masked, boot warm", "recovery boot warm"])
    check("g02 g03 g04: silent start, bit 15 on, cold recovery only",
          p, ["start raised 0, fault bit 15 on, boot warm", "recovery boot cold"])
    check("control: memory rail below the GPU rail when a level is rounded up", arc(ctl), ["0>0/0 48>48/48 56>64/56 128>128/128 "])
    check("g07: never below", arc(new), ["0>0/0 48>48/48 56>64/64 128>128/128 "])

    opps = dtb_opps(sys.argv[3]) if len(sys.argv) > 3 else sorted((f * 1000000, KBPS[l]) for f, l in LEVEL.items())
    check("g11: 13 GPU steps with Motorola's memory level", opps, sorted((f * 1000000, KBPS[l]) for f, l in LEVEL.items()))
    table, votes = bw(ctl, [(h, 0) for h, _ in opps])
    check("control: every GPU step sends memory level 0 (off) and no other vote", {(i, icc) for i, icc, _ in votes.values()}, {(0, 0)})
    check("the kernel's fixed table is Motorola's bus table (one unit/width ratio fits all 11 levels)",
          [[u / w for w, u in f][:1] for f in bcm_fit(table)], [[65625.0], [200000.0]])
    _, votes = bw(new, opps)
    # the generic code also fills the average field (bits 14-27), the fixed table does not
    got = {f: [v[0] & ~(0x3fff << 14), v[1] & ~(0x3fff << 14), v[2]] for f, (_, _, v) in votes.items()}
    check("g10: each step votes the level Motorola uses", got, {f: table[l] for f, l in LEVEL.items()})
    print(f"{n} passed")


main()
