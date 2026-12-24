#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host tests on a fake sysfs. No phone needed. --vadc KERNEL adds the unit check."""
import ast, importlib.machinery, importlib.util, json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
KERNEL = None


def load(name):
    l = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(HERE / name))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(l.name, l))
    l.exec_module(m)
    return m


ot, lim = load("oneli-thermal"), load("oneli-skin-limit")
WARM = {"msm_therm": 41000, "schg_therm": 40000, "chg_therm": 39000, "wifi_therm": 38000, "quiet_therm": 37500,
        "cam_therm": 36000, "xo_therm": 40500}


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


class Fake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        for i, z in enumerate(list(ot.ZONES) + list(ot.PMICS)):
            d = "sys/class/thermal/thermal_zone%d/" % i
            self.put(d + "type", z + "-thermal")
            self.put(d + "temp", 37000 if z in ot.PMICS else 50000 + i * 100)
            self.put(d + "mode", "enabled")
            self.put(d + "trip_point_0_type", "critical")
            self.put(d + "trip_point_0_temp", 110000)
        for k, v in WARM.items():
            self.adc(k, v)
        for c, top in ((0, 1785600), (4, 2745600), (7, 3187200)):
            p = "sys/devices/system/cpu/cpufreq/policy%d/" % c
            for f, v in (("scaling_governor", "schedutil"), ("cpuinfo_max_freq", top), ("cpuinfo_min_freq", 300000),
                         ("scaling_max_freq", top), ("scaling_cur_freq", top), ("cpuinfo_cur_freq", top),
                         ("cpuinfo_avg_freq", top)):
                self.put(p + f, v)
        for f, v in (("cur_freq", 900000000), ("max_freq", 900000000), ("min_freq", 220000000)):
            self.put("sys/class/devfreq/3d00000.gpu/" + f, v)
        self.put("sys/class/power_supply/qcom-battmgr-bat/temp", 312)
        self.irq(0, 2461, 1637)
        self.clock = Clock()

    def put(self, path, v):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("%s\n" % v)

    def adc(self, k, v):
        self.put("sys/bus/iio/devices/iio:device0/in_temp_%s_input" % k, v)

    def zone(self, name, v):
        self.put("sys/class/thermal/thermal_zone%d/temp" % (list(ot.ZONES) + list(ot.PMICS)).index(name), v)

    def irq(self, *n):
        self.put("proc/interrupts", "           CPU0       CPU1\n" + "\n".join(
            " %d:  %d  0  GICv3  %d Level     dcvsh-irq-%d" % (20 + i, v, 62 + i, c)
            for i, (c, v) in enumerate(zip((0, 4, 7), n))))

    def client(self, pid, cid, ns, cycles, fd="5"):
        base = self.root / "proc" / str(pid)
        (base / "fd").mkdir(parents=True, exist_ok=True)
        if not (base / "fd" / fd).is_symlink():
            (base / "fd" / fd).symlink_to("/dev/dri/renderD128")
        self.put("proc/%s/fdinfo/%s" % (pid, fd), "pos:\t0\ndrm-driver:\tmsm\ndrm-client-id:\t%d\n"
                 "drm-engine-gpu:\t%d ns\ndrm-cycles-gpu:\t%d\ndrm-maxfreq-gpu:\t900000000 Hz" % (cid, ns, cycles))

    def monitor(self):
        return ot.Monitor(self.root, self.clock)


