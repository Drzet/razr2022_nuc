#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host tests of the decisions. The real suspension is tested by test-vm.sh and "rehearse"."""
import csv, importlib.machinery, importlib.util, json, os, sys, tempfile, time, unittest
from pathlib import Path

sys.dont_write_bytecode = True
D = Path(__file__).resolve().parent


def load(p, name):
    l = importlib.machinery.SourceFileLoader(name, str(p))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, l))
    l.exec_module(m)
    return m


ob = load(D / "oneli-build", "ob")
heat = load(D.parent / "monitoring/oneli-heat-log", "heat")


def reading(**k):
    r = dict(flip_c=35.0, main_c=34.0, surface_c=36.0, chip_c=50.0, flip_ma=0.0, main_ma=-300.0, charger="no", level=80, gaps=[],
             mem=5000, mem_total=7600, swap=0, psi_mem={"some": 0.0, "full": 0.0}, psi_cpu={}, psi_io={}, heat={})
    r.update(k)
    return r


class Judge(unittest.TestCase):
    def v(self, waiting=False, **k):
        return ob.judge(reading(**k), waiting)[0]

    def test_limits(self):
        self.assertEqual(self.v(), "go")
        for k, (hold, on, end) in ob.LIMITS.items():
            self.assertEqual(self.v(**{k: hold - 0.1}), "go")
            self.assertEqual(self.v(**{k: hold}), "pause")
            self.assertEqual(self.v(True, **{k: hold - 0.1}), "pause")   # no return until it really cooled
            self.assertEqual(self.v(True, **{k: on}), "go")
            if end:
                self.assertEqual(self.v(**{k: end}), "stop")
                self.assertLessEqual(end, 45)

    def test_flip_charging(self):
        for k in ({"flip_ma": 1.0}, {"charger": "fast"}, {"charger": "pre-charge"}):
            self.assertEqual(self.v(**k), "stop")
        self.assertEqual(self.v(flip_ma=-50.0, charger="done"), "go")

    def test_rest(self):
        self.assertEqual(self.v(level=29), "stop")
        self.assertEqual(self.v(mem=600), "pause")
        self.assertEqual(self.v(mem=1000), "go")
        self.assertEqual(self.v(True, mem=1000), "pause")
        self.assertEqual(self.v(psi_mem={"full": 25.0}), "pause")
        self.assertEqual(self.v(gaps=["x"]), "pause")
        self.assertEqual(self.v(gaps=["x"], flip_ma=5.0), "stop")


