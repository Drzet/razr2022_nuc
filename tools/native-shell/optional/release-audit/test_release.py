#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline tests with synthetic files. Runs the real installer and oneli-up text
against a scratch root. No phone, no firmware, no network."""
import gzip
import hashlib
import io
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHELL = HERE.parent.parent
CHECK = HERE / "check-release.py"
REL = "7.3.0-rc6-oneli-a1-g6ae444199945-dirty"
GOOD_CFG = """CONFIG_ARM64_ONELI_FDT_TEST=y
# CONFIG_BOOT_CONFIG is not set
CONFIG_WIREGUARD=m
CONFIG_IP_ADVANCED_ROUTER=y
CONFIG_IP_MULTIPLE_TABLES=y
CONFIG_IPV6_MULTIPLE_TABLES=y
CONFIG_ATH11K_PCI=m
CONFIG_USB_CONFIGFS_NCM=y
"""


def run(*a, **k):
    p = subprocess.run([str(x) for x in a], capture_output=True, text=True, **k)
    return p.returncode, p.stdout + p.stderr


def ko(rel, tag):
    return b"\x7fELF" + bytes(14) + b"\xb7\x00" + b"\0vermagic=" + rel.encode() + b" SMP\0" + tag.encode()


class Build:
    """A small but structurally real image and module archive."""

    def __init__(self, d, name, rel=REL, tag="v1", release=True):
        self.d, self.name, self.rel = Path(d), name, rel
        self.mods = {"kernel/a/ufs-x.ko": ko(rel, tag + "a"), "kernel/a/dep_x.ko": ko(rel, tag + "b"),
                     "kernel/B/extra.ko": ko(rel, tag + "c")}
        self.dep = "kernel/a/ufs-x.ko: kernel/a/dep_x.ko\nkernel/a/dep_x.ko:\nkernel/B/extra.ko:\n"
        self.cfg, self.cmdline = GOOD_CFG, None
        self.fw = {"qcom/gmu.bin": b"gmu"}
        self.files = {"init": b"static init", "lib/modules/usb_f_acm.ko": ko(rel, "acm"), "bin/dropbearmulti": b"db"}
        if release:
            self.files["etc/oneli-release"] = b""
        else:
            self.files["init"] = b"oneli native Linux RAM shell. Root. /dev/ttyGS0"
        for n, s in {"etc/rc.local": "rc.local", "etc/profile": "profile"}.items():
            self.files[n] = (SHELL / s).read_bytes()
        for s in ("oneli-up", "oneli-charger", "dongle-test", "dp-up", "dp-watch", "dp-role-watch",
                  "deb-enter", "bt-up", "sway-up", "wifi-up"):
            self.files["bin/" + s] = (SHELL / s).read_bytes()
        self.boot = ["kernel/a/ufs-x.ko", "kernel/a/dep_x.ko"]
        self.stamp = None
        self.boot_override = {}

    def write(self):
        d = self.d / self.name
        root = d / "root/lib/modules" / self.rel
        for n, b in self.mods.items():
            (root / n).parent.mkdir(parents=True, exist_ok=True)
            (root / n).write_bytes(b)
        (root / "modules.dep").write_text(self.dep)
        # The exact stamp command from build-lynx.sh.
        line = re.search(r"\(cd modroot/lib/modules/\$REL && (find .*?)\) \| md5sum", (SHELL / "build-lynx.sh").read_text())[1]
        stamp = self.stamp or run("bash", "-c", f"({line}) | md5sum | cut -d' ' -f1", cwd=root)[1].strip()
        self.tar = d / f"modules-{self.rel}.tar"
        with tarfile.open(self.tar, "w") as t:
            t.add(d / "root/lib", "lib")
        (d / f"modules-{self.rel}.id").write_text(stamp + "\n")
        f = dict(self.files)
        f["etc/oneli-modules.md5"] = stamp.encode() + b"\n"
        for n in self.boot:
            f[f"lib/modules/{self.rel}/{n}"] = self.boot_override.get(n, self.mods[n])
        for n, b in self.fw.items():
            f["lib/firmware/" + n] = b
        out = io.BytesIO()
        for n, b in [*f.items(), ("TRAILER!!!", b"")]:
            h = [0, stat.S_IFREG | 0o644, 0, 0, 1, 0, len(b), 0, 0, 0, 0, len(n) + 1, 0]
            out.write(b"070701" + b"".join(b"%08X" % v for v in h) + n.encode() + b"\0")
            out.write(bytes(-out.tell() % 4) + b)
            out.write(bytes(-out.tell() % 4))
        (d / "rd.lz4").write_bytes(subprocess.run(["lz4", "-l", "-9", "-c"], input=out.getvalue(), capture_output=True, check=True).stdout)
        k = bytearray(4096)
        k[56:60] = b"ARMd"
        (d / "Image").write_bytes(bytes(k) + b"Linux version " + self.rel.encode() + b" (ci)\0IKCFG_ST" + gzip.compress(self.cfg.encode()) + b"IKCFG_ED")
        self.img = d / "o.img"
        run(sys.executable, SHELL / "pack-v4.py", d / "Image", d / "rd.lz4", self.img, *([self.cmdline] if self.cmdline else []))
        self.list = d / "fw.list"
        self.list.write_text(f"{hashlib.sha256(b'gmu').hexdigest()} qcom/gmu.bin LICENSE.qcom\n")
        return self

    def check(self, *more):
        return run(sys.executable, CHECK, "image", self.img, self.tar, "--firmware", self.list, *more)


class Scratch(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)

    def tearDown(self):
        self.t.cleanup()


class Image(Scratch):
    def fails(self, text, change, *more, release=True):
        b = Build(self.d, "x", release=release)
        change(b)
        rc, out = b.write().check(*more)
        self.assertEqual(rc, 1, out)
        self.assertRegex(out, "FAIL  .*" + text)

    def test_good_release(self):
        rc, out = Build(self.d, "x").write().check("--manifest", self.d / "m.json")
        self.assertEqual(rc, 0, out)
        self.assertIn('"profile": "release"', (self.d / "m.json").read_text())

    def test_good_lab_is_not_a_release(self):
        b = Build(self.d, "x", release=False).write()
        self.assertEqual(b.check("--profile", "lab")[0], 0)
        rc, out = b.check()
        self.assertEqual(rc, 1)
        self.assertIn("serial root shell", out)
        self.assertIn("marker missing", out)

    def test_rescue_command_line_only_in_lab(self):
        b = Build(self.d, "x", release=False)
        b.cmdline = "oneli.shell"
        self.assertEqual(b.write().check("--profile", "lab")[0], 0)

    def test_faults(self):
        cases = {
            "command line": lambda b: setattr(b, "cmdline", "oneli.shell"),
            "does not match the archive": lambda b: setattr(b, "stamp", "0" * 32),
            "boot modules differ": lambda b: b.boot_override.update({"kernel/a/ufs-x.ko": ko(REL, "other")}),
            "lacks dependencies": lambda b: b.boot.pop(),
            "foreign modules": lambda b: b.mods.update({"kernel/B/extra.ko": ko("7.0.0", "c")}),
            "stale modules": lambda b: b.files.update({"lib/modules/usb_f_acm.ko": ko("7.0.0", "acm")}),
            "ramdisk scripts": lambda b: b.files.update({"bin/oneli-up": b"#!/bin/sh\n"}),
            "IP_MULTIPLE_TABLES": lambda b: setattr(b, "cfg", GOOD_CFG.replace("CONFIG_IP_MULTIPLE_TABLES=y\n", "")),
            "CONFIG_BOOT_CONFIG": lambda b: setattr(b, "cfg", GOOD_CFG + "CONFIG_BOOT_CONFIG=y\n"),
            "per-device file": lambda b: b.fw.update({"ath11k/WCN6855/hw2.1/regdb.bin": b"x"}),
            "no licence record": lambda b: b.fw.update({"qca/new.tlv": b"x"}),
            "not the pinned version": lambda b: b.fw.update({"qcom/gmu.bin": b"other"}),
            "missing from the ramdisk": lambda b: b.fw.clear(),
        }
        for text, change in cases.items():
            with self.subTest(text):
                shutil.rmtree(self.d / "x", ignore_errors=True)
                self.fails(text, change)

    def test_other_init_is_noticed(self):
        (self.d / "init").write_bytes(b"other")
        self.fails("another build", lambda b: None, "--init", self.d / "init")


class Pair(Scratch):
    def pair(self, a, b):
        return run(sys.executable, CHECK, "pair", a.img, a.tar, b.img, b.tar)

    def test_same_release_name_loses_the_way_back(self):
        rc, out = self.pair(Build(self.d, "a").write(), Build(self.d, "b", tag="v2").write())
        self.assertEqual(rc, 0, out)
        self.assertIn("NOTE  both builds are named", out)

    def test_distinct_release_name_keeps_both(self):
        rc, out = self.pair(Build(self.d, "a").write(), Build(self.d, "b", rel=REL.replace("a1", "a2")).write())
        self.assertIn("both module sets can stay", out)

    def test_mixed_pair(self):
        a, b = Build(self.d, "a").write(), Build(self.d, "b", tag="v2").write()
        self.assertEqual(run(sys.executable, CHECK, "pair", a.img, b.tar, b.img, b.tar)[0], 1)

    def test_oneli_up_really_deletes_the_other_set(self):
        """Run oneli-up's own module block for a wrong-stamp start."""
        text = (SHELL / "oneli-up").read_text()
        block = text[text.index("  B=$(cat /etc/oneli-modules.md5"):text.index("  mkdir -p /debian/lib/firmware")]
        for rel, survives in ((REL, False), (REL.replace("a1", "a2"), True)):
            with self.subTest(rel):
                root = self.d / rel
                full, boot = root / "debian/lib/modules" / REL, root / "lib/modules" / rel
                full.mkdir(parents=True); boot.mkdir(parents=True); (root / "etc").mkdir()
                (full / "wifi.ko").write_text("full set"); (full / ".oneli-build").write_text("old\n")
                (boot / "ufs.ko").write_text("boot subset")
                (root / "etc/oneli-modules.md5").write_text("new\n")
                script = "log() { :; }\nR=" + rel + "\n" + re.sub(r"(?<![\w.])/(etc|lib|debian)\b", rf"{root}/\1", block)
                self.assertEqual(run("sh", "-c", script)[0], 0)
                self.assertEqual((full / "wifi.ko").exists(), survives)