class Temperatures(Fake):
    def test_normal(self):
        r = self.monitor().report()
        self.assertEqual(r["warnings"], [])
        self.assertTrue(all(e["state"] == "ok" for e in r["soc"].values()))
        self.assertEqual(r["battery"]["value"], 31200)
        self.assertEqual(r["shutdown_margin"], 110000 - max(e["value"] for e in r["soc"].values()))
        ot.text(r), json.dumps(r)

    def test_pmic_37_is_not_a_measurement(self):
        r = self.monitor().report()
        self.assertTrue(all(e["state"] == "placeholder" for e in r["pmic"].values()))

    def test_missing_zone_and_board(self):
        for p in (self.root / "sys/bus/iio/devices/iio:device0").iterdir():
            p.unlink()
        (self.root / "sys/class/thermal/thermal_zone3/temp").unlink()
        r = self.monitor().report()
        self.assertIsNone(r["board"]["msm_therm"]["value"])
        self.assertEqual(r["surface"]["fuse"]["state"], "missing")
        self.assertIsNone(r["surface"]["skin_level"]["value"])
        self.assertEqual(sum("chip sensors" in w for w in r["warnings"]), 1)
        self.assertTrue(any("No surface estimate" in w for w in r["warnings"]))
        self.assertNotIn(" 0.0 C", ot.text(r).replace("/", ""))

    def test_open_short_and_garbage(self):
        for v in (-40960, 130048):
            self.adc("msm_therm", v)
            r = self.monitor().report()
            self.assertEqual(r["board"]["msm_therm"]["state"], "suspect")
            self.assertEqual(r["surface"]["fuse"]["state"], "missing")
        self.zone("cpu7-top", 200000)
        self.adc("msm_therm", "bogus")
        r = self.monitor().report()
        self.assertEqual(r["soc"]["cpu7-top"]["state"], "suspect")
        self.assertNotEqual(r["hottest"], "cpu7-top")
        self.assertEqual(r["board"]["msm_therm"]["state"], "error")

    def test_slow_conversion_is_suspect_but_one_retry_is_allowed(self):
        path = self.root / "sys/bus/iio/devices/iio:device0/in_temp_msm_therm_input"
        for times, state in (((0, 0.012, 1, 1.012), "suspect"), ((0, 0.012, 1, 1.001), "ok"), ((0, 0.001), "ok")):
            it = iter(times)
            self.assertEqual(ot.board_read(path, lambda: next(it))["state"], state)

    def test_frozen(self):
        m = self.monitor()
        m.report()
        self.clock.t += 130
        self.assertEqual(m.report()["board"]["msm_therm"]["state"], "ok")  # nothing else moved either
        self.zone("gpu-top", 80000)
        self.clock.t += 10
        r = m.report()
        self.assertEqual(r["board"]["msm_therm"]["state"], "stale")
        self.assertEqual(r["soc"]["gpu-top"]["state"], "ok")
        self.assertEqual(r["hottest"], "gpu-top")
        self.adc("msm_therm", 41100)
        self.assertEqual(m.report()["board"]["msm_therm"]["state"], "ok")

    def test_battery_below_zero_cache_and_loss(self):
        self.put("sys/class/power_supply/qcom-battmgr-bat/temp", round((2 ** 32 - 50) / 10))
        m = self.monitor()
        self.assertEqual(m.report()["battery"]["value"], -500)
        (self.root / "sys/class/power_supply/qcom-battmgr-bat/temp").unlink()
        self.assertEqual(m.report()["battery"]["value"], -500)
        self.clock.t += 11
        r = m.report()
        self.assertIsNone(r["battery"]["value"])
        self.assertTrue(any("battery" in w for w in r["warnings"]))