class Logs(unittest.TestCase):
    """Rows in the exact format of the installed loggers. The clock stands still, so a
    stalled or corrected clock on the test machine cannot make a fresh row look old."""

    def setUp(self):
        wall, up = time.time(), time.clock_gettime(time.CLOCK_BOOTTIME) + 100
        self.wall, self.up = wall, up
        ob.time = type("T", (), dict(vars(time), time=lambda: wall, clock_gettime=lambda c: up))
        self.addCleanup(setattr, ob, "time", time)
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        for x in ("flip", "heat", "sys/class/thermal/thermal_zone0", "sys/class/power_supply/qcom-battmgr-bat", "proc/pressure"):
            (self.d / x).mkdir(parents=True)
        (self.d / "sys/class/thermal/thermal_zone0/type").write_text("cpu4-top-thermal\n")
        (self.d / "sys/class/thermal/thermal_zone0/temp").write_text("51200\n")
        (self.d / "sys/class/power_supply/qcom-battmgr-bat/capacity").write_text("80\n")
        for n in ("memory", "cpu", "io"):
            (self.d / "proc/pressure" / n).write_text("some avg10=1.50 avg60=0.00 avg300=0.00 total=1\nfull avg10=0.25 avg60=0.00 avg300=0.00 total=1\n")
        (self.d / "proc/meminfo").write_text("MemTotal: 7800000 kB\nMemAvailable: 5000000 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n")

    def put(self, age=0, flip={}, heatrow={}, day=None):
        now = self.wall - age
        base = {"time": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now)), "uptime_s": round(self.up - age)}
        f = dict(dict.fromkeys(heat.watch.FIELDS, ""), **base, flip_c=35.1, flip_ma=0, charger="no", main_c=33.0, main_ma=-250)
        h = dict(dict.fromkeys(heat.FIELDS, ""), **base, boot=(ob.rd("/proc/sys/kernel/random/boot_id"))[:8], surface_c=36.2, chip_max_c=50, cpu0_req=1785, cpu4_req=2745, cpu7_req=3187)
        f.update(flip), h.update(heatrow)
        for d, r in (("flip", f), ("heat", h)):
            with open(self.d / d / ((day or base["time"][:10]) + ".csv"), "a", newline="") as fh:
                w = csv.DictWriter(fh, list(r))
                if not fh.tell():
                    w.writeheader()
                w.writerow(r)

    def take(self):
        return ob.Readings(self.d / "flip", self.d / "heat", self.d).take()

    def test_capacity_refresh_and_final(self):
        self.put()
        path = self.d / "sys/class/power_supply/qcom-battmgr-bat/capacity"
        reader = ob.Readings(self.d / "flip", self.d / "heat", self.d)
        path.write_text("30")
        self.assertEqual(ob.judge(reader.take())[0], "go")
        path.write_text("29")
        reader.level_at -= 9
        self.assertEqual(reader.take()["level_age"], 9)
        reader.level_at -= 1
        self.assertEqual(ob.judge(reader.take())[0], "stop")
        path.write_text("18")
        self.assertEqual(reader.take(final=True)["level"], 18)
        for value in ("", "101", "-1", "unknown"):
            path.write_text(value)
            self.assertEqual(ob.judge(reader.take(final=True))[0], "pause")

    def test_good(self):
        self.put()
        r = self.take()
        self.assertEqual(r["gaps"], [])
        self.assertEqual((r["flip_c"], r["surface_c"], r["chip_c"], r["psi_mem"]["full"]), (35.1, 36.2, 51.2, 0.25))

    def test_old_other_boot_error_empty(self):
        for k in (dict(age=30), dict(heatrow={"boot": "deadbeef"}), dict(flip={"error": "gauge: no reply"}), dict(flip={"flip_c": ""}),
                  dict(flip={"charger": ""}), dict(heatrow={"cpu7_req": ""}), dict(flip={"uptime_s": 5})):
            self.setUp()
            self.put(**k)
            r = self.take()
            self.assertTrue(r["gaps"], k)
            self.assertEqual(ob.judge(r)[0], "pause", k)

    def test_nothing_there(self):
        self.assertEqual(ob.judge(self.take())[0], "pause")

    def test_half_line_and_midnight(self):
        self.put(day="2026-12-22")
        for d, head in (("flip", heat.watch.FIELDS), ("heat", heat.FIELDS)):
            (self.d / d / "2026-12-23.csv").write_text(",".join(head) + "\n2026-12-23T00:0")
        self.assertEqual(self.take()["gaps"], [])

    def test_lost_chip_or_level(self):
        self.put()
        (self.d / "sys/class/thermal/thermal_zone0/temp").unlink()
        self.assertIn("no chip temperature", self.take()["gaps"])
        (self.d / "sys/class/power_supply/qcom-battmgr-bat/capacity").unlink()
        self.assertIn("no main battery level", self.take()["gaps"])


class FakeGroup:
    def __init__(self):
        self.frozen = False

    def freeze(self, on):
        self.frozen = on
        return True

    def alive(self):
        return True

    def usage(self):
        return dict(cpu_us=0, mem=0, read=0, written=0, oom=0)


