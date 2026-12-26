#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host tests for the monitoring candidate. No phone, no kernel tree."""
import gzip, importlib.machinery, importlib.util, io, re, shutil, struct, subprocess, sys, tarfile, tempfile, time, unittest
from contextlib import redirect_stdout
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent


def load(n):
    l = importlib.machinery.SourceFileLoader(n.replace("-", "_"), str(H / n))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(l.name, l)); l.exec_module(m); return m


heat, ci, mc = load("oneli-heat-log"), load("compare-image"), load("monitor-check")
W = heat.watch


def options(p):
    t = subprocess.run(["bash", "-c", '. "$0"; echo "$EXTRA_PATCHES"; echo "$EXTRA_CONFIG"', p], capture_output=True, text=True, check=True).stdout.splitlines()
    return t[0].split(), t[1].split()


class Recipe(unittest.TestCase):
    def test_complete_and_nothing_else(self):
        p, c = options(H / "options.sh"); N = H.parent.parent
        ip, ic = options(N / "iris/options.sh"); tp, tc = options(H.parent / "thermal/options.sh")
        self.assertEqual(p, ip + tp + ["../optional/pack-telemetry/patches/0001-oneli-flip-i2c-bus.patch", "../optional/cover-display/0001-oneli-cover-display.patch", "../optional/cover-display/0002-dpu-cmd-encoder-ctl-cleanup.patch"])
        drop = lambda x: [i for i in x if "LOCALVERSION" not in i]
        self.assertEqual(c, drop(ic) + drop(tc) + ["CONFIG_I2C_CHARDEV=y", "CONFIG_BACKLIGHT_CLASS_DEVICE=m", "CONFIG_DRM_PANEL_ONELI_COVER=m", 'CONFIG_LOCALVERSION="-dpdiag-iris3-cover3"'])
        for x in p: self.assertTrue((N / "patches" / x).is_file(), x)

    def test_nothing_writes_a_control(self):
        for f in ("oneli-heat-log", "monitor-check"):
            s = (H / f).read_text()
            for bad in ("write_text", '"w"', "I2C", "scaling_", "cur_state", "skin-limit"): self.assertNotIn(bad, s, f)


