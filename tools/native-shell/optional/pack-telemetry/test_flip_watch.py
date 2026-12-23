#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host tests for oneli-flip-watch. --stub NODE also runs it on emulated chips."""
import importlib.machinery, importlib.util, sys, tempfile, unittest
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
L = importlib.machinery.SourceFileLoader("fw", str(H / "oneli-flip-watch"))
fw = importlib.util.module_from_spec(importlib.util.spec_from_loader("fw", L)); L.exec_module(fw)
STUB = None
# The phone's own values, 22 Dec 2026.
G = {0x02: 2731 + 396, 0x04: 4287, 0x06: 0x0088, 0x08: 418, 0x0a: 426, 0x0c: 418, 0x0e: 426, 0x10: 0, 0x18: 0, 0x1c: 99, 0x1e: 2731 + 380, 0x20: 56}
C = {0: 4, 1: 0x0a, 2: 0x85, 3: 0x20, 4: 0xa1, 5: 0x8f, 6: 0xd6, 7: 0x4c, 8: 0xa4, 9: 0, 0xa: 0x80, 0xb: 0x6c, 0xc: 0, 0xd: 0, 0xe: 0, 0xf: 0xc0}


def opener(g=G, c=C):
    class B:
        def __init__(self, node, addr): self.r = g if addr == 0x55 else c
        def word(self, a): return self.r[a]
        def byte(self, a): return self.r[a]
        def close(self): pass
    return B


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.root = Path(self.t.name)
        for p, v in (("power_supply/qcom-battmgr-bat/temp", 330), ("power_supply/qcom-battmgr-bat/current_now", -279000),
                     ("thermal/thermal_zone0/type", "cpu7-top-thermal"), ("thermal/thermal_zone0/temp", 91200),
                     ("thermal/thermal_zone1/type", "gpu-top-thermal"), ("thermal/thermal_zone1/temp", 84000),
                     ("thermal/thermal_zone2/type", "pm8350-thermal"), ("thermal/thermal_zone2/temp", 99000),
                     ("thermal/cooling_device0/cur_state", 2)):
            f = self.root / "sys/class" / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(str(v) + "\n")

    def s(self, g=G, c=C): return fw.sample(self.root, "x", opener(g, c))

    def test_phone_values(self):
        r = self.s()
        self.assertEqual([r[k] for k in fw.FIELDS[2:]], [39.6, 38.0, 0, 4287, 99, "no", 33.0, -279, 91.2, 84.0, 2, ""])
        self.assertIsNone(fw.alarm(r)); self.assertIn("throttled", fw.line(r))

    def test_alarms(self):
        self.assertIn("FLIP BATTERY 45.0 C", fw.alarm(self.s(G | {2: 2731 + 450}))[1]); self.assertIsNone(fw.alarm(self.s(G | {2: 2731 + 449})))
        self.assertEqual(fw.alarm(self.s(G | {0x10: 300}))[0], "charging")
        lost = self.s(G | {6: 0xa8}); self.assertIn("lost its setup", lost["error"])
        self.assertIsNone(fw.alarm(lost, 1)); self.assertEqual(fw.alarm(lost, 2)[0], "blind")
        t = self.root / "sys/class/power_supply/qcom-battmgr-bat/temp"
        t.write_text("450"); self.assertIn("MAIN BATTERY 45.0 C", fw.alarm(self.s())[1])
        t.write_text(str((2 ** 32 - 50) // 10)); self.assertAlmostEqual(self.s()["main_c"], -0.5, delta=0.11)

    def test_alarm_repeat_retry_and_recovery(self):
        said, now, shown = [], [0], [False]
        a = fw.Alarms(lambda t, b, u=2: said.append((now[0], b[:4], u)) or shown[0], lambda: now[0])
        for t in range(0, 130, 10): now[0] = t; a.step([("blind", "No r")])
        self.assertEqual([x[0] for x in said], [0, 60, 120])          # nobody logged in: again every minute
        shown[0] = True
        for t in range(130, 900, 10): now[0] = t; a.step([("blind", "No r")])
        self.assertEqual([x[0] for x in said], [0, 60, 120, 180, 780])
        a.step([("hot", "FLIP")]); self.assertEqual([x[1:] for x in said[-2:]], [("Back", 1), ("FLIP", 2)])
        n = len(said); a.step([]); self.assertEqual(len(said), n + 1); a.step([]); self.assertEqual(len(said), n + 1)

    def test_notify_goes_to_the_logged_in_user_only(self):
        import os
        run = self.root / "run"
        for u in ("104", "1000"): (run / u).mkdir(parents=True); (run / u / "bus").write_text("")
        got = []
        class R: returncode = 0
        with open(os.devnull, "w") as null:
            old, sys.stderr = sys.stderr, null
            try: ok = fw.notify("t", "b", 2, run, lambda c, **k: got.append((c, k)) or R)
            finally: sys.stderr = old
        self.assertTrue(ok); self.assertEqual([c[0] for c, _ in got], ["busctl", "wall"])
        self.assertIn("/run/1000/bus", got[0][0][1])

    def test_log_survives_restart_and_missing_data(self):
        def no(node, addr): raise OSError(121, "x")
        logs = self.root / "log"; logs.mkdir()
        for n in range(20): (logs / ("2020-01-%02d.csv" % (n + 1))).write_text("x")
        for op in (opener(), no, opener()): fw.write(logs, fw.sample(self.root, "x", op))
        files = sorted(logs.glob("*.csv")); self.assertEqual(len(files), fw.KEEP)
        rows = list(fw.csv.DictReader(files[-1].read_text().splitlines()))
        self.assertEqual([r["flip_c"] for r in rows], ["39.6", "", "39.6"]); self.assertTrue(rows[1]["error"])

    def test_missing_is_empty_never_zero(self):
        def no(node, addr): raise OSError(121, "x")
        r = fw.sample(Path(self.t.name, "none"), "x", no)
        self.assertTrue(all(r[k] == "" for k in fw.FIELDS[2:-1]), r); self.assertEqual(fw.alarm(r)[0], "blind"); fw.line(r)

    def rows(self, temps, step=10):
        return [{k: str(v) for k, v in dict(self.s(), uptime_s=i * step, flip_c=t).items()} for i, t in enumerate(temps)]

    def test_summary(self):
        o = "\n".join(fw.summary(self.rows([38, 40, 43.5, 46, 41]) + [dict.fromkeys(fw.FIELDS, "")]))
        for s in ("6 samples, 1 without", "38.0 to 46.0 C", "40 C or more: 30 s, at 45 C or more: 10 s", "above 40 C, so nothing"): self.assertIn(s, o)
        self.assertIn("proves no limit", "\n".join(fw.summary(self.rows([38, 39.6]))))
        self.assertIn("40 C or more: 0 s", "\n".join(fw.summary(self.rows([41, 41], 900))))   # a gap is not counted

    def test_writes_nothing_to_the_phone(self):
        s = (H / "oneli-flip-watch").read_text()
        for bad in ("write_text", "I2C_SMBUS", "debug/gpio"): self.assertNotIn(bad, s)

    def test_stub(self):
        if not STUB: self.skipTest("no emulated chips")
        r = fw.sample(self.root, STUB); self.assertNotEqual(r["flip_c"], "", r); self.assertEqual(r["error"], "", r)


if __name__ == "__main__":
    if "--stub" in sys.argv:
        i = sys.argv.index("--stub"); STUB = sys.argv[i + 1]; del sys.argv[i:i + 2]
    unittest.main()