class Steps(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        ob.STATE = Path(t.name)
        self.g, self.now = FakeGroup(), 1000.0
        ob.time = type("T", (), dict(vars(time), monotonic=lambda: self.now))
        self.addCleanup(setattr, ob, "time", time)
        self.s = ob.Supervisor(dict(id="t", jobs=2, minutes=10, mode="rehearse", cool_for=120), {}, ob.Readings("x", "y"), self.g)

        self.addCleanup(self.s.csv.close)
        self.addCleanup(self.s.log.close)

    def go(self, seconds, order="run", **k):
        end = None
        for _ in range(seconds // 2):
            self.now += 2
            end = self.s.step(reading(**k), order, self.now)
            if end:
                break
        return end

    def test_low_capacity_while_suspended(self):
        self.assertIsNone(self.go(2, flip_c=43))
        self.assertIn("29 %", self.go(2, level=29))
        self.assertTrue(self.g.frozen)

    def test_capacity_stop_and_record(self):
        self.assertIsNone(self.go(2, level=30))
        self.assertIn("29 %", self.go(2, level=29))
        self.assertTrue(self.g.frozen)
        ob.save("setup.json", {"work": str(ob.STATE)})
        self.s.record(reading(level=29, level_age=0), self.now, "suspended")
        with open(ob.STATE / "records/t.csv") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[0]["main_pct_age_s"], "0")
        self.assertIn("minimum 29%", str(ob.summary(rows, [])))
        del rows[0]["main_pct"]
        self.assertIn("not recorded", str(ob.summary(rows, [])))

    def test_suspend_cool_resume(self):
        self.go(20)
        self.go(2, flip_c=43.0)
        self.assertTrue(self.g.frozen)
        self.go(600, flip_c=42.0)
        self.assertTrue(self.g.frozen)
        self.go(110, flip_c=40.0)
        self.assertTrue(self.g.frozen)
        self.go(20, flip_c=40.0)
        self.assertFalse(self.g.frozen)
        self.assertLess(self.s.active, 40)
        self.assertGreater(self.s.waited, 700)

    def test_interrupted_cooling_starts_over(self):
        self.go(2, flip_c=43.0)
        self.go(100), self.go(2, gaps=["gone"]), self.go(100)
        self.assertTrue(self.g.frozen)

    def test_surface_and_chip_are_only_recorded(self):
        self.assertIsNone(self.go(600 - 10, surface_c=55.0, chip_c=97.0))
        self.assertFalse(self.g.frozen)
        self.assertEqual(self.s.peak["surface_c"], 55.0)

    def test_ends(self):
        self.assertIn("charging", self.go(2, flip_ma=10.0))
        self.assertTrue(self.g.frozen)
        self.setUp()
        self.assertIn("flip battery 45.0", self.go(2, flip_c=45.0))
        self.setUp()
        self.assertIn("budget", self.go(700))
        self.setUp()
        self.assertIn("memory", self.go(100, mem=100))
        self.setUp()   # relaxed while suspended, back at the limit right after
        for _ in range(2):
            self.assertIsNone(self.go(2, psi_mem={"full": 25.0}))
            self.assertIsNone(self.go(130))
            self.assertFalse(self.g.frozen)
        self.assertIn("came back 3 times", self.go(2, psi_mem={"full": 25.0}))
        self.setUp()
        self.assertIn("30 minutes", self.go(2000, gaps=["gone"]))
        self.setUp()
        self.assertIn("times in an hour", [self.go(140 * (i % 2) + 2, **({} if i % 2 else {"flip_c": 43})) or "" for i in range(22)][-2])

    def test_owner(self):
        self.go(4, "pause")
        self.assertTrue(self.g.frozen)
        self.go(300, "pause")
        self.assertTrue(self.g.frozen)
        self.go(130, "run")
        self.assertFalse(self.g.frozen)
        self.assertIn("owner", self.go(2, "stop"))

    def test_safe_time_dates_from_the_suspension(self):
        self.go(2, flip_c=43.0)
        self.s.frozen_wall -= 1000
        self.assertAlmostEqual(self.s.safe(), time.time() - 1000 - ob.MARGIN, delta=5)


class Files(unittest.TestCase):
    def test_scrub(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            for n, age, size in (("a.o", 1000, 3), ("b.o", 10, 3), (".b.o.cmd", 10, 3), ("c.o", 1000, 0), ("empty.h", 1000, 0), (".config", 1, 5)):
                (t / n).write_text("x" * size)
                os.utime(t / n, (time.time() - age,) * 2)
            self.assertEqual(ob.scrub(time.time() - 100, [t]), 3)
            self.assertEqual(sorted(p.name for p in t.iterdir()), [".config", "a.o", "empty.h"])

    def test_gate(self):
        with tempfile.TemporaryDirectory() as t:
            here, ob.HERE = ob.HERE, Path(t)
            self.addCleanup(setattr, ob, "HERE", here)
            rel = {"released": True, "commit": ob.WORKLOAD["commit"], "max_jobs": 2, "max_minutes": 10}
            for e, jobs, minutes, ok in ((rel, 2, 10, True), (rel, 3, 10, False), (rel, 2, 11, False), ({**rel, "commit": "b"}, 1, 1, False),
                                         ({**rel, "released": "yes"}, 1, 1, False)):
                (Path(t) / "release.json").write_text(json.dumps(e))
                self.assertEqual(ob.released(jobs, minutes) is None, ok)

    def test_cover2_work_is_protected(self):
        with tempfile.TemporaryDirectory() as w:
            (Path(w) / "build/74a0e8e-78f16fe").mkdir(parents=True)
            self.assertIn("historical cover2", ob.place({"work": w}))

    def test_committed_release_names_the_workload(self):
        rel, w = (json.loads((D / n).read_text()) for n in ("release.json", "workload.json"))
        self.assertEqual(rel["commit"], w["commit"])
        self.assertEqual(len(w["commit"]), 40)


if __name__ == "__main__":
    unittest.main()