class Heat(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = Path(self.t.name)

    def flipline(self, **k):
        r = dict.fromkeys(W.FIELDS, "")
        r.update(time=time.strftime("%Y-%m-%dT%H:%M:%S"), uptime_s=1000, flip_c=39.6, gauge_chip_c=38, flip_ma=0, flip_mv=4287, flip_pct=99, charger="no", main_c=33.0, main_ma=-279)
        r.update(k); W.write(self.d, r); return r

    def test_flip_only_if_fresh_and_same_boot(self):
        now = time.time()
        self.assertIn("nothing", heat.flip(self.d, 1000, now)[1]); self.flipline()
        r, why = heat.flip(self.d, 1008, now); self.assertEqual((r["flip_c"], why), ("39.6", None))
        for up, t in ((1031, now), (40, now), (1005, now + 3600)): self.assertIsNone(heat.flip(self.d, up, t)[0])
        with open(next(self.d.glob("*.csv")), "a") as f: f.write("2026-12-2")          # line being written
        self.assertEqual(heat.flip(self.d, 1008, now)[0]["flip_c"], "39.6")

    def rep(self):
        ok = lambda v: {"value": v, "state": "ok"}; bad = lambda s: {"value": None, "state": s}
        cpu = {"max": ok(3187200), "cap": ok(3187200), "requested": ok(3187200), "measured": ok(2400000), "hardware": ok(2500000), "throttle_events": {"new": 3}}
        return {"soc": {"cpu7-top": ok(91200), "gpu-top": ok(80000), "video": ok(95000), "mem": bad("error")},
                "board": {k: ok(41000) for k in heat.thermal.BOARD} | {"conn_therm": {"value": -40000, "state": "suspect"}},
                "battery": ok(33000), "surface": {"fuse": ok(42100)}, "cooling_active": {},
                "cpu": {"cpu0": cpu, "cpu4": cpu, "cpu7": cpu | {"measured": bad("idle")}}, "gpu": {"error": "x"}}

    def test_row(self):
        r = heat.row(self.rep(), self.flipline(), None, "abcdef0123", 1002)
        self.assertEqual([r[k] for k in ("boot", "flip_c", "chip_max_c", "cpu_max_c", "gpu_max_c", "surface_c", "conn_therm", "cpu0_real", "cpu7_real", "gpu_req")],
                         ["abcdef01", 39.6, 95.0, 91.2, 80.0, 42.1, "", 2400, 2500, ""])
        self.assertEqual(r["problems"], "conn_therm suspect"); self.assertEqual(set(r), set(heat.FIELDS))
        r = heat.row(self.rep(), None, "flip log: nothing there", "a", 1); self.assertEqual(r["flip_c"], ""); self.assertIn("nothing there", r["problems"])

    def test_warnings(self):
        r = heat.row(self.rep(), self.flipline(), None, "a", 1); self.assertEqual(heat.found(r, 5), [])
        self.assertEqual([k for k, _ in heat.found(r | {"surface_c": 45.0}, 6)], ["surface", "flip log"])

    def rows(self, flip, share, n=60, chip=60, boot="a", start=0, **k):
        b = dict.fromkeys(heat.FIELDS, "")
        b.update(boot=boot, flip_c=flip, chip_max_c=chip, main_c=33, cpu7_max=3000, cpu7_cap=3000, cpu7_req=3000, cpu7_real=3000 * share); b.update(k)
        return [{a: str(v) for a, v in (b | {"uptime_s": start + i * 30}).items()} for i in range(n)]

    def result(self, r): return "\n".join(heat.analyse(r))

    def test_verdicts(self):
        cool = self.rows(35, 1.0)
        self.assertIn("a limit outside Linux is possible", self.result(cool + self.rows(41, 0.8, start=5000)))
        self.assertIn("no sign of a limit tied to battery heat, up to 41.0", self.result(cool + self.rows(41, 0.99, start=5000)))
        self.assertIn("Nothing keeps it at 40", self.result(cool + self.rows(41, 0.99, start=5000)))
        # A hotter chip explains the lower clock: not blamed on the battery.
        self.assertIn("no answer yet", self.result(cool + self.rows(39, 0.7, chip=90, start=5000)))
        self.assertIn("does not show a limit", self.result(cool))
        self.assertIn("no answer yet", self.result(cool + self.rows(41, 0.5, n=8, start=5000)))
        # 60 samples within one short episode are not 60 observations.
        burst = self.rows(41, 0.5, start=9000)
        for i, r in enumerate(burst): r["uptime_s"] = str(9000 + i)
        self.assertIn("no answer yet", self.result(cool + burst))
        # Capped by Linux, or not asked for full speed: no evidence.
        for k in ({"cpu7_cap": 1400}, {"cpu7_req": 1400}): self.assertIn("no answer yet", self.result(cool + self.rows(41, 0.4, start=5000, **k)))
        self.assertIn("flip temperature is missing", self.result(self.rows("", 1.0)))

    def test_monitor_check(self):
        r = {k: str(v) for k, v in self.flipline().items()}
        self.assertEqual(mc.judge("f", 5, 8, r, mc.NEED_FLIP, 1004), [])
        self.assertTrue(mc.judge("f", 5, 6, r, mc.NEED_FLIP, 1004)); self.assertTrue(mc.judge("f", 5, 8, r, mc.NEED_FLIP, 1090))
        self.assertTrue(mc.judge("f", 5, 8, r | {"flip_ma": ""}, mc.NEED_FLIP, 1004)); self.assertTrue(mc.judge("f", 0, 0, None, mc.NEED_FLIP, 1))


def dtb(tree):
    names, s, off = b"", b"", {}
    def prop(k, v):
        nonlocal names
        if k not in off: off[k] = len(names); names += k.encode() + b"\0"
        return struct.pack(">3I", 3, len(v), off[k]) + v + bytes(-len(v) % 4)
    def node(n, t):
        out = struct.pack(">I", 1) + (n.encode() + b"\0") + bytes(-(len(n) + 1) % 4)
        for k, v in t.items():
            if not isinstance(v, dict): out += prop(k, v)
        for k, v in t.items():
            if isinstance(v, dict): out += node(k, v)
        return out + struct.pack(">I", 2)
    s = node("", tree) + struct.pack(">I", 9)
    return struct.pack(">10I", 0xd00dfeed, 40 + len(s) + len(names), 40, 40 + len(s), 0, 17, 16, 0, len(names), len(s)) + s + names


def tree(new=False, cover=None, **over):
    adc, i2c, pins = {}, {"status": b"disabled\0"}, {"pins": b"x\0"}
    cover = new if cover is None else cover
    # The new nodes move the reference number of the clock from 7 to 9.
    clk = struct.pack(">I", 9 if cover else 7)
    dsi, phy = {"status": b"disabled\0", "ports": {"port@1": {"endpoint": {}}}}, {"status": b"disabled\0", "compatible": b"qcom,a\0"}
    rails, te = {}, {}
    if cover:
        dsi = {"status": b"okay\0", "vdda-supply": b"\0\0\0\1", "ports": {"port@1": {"endpoint": {"data-lanes": bytes(8)}}}, "panel@0": {"reg": bytes(4), "port": {"endpoint": {"x": b""}}}}
        phy = {"status": b"okay\0", "compatible": b"qcom,sm8475-dsi-phy-4nm\0", "vdds-supply": b"\0\0\0\2"}
        rails, te = {"ldo2": {"phandle": struct.pack(">I", 7)}, "ldo3": {"x": b""}}, {"cover-te-state": {"pins": b"gpio87\0"}}
    if new:
        adc = {"channel@%x" % i: {"reg": b"\0\0\0\1"} for i in range(11)}; i2c = {"status": b"okay\0", "clock-frequency": struct.pack(">I", 100000)}
        pins = {"pins": b"x\0", "drive-strength": struct.pack(">I", 2), "bias-pull-up": b""}
    return {"compatible": b"motorola,oneli\0", "pad": bytes(5000), "soc@0": {"spmi@c400000": {"pmic@0": {"adc@3100": adc}}, "geniqup@9c0000": {"i2c@988000": i2c},
            "pinctrl@f100000": {"qup-i2c2-data-clk-state": pins} | te,
            "clk": {"phandle": clk}, "user": {"clocks": clk}, "rsc@17a00000": {"regulators-1": rails}, "clock-controller@af00000": {"clocks": bytes(4)},
            "display-subsystem@ae00000": {"dsi@ae96000": dsi, "phy@ae96400": phy}} | over}


def cpio(files):
    out = b""
    for n, d in list(files.items()) + [("TRAILER!!!", b"")]:
        f = [1, 0o100755, 0, 0, 1, 0, len(d), 0, 0, 0, 0, len(n) + 1, 0]
        h = b"070701" + b"".join(b"%08x" % x for x in f) + n.encode() + b"\0"
        out += h + bytes(-len(h) % 4) + d + bytes(-len(d) % 4)
    return out


@unittest.skipUnless(shutil.which("lz4"), "needs lz4")
class Image(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = Path(self.t.name)

    def image(self, name, v, new, files={}, conf="", **over):
        rel = "7.3.0-rc6-dpdiag-%s-gx" % v
        c = 'CONFIG_LOCALVERSION="-dpdiag-%s"\nCONFIG_I2C_CHARDEV=y\nCONFIG_QCOM_SPMI_ADC5=m\nCONFIG_ARM64_AMU_EXTN=y\nCONFIG_DEBUG_KERNEL=y\nCONFIG_VIDEO_QCOM_IRIS=m\nCONFIG_SM_VIDEOCC_8450=m\nCONFIG_BACKLIGHT_CLASS_DEVICE=m\n' % v + ("CONFIG_DRM_PANEL_ONELI_COVER=m\n" if new else "") + conf
        k = b"K" * 99 + dtb(tree(new, **over)) + b"IKCFG_ST" + gzip.compress(c.encode()) + b"IKCFG_ED"
        f = {"init": b"guard", "bin/oneli-up": b"up", "etc/oneli-modules.md5": v.encode(), "lib/modules/%s/a.ko" % rel: v.encode(), "lib/firmware/qcom/g.bin": b"fw", "bin/dp-up": b"cover first" if new else b"old"}
        if new: f |= {"lib/modules/%s/kernel/drivers/gpu/drm/panel/panel-oneli-cover.ko" % rel: b"p", "bin/cover-wake": b"w"}
        f = {k: v for k, v in (f | files).items() if v is not None}
        r = subprocess.run(["lz4", "-l", "-c"], input=cpio(f), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout
        h = bytearray(4096); h[:8] = b"ANDROID!"; struct.pack_into("<2I", h, 8, len(k), len(r))
        p = self.d / name; p.write_bytes(bytes(h) + k + bytes(-len(k) % 4096) + r); return str(p)

    def go(self, b, a=None):
        o = io.StringIO()
        with redirect_stdout(o): (self.d / "dp-up").write_bytes(b"cover first"); ci.main([a or self.image("a", "iris2", False), b, str(self.d / "dp-up")])
        return o.getvalue()

    def test_intended_passes(self):
        o = self.go(self.image("b", "iris3-cover3", True)); self.assertIn("PASS: only", o); self.assertIn("11 sensor", o); self.assertIn("6 cover", o); self.assertIn("3 differ", o); self.assertIn("added: cover-wake, panel-oneli-cover.ko", o)

    def test_anything_else_stops(self):
        for n, kw in (("init", dict(files={"init": b"other"})), ("extra file", dict(files={"etc/x": b""})), ("firmware", dict(files={"lib/firmware/qcom/g.bin": b"z"})),
                      ("setting", dict(conf="CONFIG_FTRACE=y\n")), ("debug", dict(conf="CONFIG_DMABUF_DEBUG=y\n")), ("node", {"regulator": {"min": b"\0"}}),
                      ("no cover nodes", dict(cover=False)), ("other clock", {"user": {"clocks": struct.pack(">I", 7)}}), ("old dp-up", dict(files={"bin/dp-up": b"old"})),
                      ("no cover driver", dict(files={"lib/modules/7.3.0-rc6-dpdiag-iris3-cover3-gx/kernel/drivers/gpu/drm/panel/panel-oneli-cover.ko": None})),
                      ("no cover-wake", dict(files={"bin/cover-wake": None})), ("cover setting off", dict(conf="CONFIG_DRM_PANEL_ONELI_COVER=n\n"))):
            with self.subTest(n), self.assertRaises(SystemExit): self.go(self.image("b", "iris3-cover3", True, **kw))
        with self.assertRaises(SystemExit): self.go(self.image("b", "iris3-cover3", False))
        with self.assertRaises(SystemExit): self.go(self.image("b", "iris2", True))


class Modules(unittest.TestCase):
    def test_module_diff(self):
        with tempfile.TemporaryDirectory() as t:
            def tar(n, mods, adc=b"of:N*T*Cqcom,spmi-adc7 conversion timed out", inside=b""):
                A = "kernel/drivers/iio/adc/qcom-spmi-adc5.ko"
                f = {m: b"" for m in mods} | {A: adc, "modules.dep": (A + ": kernel/v.ko\n").encode(), "modules.builtin": inside}
                with tarfile.open(Path(t, n), "w") as x:
                    for k, v in f.items(): i = tarfile.TarInfo("lib/modules/%s/%s" % (n, k)); i.size = len(v); x.addfile(i, io.BytesIO(v))
                return str(Path(t, n))
            run = lambda *a: subprocess.run([sys.executable, H / "module-diff", *a], capture_output=True).returncode
            a = tar("a", ["kernel/v.ko", "kernel/w.ko"])
            self.assertEqual(run(a, a), 0); self.assertEqual(run(a), 0)
            self.assertNotEqual(run(a, tar("b", ["kernel/v.ko"])), 0); self.assertNotEqual(run(a, tar("c", ["kernel/w.ko", "kernel/x.ko"])), 0)
            self.assertEqual(run(a, tar("e", ["kernel/v.ko"], inside=b"kernel/w.ko\n")), 0); self.assertNotEqual(run(a, tar("f", ["kernel/v.ko"], inside=b"kernel/ww.ko\n")), 0)
            self.assertNotEqual(run(a, tar("d", ["kernel/v.ko", "kernel/w.ko"], b"of:N*T*Cqcom,spmi-adc7")), 0)


if __name__ == "__main__":
    unittest.main()