class Surface(Fake):
    def test_bounds(self):
        e = ot.surface(ot.board(self.root))["fuse"]
        t = [(19, 40400), (24, 40000), (18, 39000), (14, 38000)]
        self.assertEqual(e["low"], round(sum(w * v for w, v in t) / 75))
        self.assertEqual(e["high"], round((sum(w * v for w, v in t) + 26 * 41000) / 101))
        self.assertEqual(e["value"], max(e["low"], e["high"]))

    def test_uniform_temperature_maps_to_itself(self):
        for k in WARM:
            self.adc(k, 45000)
        s = ot.surface(ot.board(self.root))
        for k in ot.ESTIMATES:
            self.assertLess(abs(s[k]["value"] - 45000), 200)
        self.assertEqual(s["skin_level"]["value"], 42000)

    def test_tables_match_the_stock_facts(self):
        f = json.loads((HERE / "stock-policy.json").read_text())["sections"]
        flat = lambda k: k.replace("_", "-")
        for name, sec in (("fuse", "FUSE_TEMP"), ("front_back", "FRONT_TEMP"), ("front_back", "BACK_TEMP")):
            s = f[sec]
            self.assertEqual({flat(k): v for k, v in ot.ESTIMATES[name].items()}, dict(zip(s["sensors"], s["weights"])))
            self.assertEqual({k: v for k, v in zip(s["sensors"], s["offsets"]) if v}, {"msm-therm": -600})
        for i in range(6):
            s = f["VR-SKIN%d" % (i + 1)]
            t = dict(zip(s["trip_sensor"], s["thresholds"]))
            self.assertEqual({flat(k): v[i] for k, v in ot.SKIN.items()}, {flat(k): t[flat(k)] for k in ot.SKIN})
            self.assertEqual(f["SKIN%d" % (i + 1)]["action_info"], [str(ot.SKIN_LEVEL[i])])
        for name, sec in (("cpu0", "CPU0"), ("cpu4", "CPU4"), ("cpu7", "CPU7"), ("gpu", "GPU")):
            s = f["MON-MSM-" + sec]
            self.assertEqual(s["sensor"], ["FUSE_TEMP"])
            caps = [None if a.startswith("hotplug") else int(i) for a, i in zip(s["actions"], s["action_info"])]
            self.assertEqual(list(ot.CAPS[name]), list(zip(s["thresholds"], s["thresholds_clr"], caps)))


class Clocks(Fake):
    def test_requested_is_not_effective(self):
        self.put("sys/devices/system/cpu/cpufreq/policy7/cpuinfo_cur_freq", 2208000)
        m = self.monitor()
        self.irq(0, 2470, 1640)
        c = m.report()
        self.assertEqual(c["cpu"]["cpu7"]["requested"]["value"], 3187200)
        self.assertEqual(c["cpu"]["cpu7"]["hardware"]["value"], 2208000)
        self.assertEqual(c["cpu"]["cpu7"]["below_request"], {"samples": 20, "below": 20})
        self.assertEqual(c["cpu"]["cpu4"]["below_request"]["below"], 0)
        self.assertEqual([c["cpu"][k]["throttle_events"]["new"] for k in ("cpu0", "cpu4", "cpu7")], [0, 9, 3])
        self.assertTrue(any(w.startswith("cpu7 ran below") for w in c["warnings"]))

    def test_hardware_clock_needs_schedutil(self):
        self.put("sys/devices/system/cpu/cpufreq/policy4/scaling_governor", "performance")
        e = self.monitor().report()["cpu"]["cpu4"]
        self.assertIsNone(e["hardware"]["value"])
        self.assertEqual(e["below_request"]["samples"], 0)

    def test_gpu_clock_from_cycles(self):
        self.client(10, 1, 10 ** 9, 5 * 10 ** 8)
        self.client(11, 2, 0, 0)
        self.client(12, 1, 10 ** 9, 5 * 10 ** 8, "9")  # the same client seen twice
        m = self.monitor()
        self.clock.t += 1
        for pid, fd in ((10, "5"), (12, "9")):
            self.client(pid, 1, 10 ** 9 + 4 * 10 ** 8, 5 * 10 ** 8 + 4 * 439 * 10 ** 5, fd)
        g = m.report()["gpu"]
        self.assertEqual(g["requested"]["value"], 900000000)
        self.assertEqual(g["measured"]["value"], 439000000)
        self.assertAlmostEqual(g["busy_percent"], 40, delta=1)

    def test_gpu_idle(self):
        self.client(10, 1, 5, 5)
        self.assertEqual(self.monitor().report()["gpu"]["measured"]["state"], "idle")


