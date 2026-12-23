"""Offline tests for the Iris build checks and the video tools. No phone, no
kernel tree, no network. Cases that need gcc, bash or ffmpeg skip without them.

    python3 -m unittest tests.test_oneli_iris
"""
import gzip
import hashlib
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
IRIS = ROOT / "tools/native-shell/iris"
VIDEO = ROOT / "tools/oneli-video"
REL = "7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty"


def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, **kw)


def patch_lines(name, sign="+"):
    text = (VIDEO / name).read_text()
    return "\n".join(l[1:] for l in text.splitlines()
                     if l.startswith(sign) and not l.startswith(sign * 3))


class Tmp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)


class Config(Tmp):
    def image(self, name, **options):
        text = "".join(f"CONFIG_{k}={v}\n" for k, v in options.items())
        path = self.dir / name
        path.write_bytes(b"x" * 64 + b"IKCFG_ST" + gzip.compress(text.encode()) + b"IKCFG_ED")
        return path

    def test_expected_change_only(self):
        a = self.image("a", DEBUG_KERNEL="y", DMABUF_DEBUG="y")
        b = self.image("b", DEBUG_KERNEL="y")
        ok = run(sys.executable, IRIS / "compare-config", a, b, "CONFIG_DMABUF_DEBUG=y:n")
        self.assertEqual(ok.returncode, 0, ok.stderr)

    def test_unexpected_change_stops(self):
        a = self.image("a", DEBUG_KERNEL="y", DMABUF_DEBUG="y")
        b = self.image("b", DMABUF_DEBUG="n")
        r = run(sys.executable, IRIS / "compare-config", a, b, "CONFIG_DMABUF_DEBUG=y:n")
        self.assertNotEqual(r.returncode, 0)

    def test_image_without_settings_stops(self):
        path = self.dir / "none"
        path.write_bytes(b"nothing here")
        self.assertNotEqual(run(sys.executable, IRIS / "compare-config", path, path).returncode, 0)

    def test_build_accepts_an_option_set_to_n(self):
        text = (ROOT / "tools/native-shell/build-lynx.sh").read_text()
        body = re.search(r'  case "\$x" in\n.*?exit 1; \}; done', text, re.S)[0]
        (self.dir / "out").mkdir()
        for config, wanted in (("# CONFIG_DMABUF_DEBUG is not set\n", 0), ("CONFIG_DMABUF_DEBUG=y\n", 1)):
            (self.dir / "out/.config").write_text(config)
            r = run("bash", "-c", f'K="{self.dir}"; for x in CONFIG_DMABUF_DEBUG=n; do\n{body}')
            self.assertEqual(r.returncode, wanted, config)

    def test_iris_options(self):
        r = run("bash", "-c", f'source "{IRIS}/options.sh"; echo "$EXTRA_PATCHES"; echo "$EXTRA_CONFIG"')
        patches, config = r.stdout.splitlines()
        for name in patches.split():
            self.assertTrue((ROOT / "tools/native-shell/patches" / name).is_file(), name)
        self.assertEqual(len(patches.split()), len(list((ROOT / "tools/native-shell/patches/iris").glob("*.patch"))))
        self.assertIn("CONFIG_DMABUF_DEBUG=n", config)
        self.assertIn("CONFIG_DEBUG_KERNEL=y", config)

    def test_default_build_is_untouched(self):
        text = (ROOT / "tools/native-shell/build-combined.sh").read_text()
        self.assertNotIn("iris", text)
        self.assertNotIn("DMABUF", text)


