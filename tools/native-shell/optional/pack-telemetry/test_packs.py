#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host tests for oneli-packs. No phone, no I2C hardware.

  python3 test_packs.py                    fake sysfs and fake chips
  python3 test_packs.py --stub /dev/i2c-N  also the real i2c-dev path against i2c-stub
"""
import errno, importlib.machinery, importlib.util, json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("packs", str(HERE / "oneli-packs"))
packs = importlib.util.module_from_spec(importlib.util.spec_from_loader("packs", loader))
loader.exec_module(packs)

# Flip values of the stock capture of 11 Oct 2026, as the gauge would hold them.
GAUGE = {0x02: 2731 + 299, 0x04: 4475, 0x06: 0x0188, 0x0c: 345, 0x0e: 414, 0x10: 535, 0x1c: 84, 0x1e: 2731 + 310,
         0x20: 0x0360}
# Charger after power-on defaults: 2040 mA, 4208 mV, 2400 mA input, watchdog 40 s.
CHARGER = [0x17, 0x1a, 0x22, 0x22, 0x58, 0x9f, 0x66, 0x4c, 0x74, 0x00, 0x80, 0x6c]
MAIN = {"status": "Not charging", "present": "1", "health": "Good", "charge_type": "N/A", "capacity": "88",
        "voltage_now": "4022000", "voltage_ocv": "4050000", "voltage_max": "4480000", "current_now": "-292000",
        "power_now": "0", "temp": "270", "charge_counter": "1555000", "charge_full": "1776000",
        "charge_full_design": "2660000", "cycle_count": "5", "state_of_health": "100", "model_name": "NM50"}
ON = "%d (gpio%d): input bias disabled, output drive push pull, pin output (1 level) gpio%d :%s vin-0 no pull                     push-pull  low     atest-1 dtest-0"
OFF = "%d (gpio%d):  gpio%d : ---"
HEAD = "Pin config settings per pin group\nFormat: group (name): configs"


def tree(main=MAIN, ce=" out  high normal", low=" ---", high=" ---", bus=True):
    root = Path(tempfile.mkdtemp())
    def put(p, t):
        (root / p).parent.mkdir(parents=True, exist_ok=True); (root / p).write_text(t + "\n")
    for k, v in (main or {}).items():
        put("sys/class/power_supply/qcom-battmgr-bat/" + k, v)
    put("sys/class/remoteproc/remoteproc0/name", "adsp"); put("sys/class/remoteproc/remoteproc0/state", "running")
    line = lambda n, s: OFF % (n - 1, n, n) if s == " ---" else ON % (n - 1, n, n, s)
    pmic = "sys/kernel/debug/pinctrl/c440000.spmi:pmic@%d:gpio@8800/pinconf-groups"
    put(pmic % 2, "\n".join([HEAD, line(1, " ---"), line(2, ce), line(3, " ---")]))
    put(pmic % 3, "\n".join([HEAD, line(1, low), line(2, " ---"), line(3, high)]))
    put("sys/class/regulator/regulator.7/name", "oneli-bobc-from-variable-bplus")
    put("sys/class/regulator/regulator.7/microvolts", "3320000")
    if bus:
        node = root / "dt/soc@0/geniqup@9c0000/i2c@988000"; node.mkdir(parents=True)
        d = root / "sys/bus/i2c/devices/i2c-4"; d.mkdir(parents=True); (d / "of_node").symlink_to(node)
    return root


class Fake:
    fail = {}
    def __init__(self, node, addr):
        self.addr = addr
        if addr in self.fail: raise OSError(self.fail[addr], "x")
    def word(self, reg): return self.gauge[reg]
    def byte(self, reg): return self.charger[reg]
    def close(self): pass


def run(root, gauge=GAUGE, charger=CHARGER, fail={}, **kw):
    cls = type("F", (Fake,), {"gauge": gauge, "charger": charger, "fail": fail})
    return packs.report(root, opener=cls, **kw)


class Tests(unittest.TestCase):
    def test_stock_capture_values(self):
        r = run(tree()); g = r["flip"]["gauge"]
        self.assertEqual((g["voltage_uv"], g["current_ua"], g["temp_dc"], g["full_uah"], g["remaining_uah"]),
                         (4475000, 535000, 299, 414000, 345000))
        self.assertEqual(r["flip"]["bus"], "/dev/i2c-4")
        self.assertEqual(r["main"]["coverage"], "main pack only")
        # stock dumpsys: 2192000 full. Its 86 % came from another moment; the formula gives 87.
        self.assertEqual((r["combined"]["full_uah"], r["combined"]["capacity"]), (2190000, 87))

    def test_both_packs_in_main_reading_is_flagged(self):
        r = run(tree(dict(MAIN, charge_full_design="3372000")))
        self.assertTrue(any("Do not add" in w for w in r["warnings"]))

    def test_negative_current_and_temperature(self):
        r = run(tree(dict(MAIN, temp=str((2**32 - 201) // 10 + 1))), GAUGE | {0x10: 65536 - 120, 0x02: 2731 - 55})
        self.assertEqual(r["flip"]["gauge"]["current_ua"], -120000)
        self.assertEqual(r["flip"]["gauge"]["temp_dc"], -55)
        self.assertEqual(r["main"]["temp"], -20)
        self.assertTrue(any("outside 0 to 60" in w for w in r["warnings"]))

    def test_charger_defaults_exceed_motorola_limit(self):
        c = run(tree())
        ch = c["flip"]["charger"]
        self.assertEqual((ch["limit_charge_ma"], ch["limit_charge_mv"], ch["limit_input_ma"], ch["watchdog_s"]),
                         (2040, 4208, 2400, 40))
        self.assertEqual((ch["charging"], ch["part_bits"]), ("fast", "expected"))
        self.assertTrue(any("2040 mA" in w for w in c["warnings"]))

    def test_gauge_without_setup_blocks_combined_value(self):
        r = run(tree(), GAUGE | {0x06: 0x01a8})
        self.assertIn("error", r["combined"])
        self.assertTrue(any("ITPOR" in w for w in r["warnings"]))

    def test_stuck_bus_is_not_data(self):
        r = run(tree(), dict.fromkeys(GAUGE, 0xffff), [0xff] * 12)
        self.assertIn("error", r["flip"]["gauge"]); self.assertIn("error", r["flip"]["charger"])

    def test_missing_and_owned_chips(self):
        r = run(tree(), fail={0x55: errno.EBUSY, 0x6b: errno.ENXIO})
        self.assertIn("kernel driver", r["flip"]["gauge"]["error"])
        self.assertIn("does not answer", r["flip"]["charger"]["error"])

    def test_default_kernel_reports_main_only(self):
        r = run(tree(bus=False))
        self.assertIn("optional patch", r["flip"]["gauge"]["error"])
        self.assertTrue(any("main pack only" in w for w in r["warnings"]))

    def test_no_supply_is_an_error_not_zero(self):
        self.assertIn("error", run(tree(main=None))["main"])

    def test_pins(self):
        p = run(tree())["pins"]
        self.assertIs(p["flip_charge_enable"]["asserted"], False)     # high = charger off, active low
        self.assertIsNone(p["flip_switch_low"]["asserted"])
        r = run(tree(ce=" out  low  normal", high=" out  high normal"))
        self.assertIs(r["pins"]["flip_charge_enable"]["asserted"], True)
        self.assertTrue(any("enable pin is on" in w for w in r["warnings"]))
        self.assertTrue(any("flip_switch_high is on" in w for w in r["warnings"]))
        self.assertIsNone(run(tree(ce=" in   low  normal"))["pins"]["flip_charge_enable"]["asserted"])

    def test_frozen_source(self):
        h, root = {}, tree(); r = run(root)
        self.assertEqual(packs.frozen(h, r, 300), [])
        r["uptime_s"] += 301
        self.assertEqual(len(packs.frozen(h, r, 300)), 2)

    def test_text_and_json_render(self):
        for root in (tree(), tree(main=None, bus=False)):
            r = run(root); json.dumps(r); self.assertIn("WARNINGS", packs.text(r))

    def test_source_has_no_write_path(self):
        src = (HERE / "oneli-packs").read_text()
        self.assertNotRegex(src, r"write_text|write_bytes|os\.write|I2C_SLAVE_FORCE|0x0706|I2C_RDWR|open\([^)]*['\"][wa+]")
        self.assertNotIn('debug/gpio"', src)  # would read the SoC pin controller
        self.assertEqual(len(re.findall(r"I2C_SMBUS, SmbusCall\(SMBUS_READ,", src)), 1)
        self.assertEqual(src.count("SmbusCall("), 1 + 0 + src.count("class SmbusCall("))

    def test_watch_interval_floor(self):
        p = subprocess.run([sys.executable, str(HERE / "oneli-packs"), "--watch", "1"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


class Stub(unittest.TestCase):
    node = None
    def test_real_ioctl_path(self):
        if not self.node: self.skipTest("no --stub device")
        r = packs.report(tree(bus=False), self.node)
        self.assertEqual(r["flip"]["gauge"]["voltage_uv"], 4475000)
        self.assertEqual(r["flip"]["gauge"]["current_ua"], 535000)
        self.assertEqual(r["flip"]["charger"]["registers"], " ".join("%02x" % v for v in CHARGER))


if __name__ == "__main__":
    if "--stub" in sys.argv:
        i = sys.argv.index("--stub"); Stub.node = sys.argv[i + 1]; del sys.argv[i:i + 2]
    if "--seed" in sys.argv:  # commands that fill i2c-stub, for CI
        for a, v in GAUGE.items(): print("i2cset -y $B 0x55 0x%02x 0x%04x w" % (a, v))
        for a, v in enumerate(CHARGER): print("i2cset -y $B 0x6b 0x%02x 0x%02x b" % (a, v))
        sys.exit()
    unittest.main()
