#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host tests for flip-report. No phone."""
import importlib.machinery, importlib.util, sys, unittest
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
L = importlib.machinery.SourceFileLoader("fr", str(H / "flip-report"))
fr = importlib.util.module_from_spec(importlib.util.spec_from_loader("fr", L)); L.exec_module(fr)
G = {0x02: 3030, 0x04: 4310, 0x06: 0x0188, 0x08: 300, 0x0a: 414, 0x0c: 300, 0x0e: 414, 0x10: 410, 0x18: 0, 0x1c: 72, 0x1e: 3040, 0x20: 0x60}
DEF = {0: 0x17, 1: 0x1a, 2: 0xa2, 3: 0x22, 4: 0x58, 5: 0x9f, 6: 0x66, 7: 0x4c, 8: 0x54, 0xa: 0x80, 0xb: 0x6c, 0xd: 1, 0xf: 0}


def line(n, t, adsp, g=G, c=DEF, f=""):
    j = lambda d, w: ",".join("%02x:%0*x" % (k, w, v) for k, v in d.items())
    return "S n=%d t=%d adsp=%s g=%s c=%s%s" % (n, t, adsp, j(g, 4), j(c, 2), f)


def rep(*l): return "\n".join(fr.report("\n".join(l)))


class T(unittest.TestCase):
    def test_unmanaged_charger(self):
        r = rep(line(0, 2000, "offline", f=" f1=80 f2=00"), line(1, 9000, "running"))
        for s in ("410 to 410 mA", "29.9 to 29.9 C", "2040 mA, 4208 mV, input 2400 mA", "watchdog     40 s", "own defaults",
                  "history before this run (first read, now cleared): 0x80 WATCHDOG EXPIRED", "(second read): 0x00 none",
                  "no charger setting changed", "charge limit above"):
            self.assertIn(s, r)

    def test_adsp_change_is_found(self):
        r = rep(line(0, 2000, "offline", f=" f1=00 f2=00"), line(1, 9000, "running", c=DEF | {2: 0x8b}))
        self.assertIn("register 0x02 a2 -> 8b (ADSP running)", r); self.assertIn("something changed", r)

    def test_status_change_is_not_a_setting(self):
        self.assertIn("no charger setting changed", rep(line(0, 2000, "offline"), line(1, 9000, "running", c=DEF | {8: 0x5c})))

    def test_software_setup(self):
        self.assertIn("only software does", rep(line(0, 1, "offline", c=DEF | {5: 0x8f, 2: 0x8b, 4: 0x88})))

    def test_limits_and_negative_current(self):
        r = rep(line(0, 1, "offline", G | {0x10: 1300, 0x04: 4490, 0x02: 2731 + 460}), line(1, 2, "offline", G | {0x10: 65536 - 80}))
        for s in ("-80 to 1300 mA", "above Motorola's 1214", "above Motorola's 4.48", "charged outside"): self.assertIn(s, r)

    def test_cable_phases(self):
        m = "M t=9500|status=Charging|voltage_now=1|current_now=-2|temp=330|usb_online=1"
        r = rep(line(0, 1000, "offline"), line(1, 9000, "running", G | {0x10: 65536 - 80}, DEF | {8: 0x00}), m, line(2, 20000, "running"))
        self.assertEqual(r.count("  in  "), 2, r); self.assertIn("out       -80 to -80 mA", r); self.assertIn("9 s usb 1 Charging", r)
        self.assertIn("no change of the cable", rep(line(0, 1000, "offline")))

    def test_errors(self):
        self.assertIn("did not answer", rep("V flipdiag 1 t=1", "E t=9 bus i2c@988000 not found"))
        r = rep("S n=0 t=1 adsp=absent g=02:!6,04:!6 c=08:!121,0a:!121")
        self.assertIn("gauge errors: errno [6]", r); self.assertIn("charger errors: errno [121]", r)

    def test_recorder_finds_pins_under_any_controller_name(self):
        import subprocess, tempfile
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["gcc", "-Wall", "-Wextra", "-Werror", "-Wno-format-truncation", "-o", t + "/fd", str(H / "flipdiag.c")], check=True)
            for n, l in ((2, "1 (gpio2): x gpio2 : out  low normal"), (3, "0 (gpio1): x gpio1 : in   low normal\n2 (gpio3): x gpio3 : in   low normal")):
                d = Path(t, "r/sys/kernel/debug/pinctrl/c400000.spmi:pmic@%d:gpio@8800" % n); d.mkdir(parents=True)
                (d / "pinconf-groups").write_text("head\n" + l + "\n")
            o = subprocess.run([t + "/fd", "--root", t + "/r", "--bus", "/dev/null", "--samples", "1"], capture_output=True, text=True).stdout
            self.assertEqual(o.count("unreadable"), 0, o)
            self.assertIn("pmic@2 (gpio2): x gpio2 : out  low", o); self.assertIn("pmic@3 (gpio3): x gpio3 : in", o)

    def test_only_smbus_reads(self):
        s = (H / "flipdiag.c").read_text()
        self.assertEqual(s.count("I2C_SMBUS_READ"), 1)
        for bad in ("I2C_SMBUS_WRITE", "I2C_RDWR", "I2C_SLAVE_FORCE", "debug/gpio\""): self.assertNotIn(bad, s)


if __name__ == "__main__":
    unittest.main()
