#!/usr/bin/env python3
"""Offline checks for bootlog.py and cold-control. Every log here is a SYNTHETIC
FIXTURE made up for these tests. None of it was captured from a phone.
Run: python3 -B tools/native-shell/diag/test_diag.py"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
B1, B2 = "a" * 32, "b" * 32
JR = "/lib/systemd/systemd-journal-remote"

RAM = [(0.5, "SYNTHETIC FIXTURE, not a phone log"), (1.2, "oneli-shell: init started"), (4.0, "oneli-up: debian on sda20 (userdata)"),
       (7.4, "oneli-up: battery 80%"), (8.1, "Bluetooth: hci0: setting up wcn6855"),
       (9.0, "Bluetooth: hci0: QCA setup on UART is completed"), (9.1, "oneli-up: bluetooth ready (900 ms)"),
       (9.2, "oneli-up: dp-up (DP/USB-C/GPU/NIC)")] + [(9.3 + i / 100, f"filler line {i}") for i in range(30)] + \
      [(13.0, "oneli-up: handing over to Debian systemd"), (13.1, "oneli-shell: handing over to Debian systemd")]


def us(t): return int(round(t * 1e6))


def kmsg(rows, cut=False, gap=False):
    out = []
    for i, (t, m) in enumerate(rows):
        n = i + (5 if gap and i > 10 else 0)
        out.append(f"6,{n},{us(t)},-;{m}\n SUBSYSTEM=test\n")
    s = "".join(out)
    return s + "6,999,99" if cut else s


def entry(boot, recv, msg, src=None, wall0=0, ident=None, n=[0]):
    n[0] += 1
    e = {"_BOOT_ID": boot, "__CURSOR": f"c{n[0]}", "__MONOTONIC_TIMESTAMP": str(us(recv)),
         "__REALTIME_TIMESTAMP": str(us(wall0 + recv)), "MESSAGE": msg}
    if src is not None or ident is None:
        e["_TRANSPORT"] = "kernel"; e["SYSLOG_IDENTIFIER"] = "kernel"
        m = isinstance(msg, str) and re.match(r"(oneli-(?:up|shell)): (.*)", msg)   # as journald splits /dev/kmsg writes
        if m: e["SYSLOG_IDENTIFIER"], e["MESSAGE"] = m[1], m[2]
    if ident: e["SYSLOG_IDENTIFIER"], e["_TRANSPORT"] = ident, "journal"
    if src is not None:
        e["_SOURCE_MONOTONIC_TIMESTAMP"] = e["_SOURCE_BOOTTIME_TIMESTAMP"] = str(us(src))
    return e


def boot(b, wall0, second_bt, clean):
    es = [entry(b, 15.0 + i / 1e4, m, t, wall0) for i, (t, m) in enumerate(RAM)]
    es.append(entry(b, 15.1, "systemd 257.9-1 running in system mode (+PAM)", None, wall0, "systemd"))
    es.append(entry(b, 16.0, "qcom-pcie 1c00000.pcie: PCIe Gen.2 x1 link up", 15.9, wall0))
    if second_bt: es.append(entry(b, 17.0, "Bluetooth: hci0: QCA setup on UART is completed", 16.95, wall0))
    if clean: es.append(entry(b, 90.0, "Reached target shutdown.target - System Shutdown.", None, wall0, "systemd"))
    return es


class Parser(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp()
    def tearDown(self): shutil.rmtree(self.d)
    def put(self, name, data):
        p = os.path.join(self.d, name)
        with open(p, "w") as f: f.write(data)
        return p
    def run_(self, *a, rc=0):
        r = subprocess.run([sys.executable, "-B", HERE + "/bootlog.py", *a], capture_output=True, text=True)
        self.assertEqual(r.returncode, rc, r.stdout + r.stderr); return r.stdout + r.stderr
    def j(self, es): return self.put("j.json", "".join(json.dumps(e) + "\n" for e in es))

    def test_replay_is_not_a_repeat(self):
        o = self.run_(self.j(boot(B1, 1000, False, True)))
        self.assertIn("Bluetooth one setup completed at 9.000 s", o)
        self.assertRegex(o, r"9\.000\s+15\.00\d\*.*QCA setup")
        self.assertIn("shutdown recorded", o)

    def test_true_repeat(self):
        o = self.run_(self.j(boot(B1, 1000, True, False)))
        self.assertIn("2 separate setups completed at 9.000, 16.950 s", o)
        self.assertIn("NO SHUTDOWN RECORD", o)

    def test_mixed_boots_and_assignment(self):
        shifted = [(t + 0.0101, m) for t, m in RAM]
        es = boot(B1, 5000, False, True) + boot(B2, 1000, True, False)
        for e in es:
            if e["_BOOT_ID"] == B2 and "_SOURCE_MONOTONIC_TIMESTAMP" in e:
                for f in ("_SOURCE_MONOTONIC_TIMESTAMP", "_SOURCE_BOOTTIME_TIMESTAMP"): e[f] = str(int(e[f]) + 10100)
        p, k = self.j(es[::2] + es[1::2]), self.put("kmsg.3", kmsg(shifted))
        o = self.run_(p, k)
        self.assertIn("2 boot(s)", o)
        self.assertLess(o.index("boot " + B2), o.index("boot " + B1), "ordered by wall time")
        part = o[o.index("boot " + B2):o.index("boot " + B1)]
        self.assertIn(f"kmsg.3, {len(RAM)} lines, {len(RAM)} also in the journal", part)
        self.assertNotIn("kmsg.3", o[o.index("boot " + B1):])
        self.assertIn("handoff in init", self.run_("--compare", "aaaa", "bbbb", p, k))

    def test_missing_source_time(self):
        es = boot(B1, 0, False, False)
        for e in es:
            if "QCA setup" in e["MESSAGE"] or "link up" in e["MESSAGE"]:
                e.pop("_SOURCE_MONOTONIC_TIMESTAMP"); e.pop("_SOURCE_BOOTTIME_TIMESTAMP")
        o = self.run_(self.j(es))
        self.assertIn("2 kernel lines have no source time", o)
        self.assertIn("replay or repeat unknown", o)
        self.assertRegex(o, r"\n\s+-\s+16\.000.*link up")

    def test_loose_truncated_and_gap(self):
        o = self.run_(self.put("kmsg.0", kmsg(RAM[:20], cut=True, gap=True)))
        for s in ("ramdisk:kmsg.0", "no boot ID", "TRUNCATED", "5 records missing", "no handoff line"): self.assertIn(s, o)

    def test_dedupe_garbage_bytes_mask(self):
        es = boot(B1, 0, False, True)
        es.append(entry(B1, 20, list(b"Bluetooth: hci0: addr 12:34:56:78:9a:bc \xff"), 20))
        p = self.put("j.json", "".join(json.dumps(e) + "\n" for e in es + es) + '{"cut')
        o = self.run_(p)
        self.assertIn(f"{len(es)} total", o); self.assertIn("not valid JSON", o)
        self.assertIn("<mac>", o); self.assertNotIn("12:34:56", o)
        self.assertIn("12:34:56", self.run_("--no-redact", p))

    def test_audio_view(self):
        es = boot(B1, 0, False, False) + [
            entry(B1, 18, "PDR: Indication received from msm/adsp/audio_pd, state: 0x1fffffff, trans-id: 1", 17.9),
            entry(B1, 19, "qcom_q6v5_pas 3000000.remoteproc: fatal error received: Servreg ack timedout:msm/adsp/audio_pd", 18.9)]
        o = self.run_("--audio", self.j(es))
        self.assertIn("servreg", o); self.assertIn("ack timedout", o); self.assertNotIn("link up", o)

    @unittest.skipUnless(os.path.exists(JR) and shutil.which("journalctl"), "systemd-journal-remote not installed")
    def test_real_journalctl_format(self):
        """The same fixture written to a real journal file and exported by journalctl."""
        exp = b""
        for e in boot(B1, 1.7e9, True, True):
            e = dict(e); e.pop("__CURSOR")
            exp += b"".join(f"{k}={v}\n".encode() for k, v in e.items()) + b"\n"
        f = os.path.join(self.d, "t.journal")
        subprocess.run([JR, "-o", f, "-"], input=exp, check=True, capture_output=True)
        out = subprocess.run(["journalctl", "--file", f, "-o", "json", "--no-pager", "--output-fields=" + FIELDS],
                             check=True, capture_output=True, text=True).stdout
        o = self.run_(self.put("real.json", out))
        self.assertIn("2 separate setups completed at 9.000, 16.950 s", o)
        self.assertIn("handing over", o); self.assertIn("systemd: systemd 257", o)


FIELDS = "MESSAGE,PRIORITY,SYSLOG_IDENTIFIER,_TRANSPORT,_SOURCE_MONOTONIC_TIMESTAMP,_SOURCE_BOOTTIME_TIMESTAMP"
SHELLS = [s for s in (["dash"], ["busybox", "ash"], ["bash", "--posix"]) if shutil.which(s[0])]


class Control(unittest.TestCase):
    def setUp(self):
        self.r = tempfile.mkdtemp()
        for p in ("etc/oneli", "etc/modprobe.d", "sys/module", "proc/sys/kernel/random", "etc/systemd/system/timers.target.wants",
                  "sys/bus/platform/devices/ade0000.clock-controller", "sys/bus/platform/devices/aaf0000.clock-controller",
                  "sys/bus/platform/devices/1c00000.pcie", "sys/bus/platform/drivers/qcom-rpmhpd/17a00000.rsc:power-controller"):
            os.makedirs(os.path.join(self.r, p))
        self.w("proc/uptime", "5.0 1.0\n"); self.w("proc/sys/kernel/panic", "0\n")
        self.w("etc/modprobe.d/oneli-wifi-b.conf", "blacklist ath11k_pci\n")
        self.w("etc/modprobe.d/oneli-bt-late.conf", "blacklist hci_uart\nblacklist btqca\n")
        self.w("etc/systemd/system/timers.target.wants/oneli-bt-late.timer", "")
        self.w("sys/bus/platform/drivers/qcom-rpmhpd/17a00000.rsc:power-controller/state_synced", "0\n")
    def tearDown(self): shutil.rmtree(self.r)
    def w(self, p, s):
        with open(os.path.join(self.r, p), "w") as f: f.write(s)
    def tree(self):
        return {os.path.relpath(os.path.join(d, f), self.r): open(os.path.join(d, f)).read()
                for d, _, fs in os.walk(self.r) for f in fs}
    def c(self, sh, *a, ok=True):
        # exactly as the owner runs it: script on stdin, nothing installed
        r = subprocess.run([*sh, "-s", *a], stdin=open(HERE + "/cold-control"), env={**os.environ, "ROOT": self.r}, capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, ok, f"{sh} {a}: {r.stdout}{r.stderr}"); return r.stdout + r.stderr

    def test_each_control_round_trips(self):
        for sh in SHELLS:
            for a in (["clocks-off"], ["camcc-off"], ["videocc-off"], ["pcie-off"], ["pause", "30"], ["bt-late"]):
                before = self.tree(); self.c(sh, *a); mid = self.tree()
                self.assertNotEqual(before, mid)
                self.c(sh, "clocks-off", ok=False); self.assertEqual(mid, self.tree(), "second control refused, nothing written")
                self.c(sh, "restore"); self.assertEqual(before, self.tree(), f"{a} not fully removed")

    def test_status_writes_nothing_and_proves(self):
        for sh in SHELLS:
            b = self.tree(); o = self.c(sh, "status"); self.assertEqual(b, self.tree())
            self.assertIn("none, baseline", o); self.assertIn("state_synced: 0", o)
            self.c(sh, "clocks-off"); o = self.c(sh, "status")
            self.assertEqual(o.count("ok: "), 2, o)
            os.makedirs(self.r + "/sys/module/camcc_sm8450"); o = self.c(sh, "status")
            self.assertIn("FAIL: camcc_sm8450 is loaded", o); os.rmdir(self.r + "/sys/module/camcc_sm8450"); self.c(sh, "restore")

    def test_refusals(self):
        for sh in SHELLS:
            for a in (["pause"], ["pause", "x"], ["pause", "0"], ["pause", "500"], ["restore"], ["bogus"]): self.c(sh, *a, ok=False)
            self.w("etc/modprobe.d/oneli-test-fastrpc.conf", "install fastrpc /bin/false\n")
            self.assertIn("not clean", self.c(sh, "clocks-off", ok=False)); os.remove(self.r + "/etc/modprobe.d/oneli-test-fastrpc.conf")
            self.w("etc/oneli/handoff-delay", "30\n"); self.c(sh, "clocks-off", ok=False); os.remove(self.r + "/etc/oneli/handoff-delay")
            os.rename(self.r + "/etc/systemd/system/timers.target.wants/oneli-bt-late.timer", self.r + "/t")
            self.assertIn("not enabled", self.c(sh, "bt-late", ok=False))
            os.rename(self.r + "/t", self.r + "/etc/systemd/system/timers.target.wants/oneli-bt-late.timer")

    @unittest.skipUnless(shutil.which("modprobe") and shutil.which("depmod") and shutil.which("cc"), "kmod or cc not installed")
    def test_real_modprobe_honours_the_rule(self):
        """Alias lookups, as udev does them, must end in /bin/false and never insert."""
        m = self.r + "/lib/modules/9.9/k"; os.makedirs(m)
        tag = 'static const char %s[] __attribute__((section(".modinfo"),used,aligned(1)))="%s";'
        for n in ("camcc", "videocc", "gpucc"):   # empty objects with the real drivers' names and match strings
            c = tag % ("a", f"alias=of:N*T*Cqcom,sm8475-{n}") + tag % ("n", f"name={n}_sm8450") + tag % ("l", "license=GPL")
            subprocess.run(["cc", "-x", "c", "-c", "-o", f"{m}/{n}-sm8450.ko", "-"], input=c.encode(), check=True)
        for f in ("order", "builtin", "builtin.modinfo"): self.w("lib/modules/9.9/modules." + f, "")
        subprocess.run(["depmod", "-b", self.r, "9.9"], check=True)
        def probe(n): return subprocess.run(["modprobe", "-n", "-v", "-d", self.r, "-S", "9.9", "-C", self.r + "/etc/modprobe.d",
                                             f"of:Nclock-controllerT(null)Cqcom,sm8475-{n}"], capture_output=True, text=True).stdout
        self.assertIn("insmod", probe("camcc")); self.c(SHELLS[0], "clocks-off")
        for n in ("camcc", "videocc"): self.assertRegex(probe(n), r"^install /bin/false")
        self.assertIn("insmod", probe("gpucc")); self.c(SHELLS[0], "restore"); self.assertIn("insmod", probe("camcc"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