class Archive(Tmp):
    """The module archive check, with a stamp made in any language's order."""

    def setUp(self):
        super().setUp()
        self.mod = self.dir / "lib/modules" / REL
        elf = b"\x7fELF" + b"\0" * 14 + b"\xb7\0" + b"\0" * 20 + b"vermagic=" + REL.encode() + b" SMP\0"
        files = {"kernel/drivers/media/platform/qcom/iris/qcom-iris.ko": elf + b"of:N*T*Cqcom,sm8450-iris\0",
                 "kernel/drivers/clk/qcom/videocc-sm8450.ko": elf + b"Cqcom,sm8475-videocc\0",
                 "kernel/a/hci_uart.ko": b"1", "kernel/a/hci-foo.ko": b"2", "kernel/a/hciuart2.ko": b"3"}
        for name, data in files.items():
            (self.mod / name).parent.mkdir(parents=True, exist_ok=True)
            (self.mod / name).write_bytes(data)
        self.names = sorted(files)
        (self.mod / "modules.dep").write_text("".join(f"{n}:\n" for n in files))
        self.tar = self.dir / f"modules-{REL}.tar"
        with tarfile.open(self.tar, "w") as tar:
            tar.add(self.dir / "lib", "lib")

    def check(self, stamp):
        (self.dir / "oneli-modules.md5").write_text(stamp + "\n")
        self.tar.with_suffix(".id").write_text(stamp + "\n")
        return run(sys.executable, IRIS / "check.py", "--archive", self.tar)

    def stamp(self, lang):
        order = subprocess.run(["sort"], input="".join(f"./{n}\n" for n in self.names), text=True,
                               capture_output=True, env={**os.environ, "LC_ALL": lang}).stdout.split()
        lines = "".join(f"{hashlib.md5((self.mod / n).read_bytes()).hexdigest()}  {n}\n" for n in order)
        return hashlib.md5(lines.encode()).hexdigest()

    @unittest.skipUnless(shutil.which("locale"), "needs locale")
    def test_any_installed_order(self):
        for lang in ["C"] + run("locale", "-a").stdout.split():
            r = self.check(self.stamp(lang))
            self.assertEqual(r.returncode, 0, lang + r.stderr)

    @unittest.skipUnless(shutil.which("locale"), "needs locale")
    def test_wrong_stamp_stops(self):
        self.assertNotEqual(self.check("0" * 32).returncode, 0)


class Driver(Tmp):
    """The two H.264 header faults that broke game streams on the chip."""

    @unittest.skipUnless(shutil.which("gcc"), "needs gcc")
    def test_level_fits_the_picture(self):
        added = patch_lines("0006-h264-level-and-failed-pictures.patch")
        table = re.search(r"static const struct \{ int level.*?\};", added, re.S)[0]
        rest = added[added.index("    int fs = "):added.index("    return 52;")] + "    return 52;\n"
        src = self.dir / "level.c"
        src.write_text("#include <stdio.h>\n#include <stdlib.h>\ntypedef struct { int picture_width_in_mbs_minus1, picture_height_in_mbs_minus1, num_ref_frames; } P;\n"
                       "static int level(P *pic) {\n" + table + "\n" + rest + "}\n"
                       "int main(int c, char **v) { P p = { atoi(v[1]) / 16 - 1, atoi(v[2]) / 16 - 1, atoi(v[3]) }; printf(\"%d\", level(&p)); return 0; }\n")
        built = run("gcc", src, "-o", self.dir / "level")
        self.assertEqual(built.returncode, 0, built.stderr)
        # 1080p with one reference used to be level 2.2, which cannot hold it.
        for w, h, refs, want in ((1920, 1088, 1, 42), (1920, 1088, 4, 42), (1280, 720, 1, 32), (3840, 2160, 4, 52)):
            self.assertEqual(int(run(self.dir / "level", w, h, refs).stdout), want, (w, h, refs))

    def test_four_byte_start_codes(self):
        name = "0008-four-byte-start-codes.patch"
        self.assertEqual(patch_lines(name).count("{ 0x00, 0x00, 0x00, 0x01 }"), 2)
        self.assertEqual(patch_lines(name, "-").count("{ 0x00, 0x00, 0x01 }"), 2)

    def test_every_patch_is_built(self):
        glob = re.search(r'"\$here"/(\S+\.patch)', (VIDEO / "build-deb.sh").read_text())[1]
        self.assertEqual(sorted(VIDEO.glob("*.patch")), sorted(VIDEO.glob(glob)))

    def test_package_version_is_consistent(self):
        version = re.search(r"libva-v4l2-stateful \((\S+)\)", (VIDEO / "build-deb.sh").read_text())[1]
        self.assertIn(f"_{version}_arm64.deb", (VIDEO / "phone-update").read_text())