class Rootfs(Scratch):
    BASE = {"etc/shadow": "root:*:1::::::\n", "etc/passwd": "root:x:0:0::/root:/bin/sh\n",
            "etc/ssh/sshd_config.d/oneli.conf": "PasswordAuthentication no\n", "etc/machine-id": "uninitialized\n",
            "usr/lib/systemd/systemd": "x", "root/.ssh/authorized_keys": ""}

    def check(self, **extra):
        files = {**self.BASE, **{k: v for k, v in extra.get("files", {}).items()}}
        p = self.d / "r.tar"
        with tarfile.open(p, "w") as t:
            link = tarfile.TarInfo("./lib"); link.type, link.linkname = tarfile.SYMTYPE, "usr/lib"
            t.addfile(link)
            for n, v in files.items():
                i = tarfile.TarInfo("./" + n); i.size = len(v.encode())
                t.addfile(i, io.BytesIO(v.encode()))
        return run(sys.executable, CHECK, "rootfs", p)

    def test_clean(self):
        rc, out = self.check()
        self.assertEqual(rc, 0, out)

    def test_leaks(self):
        for n, v in {"etc/ssh/ssh_host_ed25519_key": "k", "etc/machine-id": "0123\n", "root/.ssh/authorized_keys": "k",
                     "etc/NetworkManager/system-connections/home.nmconnection": "k", "var/lib/bluetooth/x": "k",
                     "root/.bash_history": "k", "etc/shadow": "root::1::::::\n", "etc/oneli/handoff-delay": "30",
                     "etc/passwd": "someone:x:1000:1000::/home/s:/bin/sh\n", "etc/ssh/sshd_config.d/oneli.conf": "",
                     "etc/oneli/wifi-b/ath11k/WCN6855/hw2.1/board.bin": "k", "lib/modules/x": "k"}.items():
            with self.subTest(n):
                self.assertEqual(self.check(files={n: v})[0], 1)


