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
case $1 in qcomtee) touch $ROOT/dev/tee0;; qseecomtee) touch $ROOT/dev/tee1 $ROOT/dev/teepriv0;; fpc1264_tee) touch $ROOT/dev/fpc1020;; esac; exit 0''',
    "dmesg": "cat $ROOT/dmesg", "uname": "echo 7.3.0-test",
}
ENROL = '''#!/bin/dash
echo "enrol-tool $2" >> $ROOT/calls; [ -e $ROOT/oops-$2 ] && echo "Internal error: Oops" >> $ROOT/dmesg
[ -e $ROOT/crash-$2 ] && kill -SEGV $$; [ -e $ROOT/fail-$2 ] && { echo "S $2 FAILED"; exit 1; }
[ $2 = check ] && [ ! -e $ROOT/noanswer ] && (sleep 1; echo ${ANSWER:-WRITE} > $ROOT/run/fp-answer) &
echo "engine: keymaster version: interface 4.1"; exit 0'''
RPMB = '''#!/bin/dash
echo "rpmb $1" >> $ROOT/calls
case $1 in --check-read-transport) [ -e $ROOT/attention ] && { rm $ROOT/attention; echo "sense_key=6 asc=0x29"; exit 1; }; [ -e $ROOT/noread ] && { echo "event=rpmb_metadata_error errno=19"; exit 1; }; echo "event=rpmb_read_transport_check transport=0 response_type=0x200 device_result=0 nonce_matches=1"; exit 0;; esac
[ -e $ROOT/noserve ] && { echo "listener refused"; exit 1; }
echo event=liuqin_rpmb_listeners_ready; [ $1 = --serve-authenticated ] && echo "event=rpmb_dispatch command=259 count=1 reply=0"; trap "exit 0" TERM; while :; do sleep 0.1; done'''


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
        (r / "bin/enrol").write_text(ENROL); (r / "bin/enrol").chmod(0o755); (r / "bin/rpmb").write_text(RPMB); (r / "bin/rpmb").chmod(0o755)
        for a in ("sed", "grep", "cat", "sleep", "sha256sum", "tail", "touch", "awk", "sort", "uniq", "head", "cut", "rm", "ls", "mkdir"): (r / "bin" / a).symlink_to(BB)

    def go(self, *flags, **env):
        for f in flags: self.w(f, "on")
        e = {"ROOT": str(self.r), "PATH": str(self.r / "bin"), "PAUSE": "0", "ENROL": str(self.r / "bin/enrol"), "RPMB": str(self.r / "bin/rpmb"), "WAIT": "3"} | env
        p = subprocess.run([SH, str(R / "fp-run")], cwd=self.r, env=e, capture_output=True, text=True, timeout=60)
        self.log = p.stdout + "R ended %d\n" % p.returncode; (self.r / "log").write_text(self.log)
        self.rep = subprocess.run([SH, str(R / "fp-report"), "log", "dmesg"], cwd=self.r, env=e, capture_output=True, text=True).stdout
        self.calls = (self.r / "calls").read_text().split("\n")[:-1] if (self.r / "calls").exists() else []
        self.assertEqual(p.stderr.replace("Segmentation fault", "").replace("Terminated", "").strip(), "", p.stderr)

    def test_pass_twice_without_restart(self):
        for _ in range(2):
            self.go(); self.assertIn("RESULT: PASS", self.rep, self.log); self.assertIn("storage_writes 1, failed 0", self.rep)
        self.assertEqual(self.calls[3:8], ["rpmb --check-read-transport", "rpmb --serve-read-only", "enrol-tool check", "rpmb --serve-authenticated", "enrol-tool enrol"])

    def test_saved_finger_needs_no_write(self):
        self.w("run/fp-state/templates.db", "x"); self.w("run/fp-state/gatekeeper.handle", "x"); self.go(); self.assertIn("RESULT: PASS, the saved finger", self.rep, self.log)
        self.assertEqual(self.calls[-2:], ["rpmb --serve-read-only", "enrol-tool match"]); self.assertNotIn("rpmb --serve-authenticated", self.calls); self.assertNotIn("waiting_for_write", self.log)

    def test_save_again(self):
        self.w("run/fp-state/templates.db", "x"); self.w("run/fp-state/gatekeeper.handle", "x"); self.w("run/fp-mode", "save"); self.go(); self.assertIn("RESULT: PASS, finger saved again", self.rep, self.log)
        self.assertEqual(self.calls[-2:], ["rpmb --serve-authenticated", "enrol-tool save"]); self.assertIn("identity exists", self.log)
        self.setUp(); self.w("run/fp-state/gatekeeper.handle", "x"); self.w("run/fp-mode", "save"); self.go(ANSWER="no"); self.assertNotIn("enrol-tool save", self.calls)

    def test_no_write_without_yes(self):
        for name, flags, env, want in (("no", [], {"ANSWER": "no"}, "write not_allowed"), ("silence", ["noanswer"], {}, "write not_allowed"), ("check", ["fail-check"], {}, "check failed 1"), ("crash", ["crash-check"], {}, "check failed 139"),
                                       ("fault", ["oops-check"], {}, "fault_line Internal"), ("storage", ["noread"], {}, "storage failed"), ("service", ["noserve"], {}, "storage_service failed"), ("driver", ["no-qseecomtee"], {}, "drivers failed")):
            with self.subTest(name):
                self.setUp(); self.go(*flags, **env); self.assertIn(want, self.rep); self.assertIn("RESULT: not passed", self.rep); self.assertNotIn("rpmb --serve-authenticated", self.calls); self.assertNotIn("enrol-tool enrol", self.calls)

    def test_first_read_wants_attention(self):
        self.go("attention"); self.assertIn("storage ok", self.rep); self.assertIn("RESULT: PASS", self.rep)

    def test_enrol_fails(self):
        self.go("fail-enrol"); self.assertIn("not passed: enrol", self.rep)


class Ramdisk(unittest.TestCase):
    def test_check(self):
        import importlib.machinery, importlib.util
        l = importlib.machinery.SourceFileLoader("cr", str(R / "check-ramdisk")); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("cr", l)); l.exec_module(m)
        K, f = "kernel/drivers/", lambda d=b"": (1, 0, 0, d)
        mods = [K + "tee/qcomtee/qcomtee.ko", K + "misc/fpc1264_tee.ko", K + "tee/qseecom/qseecomtee.ko"]; boot = [K + "power/qcom_battmgr.ko", K + "ufs/host/ufs-qcom.ko"]
        root = "lib/modules/r/"; dirs = lambda ms: {x.rsplit("/", i)[0]: f() for x in (root + k for k in ms) for i in range(1, x.count("/") - 2)}
        a = {"init": f(b"i"), "etc/rc.local": f(b"rc")} | {root + b: f() for b in boot} | dirs(boot)
        b = a | {"etc/rc.local": f(b"fp"), "etc/rc.local.base": f(b"rc"), "bin/fp-run": f(), "bin/fp-report": f(), "bin/oneli-fp-enrol": f(), "bin/oneli-rpmb": f(), "etc/fpctzapp64.sha256": f()} | {root + x: f() for x in mods} | dirs(mods)
        dep = {x: "" for x in mods + boot}
        m.check(a, b, mods, "r", dep)
        for n, x, d in (("firmware", b | {"lib/firmware/x": f()}, dep), ("init", b | {"init": f(b"z")}, dep), ("dependency", b, dep | {mods[0]: " kernel/lib/x.ko"}), ("no UFS", b, {k: v for k, v in dep.items() if "ufs" not in k})):
            with self.subTest(n), self.assertRaises(SystemExit): m.check(a, x, mods, "r", d)


if __name__ == "__main__":
    unittest.main()