class Trace(unittest.TestCase):
    TOP, CAP = {0: 1785600, 4: 2745600, 7: 3187200}, {0: 300, 4: 800, 7: 1024}

    def ev(self, t, s):
        return "  kworker/7:1-99  [007] d..2. %10.6f: %s\n" % (t, s)

    def test_limit_below_request(self):
        r = ot.trace([self.ev(10, "cpu_frequency: state=3187200 cpu_id=7"),
                      self.ev(11, "hw_pressure_update: cpu=7 hw_pressure=256"),
                      self.ev(13, "hw_pressure_update: cpu=7 hw_pressure=0"),
                      self.ev(14, "thermal_temperature: thermal_zone=cpu7-top-thermal id=9 temp_prev=94000 temp=95100")],
                     self.TOP, self.CAP)
        c = r["cpu"]["cpu7"]
        self.assertEqual((c["seen_s"], c["below_request_s"], c["below_percent"]), (4, 2, 50))
        self.assertEqual(c["lowest_limit_khz"], 2390400)
        self.assertEqual(c["clock_lost_percent"], 12.5)
        self.assertEqual(r["peak_temp"], {"cpu7-top-thermal": 95100})

    def test_leftover_pressure_is_not_throttling(self):
        # The last update equals the lowered request. The value stays until the next event.
        p = round(800 * (1 - 1651200 / 2745600))
        r = ot.trace([self.ev(1, "cpu_frequency: state=1651200 cpu_id=4"), self.ev(1.1, "cpu_frequency: state=1651200 cpu_id=5"),
                      self.ev(2, "hw_pressure_update: cpu=4 hw_pressure=%d" % p), self.ev(9, "cpu_frequency: state=1651200 cpu_id=4")],
                     self.TOP, self.CAP)
        self.assertEqual(r["cpu"]["cpu4"]["below_request_s"], 0)

    def test_empty(self):
        self.assertIsNone(ot.trace(["# tracer: nop\n"], self.TOP, self.CAP)["cpu"]["cpu0"]["below_percent"])


