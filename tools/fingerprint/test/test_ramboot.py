#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""fp-run and fp-report in a made-up phone, with busybox tools as on the device. The
shell is dash: this busybox would run its own dmesg and modprobe instead of ours.
Each failure must stop at its step and leave the sensor untouched where it should."""
import hashlib, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; R = H / "ramboot"; BB, SH = shutil.which("busybox"), shutil.which("dash")
TOOLS = {
    "modprobe": '''echo "modprobe $1" >> $ROOT/calls; [ -e $ROOT/no-$1 ] && exit 1
echo "$1 1" >> $ROOT/proc/modules
case $1 in qcomtee) [ -e $ROOT/no-interface ] && exit 0; mkdir -p $ROOT/sys/bus/platform/devices/qcomtee; [ -e $ROOT/no-node ] && exit 0; touch $ROOT/dev/tee0; echo "QTEE version 5.2.1" >> $ROOT/dmesg;; qseecomtee) touch $ROOT/dev/teepriv1;;
fpc1264_tee) mkdir -p $ROOT/sys/devices/platform/fingerprint; touch $ROOT/dev/fpc1020; echo 1 > $ROOT/sys/devices/platform/fingerprint/irq_count
  cat $ROOT/early 2>/dev/null > $ROOT/sys/devices/platform/fingerprint/power_state || echo off > $ROOT/sys/devices/platform/fingerprint/power_state;; esac''',
    "rmmod": '''echo "rmmod $1" >> $ROOT/calls; [ -e $ROOT/no-rmmod ] && exit 1; [ -e $ROOT/false-rmmod ] && exit 0
grep -v "^$1 " $ROOT/proc/modules > $ROOT/m; cat $ROOT/m > $ROOT/proc/modules; [ $1 != qcomtee ] || rm -f $ROOT/dev/tee0''',
    "dmesg": "cat $ROOT/dmesg",
    "uname": "echo 7.3.0-test",
}
# As on the phone, 24 December: options that contain the words of real faults.
CMD = "[    0.000000] Kernel command line: console=null kernel.panic_on_rcu_stall=1 log_buf_len=256K oneli.manual\n[    0.000000] rcu: \tRCU CPU stall warnings timeout set to 60\n"
PROBE = '''#!/bin/dash
echo "probe $1 $3" >> $ROOT/calls; L=$ROOT/sys/class/regulator/regulator.1
if [ "$3" = sensor-info ]; then echo enabled > $L/state; echo 1 > $L/num_users; echo 3304000 > $L/microvolts; sleep 0.3
  [ -e $ROOT/stuck-l9c ] || { echo disabled > $L/state; echo 0 > $L/num_users; }; fi
[ -e $ROOT/oops-$1 ] && echo "Internal error: Oops" >> $ROOT/dmesg; [ -e $ROOT/warn-$1 ] && echo "WARNING: CPU: 1" >> $ROOT/dmesg
[ -e $ROOT/unsup-$1-$3 ] && { echo "ta_loaded=no route=$1"; echo result=UNSUPPORTED; exit 3; }
[ -e $ROOT/bare3-$1-$3 ] && exit 3; [ -e $ROOT/crash-$1-$3 ] && kill -SEGV $$
[ -e $ROOT/hang-$1-$3 ] && exec sleep 60
[ -e $ROOT/fail-$1-$3 ] && { echo 'TA fpctzapp64: 192 bytes, load: 0/12, name ""'; echo "ta_loaded=no route=$1"; echo result=FAIL; exit 1; }
echo "ta_loaded=fpctzapp64 route=$1"; echo 'build_info={"mock"}'; [ "$3" = sensor-info ] && echo "sensor-init=0 hex=00000000"; echo result=OK'''


@unittest.skipUnless(BB and SH, "needs busybox and dash")
class Phone(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.r = r = Path(t.name)
        for d in ("run", "dev", "proc", "etc", "bin", "mnt/fw/image", "sys/module/firmware_class/parameters", "sys/class/power_supply/qcom-battmgr-bat"): (r / d).mkdir(parents=True)
        w = lambda p, s: ((r / p).parent.mkdir(parents=True, exist_ok=True), (r / p).write_text(str(s) + "\n"))
        self.w = w
        w("dmesg", CMD + "oneli-up: manual mode"); w("proc/modules", "msm 1"); w("proc/mounts", "/dev/sda1 /mnt/fw ext4 ro,relatime 0 0")
        w("sys/module/firmware_class/parameters/path", "/mnt/fw/image"); w("sys/class/power_supply/qcom-battmgr-bat/temp", 330); w("sys/class/power_supply/qcom-battmgr-bat/status", "Charging")
        for i, (n, st, u, v) in enumerate((("oneli-bobc-from-variable-bplus", "enabled", 5, 3320000), ("oneli-l9c-fingerprint", "unknown", 0, 3304000))):
            for k, x in (("name", n), ("state", st), ("num_users", u), ("microvolts", v)): w("sys/class/regulator/regulator.%d/%s" % (i, k), x)
        sums = []
        for i in range(9):
            b = b"ta%d" % i; f = "f%d" % i; (r / "mnt/fw/image" / f).write_bytes(b); sums.append("%s  %s" % (hashlib.sha256(b).hexdigest(), f))
        w("etc/fpctzapp64.sha256", "\n".join(sums))
        for n, s in dict(TOOLS).items(): p = r / "bin" / n; p.write_text("#!%s\n" % SH + s); p.chmod(0o755)
        (r / "bin/oneli-fp-probe").write_text(PROBE); (r / "bin/oneli-fp-probe").chmod(0o755)
        for a in ("sed", "grep", "cat", "sleep", "sha256sum", "tail", "kill", "rm", "touch", "mkdir", "awk", "sort", "uniq", "head", "cut"): (r / "bin" / a).symlink_to(BB)
        s = (R / "fp-run").read_text().replace("/bin/oneli-fp-probe", str(r / "bin/oneli-fp-probe")).replace("$S/run/fp-otp.bin", "/dev/null")
        (r / "fp-run").write_text(s)

    def go(self, *flags, **env):
        for f in flags: self.w(f, "on")
        e = {"ROOT": str(self.r), "PATH": str(self.r / "bin"), "PAUSE": "0", "LIMIT": "2"} | env
        p = subprocess.run([SH, "fp-run"], cwd=self.r, env=e, capture_output=True, text=True, timeout=60)
        log = p.stdout + "R ended %d\n" % p.returncode; (self.r / "log").write_text(log)
        self.rep = subprocess.run([SH, str(R / "fp-report"), "log", "dmesg"], cwd=self.r, env=e, capture_output=True, text=True).stdout
        c = self.r / "calls"; self.calls = c.read_text().split("\n")[:-1] if c.exists() else []
        self.assertEqual(p.stderr.replace("Terminated", "").strip(), "", p.stderr); return log

    def test_pass_first_route(self):
        self.go(); self.assertIn("RESULT: PASS", self.rep); self.assertIn("route qcomtee", self.rep); self.assertIn("l9c_on enabled 1 3304000", self.rep)
        self.assertEqual(self.calls, ["modprobe qcomtee", "probe qcomtee build-info", "modprobe fpc1264_tee", "probe qcomtee sensor-info", "rmmod fpc1264_tee", "rmmod qcomtee"])

    def test_second_route(self):
        for name, flags, calls in (("unsupported request", ["unsup-qcomtee-build-info"], ["probe qcomtee build-info"]), ("no interface", ["no-interface"], [])):
            with self.subTest(name):
                self.setUp(); self.go(*flags); self.assertIn("route qseecom", self.rep); self.assertIn("RESULT: PASS", self.rep)
                self.assertEqual(self.calls[:4 + len(calls)], ["modprobe qcomtee"] + calls + ["rmmod qcomtee", "modprobe qseecomtee", "probe qseecom build-info"])

    def test_no_second_route(self):
        U = "unsup-qcomtee-build-info"
        for name, flags, want in (("failure", ["fail-qcomtee-build-info"], "app_qcomtee failed"), ("crash", ["crash-qcomtee-build-info"], "app_qcomtee crashed"), ("hang", ["hang-qcomtee-build-info"], "app_qcomtee hung"),
                                  ("exit 3 without its line", ["bare3-qcomtee-build-info"], "app_qcomtee failed"), ("no node", ["no-node"], "no_node"), ("module missing", ["no-qcomtee"], "not_loaded"),
                                  ("fault", [U, "oops-qcomtee"], "kernel_fault"), ("warning", [U, "warn-qcomtee"], "new_kernel_warning"), ("unload fails", [U, "no-rmmod"], "unload_failed"), ("still loaded", [U, "false-rmmod"], "still_there")):
            with self.subTest(name):
                self.setUp(); self.assertIn(want, self.go(*flags)); self.assertNotIn("modprobe qseecomtee", self.calls); self.assertNotIn("modprobe fpc1264_tee", self.calls); self.assertIn("RESULT: STOPPED", self.rep)
                if name == "failure": self.assertIn("load: 0/12", self.rep)

    def test_gate_before_power(self):
        # The change comes while the sensor driver loads, after the last check of the step before.
        for name, line, want in (("heat", "echo 425 > $ROOT/sys/class/power_supply/qcom-battmgr-bat/temp", "battery_425"), ("BOB", "echo 3416000 > $ROOT/sys/class/regulator/regulator.0/microvolts", "gate bob"),
                                 ("fault", "echo 'SError Interrupt' >> $ROOT/dmesg", "kernel_fault"), ("camera", "echo 'qcom_camss 1' >> $ROOT/proc/modules", "gate camera")):
            with self.subTest(name):
                self.setUp(); m = self.r / "bin/modprobe"; m.write_text(m.read_text() + "\n[ $1 != fpc1264_tee ] || " + line + "\n")
                self.assertIn(want, self.go()); self.assertIn("modprobe fpc1264_tee", self.calls); self.assertFalse([c for c in self.calls if "sensor-info" in c]); self.assertNotIn("RESULT: PASS", self.rep)

    def test_old_warning_is_not_ours(self):
        self.w("dmesg", "WARNING: CPU: 0 at boot\noneli-up: manual mode"); self.go(); self.assertIn("RESULT: PASS", self.rep)

    def test_one_sensor_try_only(self):
        self.go("fail-qcomtee-sensor-info"); self.assertIn("PARTIAL", self.rep); self.assertEqual(sum("sensor-info" in c for c in self.calls), 1)

    def test_never_powered(self):
        for name, flags, want in (("hash", ["mnt/fw/image/f3"], "STOPPED at: firmware"), ("both routes refused", ["unsup-qcomtee-build-info", "fail-qseecom-build-info"], "STOPPED at: app_qseecom"),
                                  ("hang", ["hang-qcomtee-build-info"], "STOPPED at: app_qcomtee"), ("early", ["early"], "PARTIAL"), ("no driver", ["no-fpc1264_tee"], "PARTIAL")):
            with self.subTest(name):
                self.setUp(); self.go(*flags); self.assertIn(want, self.rep); self.assertFalse([c for c in self.calls if "sensor-info" in c]); self.assertNotIn("RESULT: PASS", self.rep)
                if name == "hang": self.assertNotIn("modprobe qseecomtee", self.calls)

    def test_safety(self):
        B, L = "sys/class/regulator/regulator.0/", "sys/class/regulator/regulator.1/"
        for name, p, v, want in (("warm", "sys/class/power_supply/qcom-battmgr-bat/temp", 420, "battery_420"), ("no reading", "sys/class/power_supply/qcom-battmgr-bat/temp", "", "no_battery"),
                                 ("BOB", B + "microvolts", 3416000, "bob_not"), ("L9C used", L + "num_users", 1, "l9c_in_use"), ("camera", "proc/modules", "qcom_camss 1", "module_already"),
                                 ("fault", "dmesg", "oneli-up: manual mode\nSError Interrupt", "kernel_fault"), ("stall", "dmesg", "oneli-up: manual mode\nrcu: INFO: rcu_preempt detected stalls on CPUs/tasks:", "fault_line rcu: INFO"),
                                 ("self stall", "dmesg", "oneli-up: manual mode\nrcu: INFO: rcu_sched self-detected stall on CPU", "kernel_fault"), ("writable", "proc/mounts", "/dev/sda1 /mnt/fw ext4 rw 0 0", "not_read_only")):
            with self.subTest(name): self.setUp(); self.w(p, v); self.assertIn(want, self.go()); self.assertEqual(self.calls, []); self.assertIn("STOPPED at: " + ("firmware" if name == "writable" else "safety"), self.rep)

    def test_supply_stays_on_is_no_pass(self):
        self.go("stuck-l9c"); self.assertIn("l9c_after enabled", self.rep); self.assertNotIn("RESULT: PASS", self.rep)


class Ramdisk(unittest.TestCase):
    def test_check(self):
        import importlib.machinery, importlib.util
        l = importlib.machinery.SourceFileLoader("cr", str(R / "check-ramdisk")); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("cr", l)); l.exec_module(m)
        K, f = "kernel/drivers/", lambda d=b"": (1, 0, 0, d)
        mods = [K + "tee/qcomtee/qcomtee.ko", K + "tee/qseecom/qseecomtee.ko", K + "misc/fpc1264_tee.ko"]; boot = [K + "power/qcom_battmgr.ko", K + "ufs/host/ufs-qcom.ko"]
        root = "lib/modules/r/"; dirs = lambda ms: {x.rsplit("/", i)[0]: f() for x in (root + k for k in ms) for i in range(1, x.count("/") - 2)}
        a = {"init": f(b"i"), "etc/rc.local": f(b"rc")} | {root + b: f() for b in boot} | dirs(boot)
        b = a | {"etc/rc.local": f(b"fp"), "etc/rc.local.base": f(b"rc"), "bin/fp-run": f(), "bin/fp-report": f(), "bin/oneli-fp-probe": f(), "etc/fpctzapp64.sha256": f()} | {root + x: f() for x in mods} | dirs(mods)
        dep = {x: "" for x in mods + boot}
        m.check(a, b, mods, "r", dep)
        for n, x, d in (("firmware", b | {"lib/firmware/x": f()}, dep), ("init", b | {"init": f(b"z")}, dep), ("dependency", b, dep | {mods[0]: " kernel/lib/x.ko"}), ("no UFS", b, {k: v for k, v in dep.items() if "ufs" not in k})):
            with self.subTest(n), self.assertRaises(SystemExit): m.check(a, x, mods, "r", d)


if __name__ == "__main__":
    unittest.main()