class WifiB(Scratch):
    """Run deb-wifi-b itself, as it is and with the proposed change."""

    def setUp(self):
        super().setUp()
        self.r = self.d / "r"
        for p in ("etc/modprobe.d", "etc/systemd/system", "mnt/fw/image", "lib/firmware/ath11k/WCN6855/hw2.1", "nfa"):
            (self.r / p).mkdir(parents=True)
        for n in ("vpu20_4v.mbn", "adsp.mdt", "a730_sqe.fw"):
            (self.r / "mnt/fw/image" / n).write_text(n)
        for n in ("amss.bin", "m3.bin", "board.bin", "regdb.bin"):
            (self.r / "nfa" / n).write_text(n)
        self.sys = self.r / "lib/firmware/ath11k/WCN6855/hw2.1/board-2.bin"
        self.sys.write_text("bundle 1")
        bindir = self.d / "bin"; bindir.mkdir()
        (bindir / "systemctl").write_text(f'#!/bin/sh\n[ "$1" = enable ] || exit 0\nmkdir -p {self.r}/etc/systemd/system/multi-user.target.wants\n'
                                          f'ln -sf ../oneli-wifi-b.service {self.r}/etc/systemd/system/multi-user.target.wants/oneli-wifi-b.service\n')
        (bindir / "systemctl").chmod(0o755)
        self.env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}"}

    def install(self, patched, **env):
        w = self.d / "w"; shutil.rmtree(w, ignore_errors=True)
        (w / "tools/native-shell").mkdir(parents=True)
        p = w / "tools/native-shell/deb-wifi-b"
        shutil.copy(SHELL / "deb-wifi-b", p)
        if patched and "REMOVE=1" not in p.read_text():
            rc, out = run("patch", "-p1", "-i", HERE / "integration/deb-wifi-b-safe-install.patch", cwd=w)
            self.assertEqual(rc, 0, out)
        text, unit = p.read_text().split("<<'EOF'\n")
        body = re.sub(r"(?<![\w.}])/(etc|lib|mnt)/", rf"{self.r}/\1/", text)
        tail = unit.split("\nEOF\n", 1)
        tail[1] = re.sub(r"(?<![\w.}])/(etc)/", rf"{self.r}/\1/", tail[1])
        p.write_text(body + "<<'EOF'\n" + tail[0] + "\nEOF\n" + tail[1])
        e = {**self.env, "FORCE": "1", "NFA": str(self.r / "nfa"), "BOARD": str(self.r / "nfa/board.bin"),
             "REGDB": str(self.r / "nfa/regdb.bin"), **env}
        # The script needs scratch paths in its links, the checker the phone's.
        self.relink("/mnt", f"{self.r}/mnt")
        rc, out = run("sh", p, env=e)
        self.relink(f"{self.r}/mnt", "/mnt")
        return rc, out

    def relink(self, old, new):
        for link in (self.r / "etc/oneli/wifi-b").glob("*"):
            if link.is_symlink() and os.readlink(link).startswith(old):
                to = new + os.readlink(link)[len(old):]
                link.unlink(); link.symlink_to(to)

    def check(self):
        rc, out = run(sys.executable, HERE / "wifi-b-check", self.r)
        # Synthetic firmware cannot carry the qualified hashes.
        return [l for l in out.splitlines() if l.startswith("FAIL ") and "qualified build" not in l], out

    def test_install_and_firmware_users(self):
        for patched in (False, True):
            with self.subTest(patched=patched):
                rc, out = self.install(patched)
                self.assertEqual(rc, 0, out)
                bad, out = self.check()
                self.assertEqual(bad, [], out)
                self.assertIn("video decoder: vpu20_4v.mbn", out)

    def test_firmware_upgrade_keeps_wifi_off(self):
        self.install(False)
        self.sys.write_text("bundle 2 from a package upgrade")
        self.assertTrue(any("differs from backup" in l for l in self.check()[0]))

    def test_new_stock_file_unlinked(self):
        self.install(False)
        (self.r / "mnt/fw/image/new.mbn").write_text("x")
        self.assertTrue(any("1 stock files are not linked" in l for l in self.check()[0]))

    def test_install_without_stock_mount(self):
        moved = self.r / "mnt/fw/away"
        (self.r / "mnt/fw/image").rename(moved)
        rc, _ = self.install(False)
        self.assertEqual(rc, 0, "the current script is expected to report success")
        moved.rename(self.r / "mnt/fw/image")
        self.assertTrue(any("stock files are not linked" in l for l in self.check()[0]))
        shutil.rmtree(self.r / "etc/oneli"); moved_unit = self.r / "etc/systemd/system/oneli-wifi-b.service"; moved_unit.unlink()
        (self.r / "mnt/fw/image").rename(moved)
        rc, out = self.install(True)
        self.assertEqual(rc, 1); self.assertIn("nothing changed", out)
        self.assertFalse(moved_unit.exists())

    def test_previous_setup_comes_back(self):
        u = self.r / "etc/systemd/system/oneli-wifi-b.service"
        u.write_text("tested unit"); (Path(str(u) + ".d")).mkdir(); (Path(str(u) + ".d") / "10-dock.conf").write_text("tested drop-in")
        for _ in range(2):          # a second run must not overwrite the saved original
            self.assertEqual(self.install(True)[0], 0)
        self.assertFalse(Path(str(u) + ".d").exists())
        self.assertEqual(self.install(True, REMOVE="1")[0], 0)
        self.assertEqual(u.read_text(), "tested unit")
        self.assertEqual((Path(str(u) + ".d") / "10-dock.conf").read_text(), "tested drop-in")


if __name__ == "__main__":
    unittest.main()