class Limit(Fake):
    def run_with(self, temps, apply=True):
        it, log = iter(temps), []
        first = temps[0]
        calls = [0]

        def sensor(_):
            calls[0] += 1
            return first if calls[0] == 1 else next(it)
        state = []

        def sleep(_):
            state.append({t: int(ot.rd(self.root / p)) for t, p in self.PATHS.items()})
        lim.run(self.root, apply, rounds=len(temps), sleep=sleep, out=log.append, sensor=sensor)
        return state, log

    PATHS = {"cpu0": "sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq",
             "cpu4": "sys/devices/system/cpu/cpufreq/policy4/scaling_max_freq",
             "cpu7": "sys/devices/system/cpu/cpufreq/policy7/scaling_max_freq",
             "gpu": "sys/class/devfreq/3d00000.gpu/max_freq"}

    def now(self):
        return {t: int(ot.rd(self.root / p)) for t, p in self.PATHS.items()}

    def test_steps_hysteresis_restore(self):
        before = self.now()
        s, _ = self.run_with([30000, 40500, 39500, 38900, 46000, 44500, 42900, 30000])
        self.assertEqual([x["cpu4"] for x in s], [2745600, 1651200, 1651200, 2745600, 1209600, 1209600, 1440000, 2745600])
        self.assertEqual([x["cpu7"] for x in s], [3187200, 1401600, 1401600, 3187200, 300000, 300000, 300000, 3187200])
        self.assertEqual([x["gpu"] // 10 ** 6 for x in s], [900, 900, 900, 900, 324, 324, 364, 900])
        self.assertEqual(self.now(), before)

    def test_dry_run_changes_nothing(self):
        s, log = self.run_with([30000, 50000], apply=False)
        self.assertEqual(s[0], s[1])
        self.assertTrue(log and all("not applied" in x for x in log))

    def test_never_raises_a_limit(self):
        self.put(self.PATHS["cpu4"], 1100000)
        s, _ = self.run_with([30000, 40500, 50000, 30000])
        self.assertTrue(all(x["cpu4"] == 1100000 for x in s))

    def test_lost_sensors_step_down(self):
        s, _ = self.run_with([30000, None, None, None, None, 30000])
        self.assertEqual([x["cpu4"] for x in s], [2745600, 2745600, 2745600, 1651200, 1651200, 2745600])
        s, _ = self.run_with([46000, None, None, None])
        self.assertEqual(s[-1]["cpu4"], 1209600)

    def test_foreign_change_is_kept(self):
        t = lim.targets(self.root)[0]
        t.step(43000, True)
        self.put(self.PATHS["cpu0"], 998400)
        t.restore()
        self.assertEqual(self.now()["cpu0"], 998400)

    def test_refuses_without_sensors(self):
        (self.root / "sys/bus/iio/devices/iio:device0/in_temp_msm_therm_input").unlink()
        with self.assertRaises(SystemExit):
            lim.run(self.root, True, rounds=1)


class ReadOnly(Fake):
    def test_monitor_source_opens_nothing_for_writing(self):
        tree = ast.parse((HERE / "oneli-thermal").read_text())
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute):
                self.assertNotIn(n.attr, ("write", "write_text", "write_bytes", "system", "popen", "ioctl", "O_WRONLY",
                                          "O_RDWR", "unlink", "mkdir", "kill"))
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "open":
                modes = [a.value for a in n.args[1:] if isinstance(a, ast.Constant)]
                self.assertIn(modes, ([], ["rb"]))

    def test_monitor_leaves_the_tree_unchanged(self):
        snap = lambda: {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob("*") if p.is_file()}
        a = snap()
        self.monitor().report()
        self.assertEqual(a, snap())


class Units(unittest.TestCase):
    """ADC code to temperature through the kernel's own functions, built for the host."""

    def test_vadc(self):
        if not KERNEL:
            self.skipTest("needs --vadc KERNEL")
        with tempfile.TemporaryDirectory() as t:
            src = (Path(KERNEL) / "drivers/iio/adc/qcom-vadc-common.c").read_text()
            table = re.search(r"static const struct vadc_map_pt adcmap7_100k\[\] = \{.*?\n\};", src, re.S)[0]
            fn = [re.search(r"static int %s\([^;{]*\)\n\{.*?\n\}" % f, src, re.S)[0]
                  for f in ("qcom_vadc_map_voltage_temp", "qcom_vadc7_scale_hw_calib_therm")]
            hdr = (Path(KERNEL) / "include/linux/iio/adc/qcom-vadc-common.h").read_text()
            defs = "\n".join(re.findall(r"#define (?:RATIO_MAX_ADC7|R_PU_100K)\b.*", hdr))
            fix = (Path(KERNEL) / "include/linux/fixp-arith.h").read_text()
            interp = re.search(r"static inline int fixp_linear_interpolate\(.*?\n\}", fix, re.S)[0]
            Path(t, "v.c").write_text("""#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
typedef int64_t s64; typedef int32_t s32; typedef uint32_t u32; typedef uint16_t u16;
#define BIT(n) (1L << (n))
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define div64_s64(a, b) ((s64)(a) / (s64)(b))
struct vadc_map_pt { s32 x, y; }; struct u32_fract; struct adc5_data;
%s\n%s\n%s\n%s\n%s
int main(int c, char **v) { for (int i = 1; i < c; i++) { int r = 0, e = qcom_vadc7_scale_hw_calib_therm(0, 0, atoi(v[i]), &r);
 if (e) puts("error"); else printf("%%d\\n", r); } }""" % (defs, table, interp, fn[0], fn[1]))
            subprocess.run(["cc", "-Wall", "-Werror", "-o", t + "/v", t + "/v.c"], check=True)
            m = re.search(r"RATIO_MAX_ADC7\s+(BIT\()?(\w+)", defs)
            full = 1 << int(m[2]) if m[1] else int(m[2], 0)
            code = lambda ohm: round(full * ohm / (ohm + 100000))
            out = subprocess.run([t + "/v"] + [str(x) for x in (code(100000), code(50681), code(39207), code(23104), 1,
                                                                full - 1, full)], capture_output=True, text=True).stdout.split()
            print("\n  ADC full scale %d, codes to m°C: %s" % (full, out))
            for got, want in zip(out, (25600, 40960, 47104, 60416)):
                self.assertLess(abs(int(got) - want), 30)
            # a short reads far too hot, an open input far too cold: both outside the monitor's range
            self.assertGreaterEqual(int(out[4]), 120000)
            self.assertLessEqual(int(out[5]), -30000)
            self.assertEqual(out[6], "error")


if __name__ == "__main__":
    if "--vadc" in sys.argv:
        i = sys.argv.index("--vadc")
        KERNEL = sys.argv[i + 1]
        del sys.argv[i:i + 2]
    unittest.main()
