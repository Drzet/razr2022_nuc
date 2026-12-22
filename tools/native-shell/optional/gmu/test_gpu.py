#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host tests for oneli-gpu on a made-up file tree. File formats: kernel 6ae44419."""
import contextlib, importlib.machinery, importlib.util, io, os, struct, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).parent
ld = importlib.machinery.SourceFileLoader("oneli_gpu", str(HERE / "oneli-gpu"))
G = importlib.util.module_from_spec(importlib.util.spec_from_loader("oneli_gpu", ld))
ld.exec_module(G)

LVL = lambda *v: " ".join("%02x" % b for x in v for b in struct.pack("<H", x))
DB = f"""Command DB DUMP
Slave ARC (v1.0)
-------------------------
0x30000: cx.lvl [{LVL(0, 48, 64)}]
0x30010: gfx.lvl [{LVL(0, 48, 64, 128, 416, 0)}]
0x30020: mx.lvl [{LVL(0, 48, 56, 64, 128, 384)}]

Slave BCM (v1.0)
-------------------------
0x50000: SH0 [90 05 10 00 10 00 01 00]
0x50004: MC0 [00 35 0c 00 04 00 00 00]
0x50008: ACV
"""
ICC = """ node                                  tag          avg         peak
--------------------------------------------------------------------
qnm_gpu                                           0            0
ebi                                         1000000      2000000
  ae00000.display-subsystem              0      1000000      2000000
  3d00000.gpu                            7            0            0
"""
IRQ = """           CPU0       CPU1
 40:          5          7    GICv3 336 Level     hfi
 41:          0          0    GICv3 337 Level     gmu
 42:        100          0    GICv3 332 Level     gpu-irq
IPI0:       10         10  Rescheduling interrupts
"""
DUMP = """ringbuffer:
  - id: 0
    iova: 0x0000000000001000
    last-fence: 90
    retired-fence: 90
    rptr: 1
  - id: 1
    iova: 0x0000000000009000
    last-fence: 12
    retired-fence: 11
"""


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.r = Path(self.d.name)

    def put(self, p, v):
        f = self.r / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(v if isinstance(v, bytes) else v.encode())

    def full(self, bw=False):
        for k, v in {"proc/sys/kernel/osrelease": "7.3.0-x\n", "proc/uptime": "600.0 1\n", "proc/interrupts": IRQ,
                     "sys/kernel/debug/cmd-db": DB, "sys/kernel/debug/interconnect/interconnect_summary": ICC,
                     "sys/module/msm/parameters/enable_preemption": "-1\n",
                     "sys/bus/platform/drivers/qnoc-sm8450/19100000.interconnect/state_synced": "0\n"}.items():
            self.put(k, v)
        g = "sys/class/devfreq/3d00000.gpu/"
        for k, v in {"cur_freq": 220000000, "min_freq": 220000000, "max_freq": 900000000, "governor": "simple_ondemand",
                     "device/power/runtime_status": "suspended", "device/power/runtime_active_time": 10,
                     "device/power/runtime_suspended_time": 20, "device/power/autosuspend_delay_ms": 66}.items():
            self.put(g + k, f"{v}\n")
        for m, l in ((220, 48), (285, 56), (900, 416)):
            o = f"proc/device-tree/soc@0/gpu@3d00000/opp-table/opp-{m}000000/"
            self.put(o + "opp-hz", struct.pack(">Q", m * 1000000))
            self.put(o + "opp-level", struct.pack(">I", l))
            if bw:
                self.put(o + "opp-peak-kBps", struct.pack(">I", 1761718))

    def out(self, *a):
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            G.main(["--root", str(self.r), *a])
        return b.getvalue()

    def test_full(self):
        self.full()
        t = self.out()
        for want in ("request 220 MHz, 220 MHz to 900 MHz", "auto (on for this GPU)", "HFI irq 12, reported firmware faults 0 -> late",
                     "votes for 0 of 3 GPU steps -> the GPU never", "SH0 unit 1050000 width 16 as expected",
                     "MC0 unit 800000 width 4 as expected", "ae00000.display-subsystem 2000000", "19100000.interconnect",
                     "second rail mx.lvl: 285 MHz gets 56, needs 64 -> g07"):
            self.assertIn(want, t)
        self.assertNotIn("3d00000.gpu 0", t)

    def test_bus_votes_seen(self):
        self.full(bw=True)
        self.assertIn("votes for 3 of 3 GPU steps", self.out())

    def test_other_bus_unit_is_flagged(self):
        self.full()
        self.put("sys/kernel/debug/cmd-db", DB.replace("00 35 0c 00", "00 35 0d 00"))
        self.assertIn("DIFFERENT", self.out())

    def test_empty_gmxc_uses_mx(self):
        self.full()
        self.put("sys/kernel/debug/cmd-db", DB + f"0x30030: gmxc.lvl [{LVL(0, 0, 0)}]\n")
        self.assertIn("second rail mx.lvl", self.out())

    def test_top_clamp(self):
        """900 MHz above the last memory level takes the last one, now and with g07."""
        self.full()
        s = [x for x in G.report(self.r)["rails"]["steps"] if x["mhz"] == 900][0]
        self.assertEqual((s["now"], s["g07"]), (384, 384))

    def test_nothing_is_missing_not_zero(self):
        t = self.out()
        self.assertIn("HFI irq missing", t)
        self.assertIn("Rails   missing", t)
        self.assertNotIn(" 0 MHz", t)

    def test_stall(self):
        self.full()
        self.put("sys/kernel/debug/dri/0/gpu", DUMP)
        self.assertIn("Queue 1 submitted 12, finished 11 STUCK", self.out("--stall"))
        self.put("sys/kernel/debug/dri/0/gpu", DUMP.replace("fence: 11", "fence: 12"))
        t = self.out("--stall")
        self.assertIn("look at the display side", t)
        self.assertLess(t.index("HFI irq"), t.index("Queue 0"))

    def test_watch(self):
        self.full()
        a = G.report(self.r)
        self.put("proc/interrupts", IRQ.replace("  5 ", "  9 "))
        t = G.change(a, G.report(self.r), 5)
        self.assertIn("hfi interrupts +4", t)

    def test_log_filter(self):
        yes = ("[drm:a6xx_hfi_wait_for_msg_interrupt [msm]] *ERROR* Message HFI_H2F_MSG_GX_BW_PERF_VOTE id 3553 timed out",
               "msm_dpu: gpu: hangcheck detected gpu lockup rb 0!", "*** gpu fault: ttbr0=0", "Loaded GMU firmware v4.0.7")
        no = ("qcom-iris: HFI response", "usb 1-1: new device", "cooling gpu-top")
        self.assertTrue(all(G.LOG.search(x) for x in yes))
        self.assertFalse(any(G.LOG.search(x) for x in no))


if __name__ == "__main__":
    unittest.main()
