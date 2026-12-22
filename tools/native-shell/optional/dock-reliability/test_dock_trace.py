#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Fixture test for dock-trace. No device access."""
import os
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

TOOL = Path(__file__).with_name("dock-trace")
GPIO = """gpiochip0: 210 GPIOs, parent: platform/f100000.pinctrl, f100000.pinctrl:
 gpio2   : out  {oe} func0 2mA no pull
 gpio71  : out  low  func0 2mA no pull
gpiochip1: 9 GPIOs, parent: platform/c440000.spmi:pmic@2:gpio@8800:
 gpio2   : in   high normal vin-1
"""


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.r = Path(self.t.name)
        self.w("proc/uptime", "100.5 1\n")
        self.w("proc/dynamic_debug/control", "")
        self.w("sys/kernel/debug/gpio", GPIO.format(oe="high"))
        self.w("sys/class/typec/port0/data_role", "host [device]\n")
        self.w("sys/class/udc/a600000.usb/state", "configured\n")
        self.w("sys/class/udc/a600000.usb/soft_connect", "")
        self.dsts(0x00020000)
        self.w("dmesg", "#!/bin/sh\necho 'usb 1-1: new high-speed USB device'\necho 'r8152: MAC 00:e0:4c:11:22:33 link training'\n"
               "echo 'SerialNumber: SECRET'\nexec sleep 30\n")
        self.w("ss", "#!/bin/sh\necho 'ESTAB 0 44980 172.16.42.1:22 172.16.42.2:5000'\necho 'ESTAB 0 7 192.0.2.1:22 192.0.2.2:5000'\n")
        for f in ("dmesg", "ss"):
            (self.r / f).chmod(0o755)

    def tearDown(self):
        self.t.cleanup()

    def w(self, p, s):
        p = self.r / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(s)

    def dsts(self, v):
        self.w("sys/kernel/debug/usb/a600000.usb/regdump", f"GSNPSID = 0x33313130\nDSTS = 0x{v:08x}\nDCTL = 0x00000000\n")

    def run_(self, *a, **env):
        e = dict(os.environ, ROOT=str(self.r), DMESG=str(self.r / "dmesg"), SS=str(self.r / "ss"), SETTLE="0", **env)
        return subprocess.run(["sh", str(TOOL), *a], env=e, capture_output=True, text=True, timeout=60)

    def test_snap(self):
        out = self.run_("snap").stdout
        self.assertIn("gpio2 : out high", out)
        self.assertNotIn("vin-1", out)
        self.assertIn("tcp-queued 44980", out)
        self.assertIn("halted: no", out)
        self.dsts(0x00420000)
        self.assertIn("halted: yes", self.run_("snap").stdout)
        (self.r / "sys/kernel/debug/usb/a600000.usb/regdump").unlink()
        self.assertIn("halted: unknown", self.run_("snap").stdout)

    def test_snap_writes_nothing(self):
        before = {p: p.read_text() for p in self.r.rglob("*") if p.is_file()}
        self.run_("snap")
        self.assertEqual(before, {p: p.read_text() for p in self.r.rglob("*") if p.is_file()})

    def test_record(self):
        def flip():
            time.sleep(0.8)
            self.w("sys/kernel/debug/gpio", GPIO.format(oe="low"))
        th = threading.Thread(target=flip)
        th.start()
        p = self.run_("record", "2", "a")
        th.join()
        self.assertEqual(p.returncode, 0, p.stderr)
        o = self.r / "var/log/oneli-dock/a"
        s = (o / "state.log").read_text().splitlines()
        self.assertEqual(len(s), 2, s)
        k = (o / "kernel.log").read_text()
        self.assertIn("<mac>", k)
        self.assertNotIn("SECRET", k)
        self.assertNotIn("00:e0:4c", k)
        self.assertTrue((self.r / "proc/dynamic_debug/control").read_text().endswith(" -p\n"))
        self.assertNotEqual(self.run_("record", "1", "a").returncode, 0)

    def test_halt_check(self):
        part = self.r / "sys/class/typec/port0-partner"
        sc = self.r / "sys/class/udc/a600000.usb/soft_connect"
        self.assertNotEqual(self.run_("halt-check", "x").returncode, 0)  # nothing attached
        part.mkdir()
        self.assertNotEqual(self.run_("halt-check", "stay", WAIT="2").returncode, 0)
        self.assertEqual(sc.read_text(), "")  # still attached: untouched
        threading.Timer(0.5, part.rmdir).start()
        p = self.run_("halt-check", "y")
        self.assertIn("RESULT halted: no", p.stdout)
        self.assertEqual(sc.read_text(), "connect\n")

    def test_arguments(self):
        for a in (["record", "0", "a"], ["record", "x", "a"], ["record", "1", "../a"], ["halt-check", "a b"], [], ["x"]):
            self.assertNotEqual(self.run_(*a).returncode, 0, a)


if __name__ == "__main__":
    unittest.main()
