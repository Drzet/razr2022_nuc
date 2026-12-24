#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""fp-run and fp-report in a made-up phone, with busybox tools as on the device. The
shell is dash: this busybox would run its own dmesg and modprobe instead of ours."""
import hashlib, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; R = H / "ramboot"; BB, SH = shutil.which("busybox"), shutil.which("dash")
# As on the phone, 24 December: options that contain the words of real faults.
CMD = "[    0.000000] Kernel command line: console=null kernel.panic_on_rcu_stall=1 oneli.manual\nrcu: \tRCU CPU stall warnings timeout set to 60\nWARNING: at start\n"
TOOLS = {
    "modprobe": '''echo "modprobe $1" >> $ROOT/calls; [ -e $ROOT/no-$1 ] && exit 1
case $1 in qcomtee) touch $ROOT/dev/tee0;; fpc1264_tee) touch $ROOT/dev/fpc1020;;
cyttsp5) mkdir -p $ROOT/sys/class/input/event3/device; echo cyttsp5 > $ROOT/sys/class/input/event3/device/name; echo "cyttsp5 0-0024: protocol 1.7, firmware 1.0" >> $ROOT/dmesg;; esac; exit 0''',
    "dmesg": "cat $ROOT/dmesg", "uname": "echo 7.3.0-test",
}
TOUCH = '''#!/bin/dash
echo "test $2" >> $ROOT/calls; [ -e $ROOT/oops-$2 ] && echo "Internal error: Oops" >> $ROOT/dmesg; [ -e $ROOT/bus-$2 ] && echo "geni_i2c a94000.i2c: transfer failed" >> $ROOT/dmesg
[ -e $ROOT/crash-$2 ] && kill -SEGV $$; [ -e $ROOT/fail-$2 ] && { echo "S $2 FAILED"; exit 1; }
echo "S captures 5 good, 0 refused, 0 missed"; exit 0'''


@unittest.skipUnless(BB and SH, "needs busybox and dash")
class Phone(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.r = r = Path(t.name)
        for d in ("run", "dev", "etc", "bin", "mnt/fw/image", "sys/class/regulator"): (r / d).mkdir(parents=True)
        self.w = lambda p, s: ((r / p).parent.mkdir(parents=True, exist_ok=True), (r / p).write_text(str(s) + "\n"))
        self.w("dmesg", CMD + "oneli-up: manual mode"); self.w("run/fp-go", "")
        sums = []
        for i in range(9):
            b = b"ta%d" % i; f = "f%d" % i; (r / "mnt/fw/image" / f).write_bytes(b); sums.append("%s  %s" % (hashlib.sha256(b).hexdigest(), f))
        self.w("etc/fpctzapp64.sha256", "\n".join(sums))
        for n, s in TOOLS.items(): p = r / "bin" / n; p.write_text("#!%s\n" % SH + s); p.chmod(0o755)
        (r / "bin/touch-test").write_text(TOUCH); (r / "bin/touch-test").chmod(0o755)
        for a in ("sed", "grep", "cat", "sleep", "sha256sum", "tail", "touch", "mkdir", "awk", "sort", "uniq", "head", "cut", "rm"): (r / "bin" / a).symlink_to(BB)

    def go(self, *flags):
        for f in flags: self.w(f, "on")
        e = {"ROOT": str(self.r), "PATH": str(self.r / "bin"), "PAUSE": "0", "TOUCH": str(self.r / "bin/touch-test")}
        p = subprocess.run([SH, str(R / "fp-run")], cwd=self.r, env=e, capture_output=True, text=True, timeout=60)
        self.log = p.stdout + "R ended %d\n" % p.returncode; (self.r / "log").write_text(self.log)
        self.rep = subprocess.run([SH, str(R / "fp-report"), "log", "dmesg"], cwd=self.r, env=e, capture_output=True, text=True).stdout
        self.calls = (self.r / "calls").read_text().split("\n")[:-1] if (self.r / "calls").exists() else []
        self.assertEqual(p.stderr.replace("Segmentation fault", "").strip(), "", p.stderr)

    def test_pass_twice_without_restart(self):
        for _ in range(2):
            self.go(); self.assertIn("RESULT: PASS", self.rep, self.log); self.assertIn("cover_controller protocol 1.7", self.rep)
        self.assertEqual(self.calls[:7], ["modprobe qcomtee", "modprobe fpc1264_tee", "test sensor", "modprobe gpi", "modprobe i2c-qcom-geni", "modprobe cyttsp5", "test cover"])

    def test_not_passed(self):
        for name, flag, want, cover in (("hash", "mnt/fw/image/f3", "not passed: firmware", 0), ("driver", "no-fpc1264_tee", "drivers failed", 0), ("sensor", "fail-sensor", "not passed: sensor", 1), ("crash", "crash-sensor", "sensor failed 139", 1),
                                        ("fault", "oops-sensor", "fault_line Internal", 0), ("cover", "fail-cover", "not passed: cover", 1), ("bus", "bus-cover", "bus_errors 1", 1)):
            with self.subTest(name):
                self.setUp(); self.go(flag); self.assertIn("RESULT: not passed", self.rep); self.assertIn(want, self.rep); self.assertEqual("test cover" in self.calls, bool(cover))


class Ramdisk(unittest.TestCase):
    def test_check(self):
        import importlib.machinery, importlib.util
        l = importlib.machinery.SourceFileLoader("cr", str(R / "check-ramdisk")); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("cr", l)); l.exec_module(m)
        K, f = "kernel/drivers/", lambda d=b"": (1, 0, 0, d)
        mods = [K + "tee/qcomtee/qcomtee.ko", K + "misc/fpc1264_tee.ko", K + "dma/qcom/gpi.ko", K + "i2c/busses/i2c-qcom-geni.ko", K + "input/touchscreen/cyttsp5.ko"]; boot = [K + "power/qcom_battmgr.ko", K + "ufs/host/ufs-qcom.ko"]
        root = "lib/modules/r/"; dirs = lambda ms: {x.rsplit("/", i)[0]: f() for x in (root + k for k in ms) for i in range(1, x.count("/") - 2)}
        a = {"init": f(b"i"), "etc/rc.local": f(b"rc")} | {root + b: f() for b in boot} | dirs(boot)
        b = a | {"etc/rc.local": f(b"fp"), "etc/rc.local.base": f(b"rc"), "bin/fp-run": f(), "bin/fp-report": f(), "bin/oneli-fp-touch": f(), "etc/fpctzapp64.sha256": f()} | {root + x: f() for x in mods} | dirs(mods)
        dep = {x: "" for x in mods + boot}
        m.check(a, b, mods, "r", dep)
        for n, x, d in (("firmware", b | {"lib/firmware/x": f()}, dep), ("init", b | {"init": f(b"z")}, dep), ("dependency", b, dep | {mods[0]: " kernel/lib/x.ko"}), ("no UFS", b, {k: v for k, v in dep.items() if "ufs" not in k})):
            with self.subTest(n), self.assertRaises(SystemExit): m.check(a, x, mods, "r", d)


if __name__ == "__main__":
    unittest.main()