class Streams(Tmp):
    STATS = ("00:00:04 - SDL Info (0): Video stream is 1920x1080x60 (format 0x{fmt})\n"
             "Global video stats\nIncoming frame rate from network: {a} FPS\nRendering frame rate: {b} FPS\n"
             "Frames dropped by your network connection: 0.00%\n")

    def report(self, arrived, shown, signals):
        for mode, count in (("hardware", signals), ("software", 0)):
            (self.dir / f"{mode}.log").write_text(self.STATS.format(fmt=1, a=arrived, b=shown))
            (self.dir / f"{mode}.count").write_text(f"{count} 100 100\n")
        return run(sys.executable, VIDEO / "stream-report.py", self.dir).stdout

    def test_report(self):
        self.assertIn("RESULT: PASS for speed", self.report(33.1, 33.0, 1300))
        self.assertIn("RESULT: CHECK", self.report(34.2, 4.8, 1571))   # shown far below arrived
        self.assertIn("RESULT: CHECK", self.report(33.1, 33.0, 0))     # the chip did nothing

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
    def test_verify_finds_wrong_pictures(self):
        bits = self.dir / "1-1.bits"
        made = run("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x192:rate=30", "-frames:v", "12",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-bf", "0", "-f", "h264", bits)
        if made.returncode:
            self.skipTest("needs libx264")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "h264", "-i", str(bits), "-fps_mode", "passthrough",
                              "-f", "rawvideo", "-pix_fmt", "nv12", "-"], capture_output=True).stdout
        size = 320 * 192 * 3 // 2
        crc = [f"ok {zlib.crc32(raw[i:i + size]):08x} 1 320x192 0x1" for i in range(0, len(raw), size)]
        bits.with_suffix(".crc").write_text("\n".join(crc) + "\n")
        self.assertIn("0 of 12 differ", run(sys.executable, VIDEO / "stream-verify", self.dir).stdout)
        crc[5] = "none 00000000 1 320x192 0x1"
        bits.with_suffix(".crc").write_text("\n".join(crc) + "\n")
        self.assertIn("1 of 12 differ", run(sys.executable, VIDEO / "stream-verify", self.dir).stdout)


class Scripts(unittest.TestCase):
    def test_syntax(self):
        for path in [*IRIS.iterdir(), *VIDEO.iterdir()]:
            if not path.is_file() or path.suffix in (".patch", ".md"):
                continue
            first = path.read_text().splitlines()[0]
            if "python3" in first:
                compile(path.read_text(), str(path), "exec")
            else:
                self.assertEqual(run("bash", "-n", path).returncode, 0, path)

    def test_no_private_details(self):
        bad = re.compile(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}|enx[0-9a-f]{12}|/home/zet", re.I)
        for path in [*IRIS.iterdir(), *VIDEO.iterdir()]:
            if path.is_file():
                self.assertIsNone(bad.search(path.read_text()), path)

    def test_browser_drop_reader(self):
        loader = importlib.machinery.SourceFileLoader("followup", str(VIDEO / "followup-checks"))
        module = importlib.util.module_from_spec(importlib.util.spec_from_loader("followup", loader))
        sys.dont_write_bytecode = True
        loader.exec_module(module)
        with tempfile.NamedTemporaryFile("w", suffix=".log") as log:
            log.write("V/MediaDecoder VideoSink=0x1 discarding video frame mTime=1 clock_time=2\n"
                      "V/MediaDecoder VideoSink=0x1 3 video frame previously discarded by compositor\n")
            log.flush()
            self.assertEqual(module.drops(Path(log.name)), (1, 3))


if __name__ == "__main__":
    unittest.main()
