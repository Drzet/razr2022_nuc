"""Non-device fixtures. No production pin overrides in the CLI."""
import argparse
import ctypes as C
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_oneli_boot_v4_layout import sample_pair, padded

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import package_oneli_v4 as v
import oneli_v4_ramdisk as rd

AOSP = os.getenv("ONELI_AOSP_MKBOOTIMG")


def elf(extra=b"", tag=1):
    # Synthetic AArch64 ELF with a single executable segment. Never executed.
    ident = b"\x7fELF\x02\x01\x01"
    header = struct.pack("<16sHHIQQQI6H", ident, 2, 183, 1, 0x10078, 64, 0,
                         0, 64, 56, 1, 0, 0, 0)
    size = 124 + len(extra)
    return header + struct.pack("<II6Q", tag, 5, 0, 65536, 0, size, size, 4096) + bytes(4) + extra


def entry(name, content=b"", mode=0o100755, links=1):
    fields = (1, mode, 11, 12, links, 123, len(content), 0, 0, 0, 0, len(name)+1, 0)
    h = b"070701" + b"".join(b"%08X" % i for i in fields) + name + b"\0"
    return h + bytes(-len(h) % 4) + content + bytes(-len(content) % 4)


TRAILER = entry(b"TRAILER!!!", mode=0)
INIT = entry(b"init", elf())
BEFORE = entry(b".", mode=0o40755, links=2) + entry(b"etc", mode=0o40700)
AFTER = entry(b"etc/example", b"fixture", 0o100600) + TRAILER
RAW = BEFORE + INIT + AFTER
KERNEL = bytes(4300) + b"Linux version " + v.RELEASE.encode() + b" fixture"


def boot(k, r, signed=False):
    h = bytearray(4096)
    struct.pack_into("<8sIIII16xI", h, 0, b"ANDROID!", len(k), len(r), 123, 1584, 4)
    h[44:48] = b"test"
    if signed:
        struct.pack_into("<I", h, 1580, 4096)
    return bytes(h) + padded(k) + padded(r) + (b"S" * 4096 + b"AVBf" if signed else b"")


def independent_cpio(raw):
    # libarchive reads names and file contents without extracting any path.
    lib = C.CDLL("libarchive.so.13")
    lib.archive_read_new.restype = C.c_void_p
    lib.archive_entry_pathname.restype = C.c_char_p
    reader = C.c_void_p(lib.archive_read_new())
    result = []
    try:
        if (lib.archive_read_support_filter_lz4(reader) != 0 or
                lib.archive_read_support_format_cpio(reader) != 0 or
                lib.archive_read_open_memory(reader, raw, C.c_size_t(len(raw))) != 0):
            raise ValueError("libarchive cannot read legacy LZ4/newc")
        obj = C.c_void_p()
        while True:
            status = lib.archive_read_next_header(reader, C.byref(obj))
            if status == 1:
                return result
            if status:
                raise ValueError("libarchive rejected newc")
            buf = C.create_string_buffer(4096)
            n = lib.archive_read_data(reader, buf, C.c_size_t(len(buf)))
            if n < 0:
                raise ValueError("libarchive read error")
            result.append((lib.archive_entry_pathname(obj), buf[:n]))
    finally:
        lib.archive_read_free(reader)


class TestPack(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = root = Path(temp.name)
        stock, vendor, _, _ = sample_pair(root)
        stock.write_bytes(boot(b"stock", rd.compress(RAW), True))
        test5 = root / v.TEST5
        test5.write_bytes(boot(KERNEL, rd.compress(RAW + bytes(-len(RAW) % 512))))
        self.inputs = {p.name: v.sha(p.read_bytes()) for p in (stock, vendor, test5)}
        for mock in (patch.object(v, "PINS", self.inputs), patch.object(v, "IMAGE", v.sha(KERNEL))):
            mock.start()
            self.addCleanup(mock.stop)
        self.new = elf(b"changed")
        (root / "new").write_bytes(self.new)
        self.args = argparse.Namespace(inputs=root, command="pack", image=None, init=root/"new",
                                       init_sha256=v.sha(self.new), out=root/"a", aosp=Path(AOSP or "."))

    @unittest.skipUnless(AOSP, "set ONELI_AOSP_MKBOOTIMG to the pinned checkout")
    def test_roundtrip(self):
        a = self.args
        first = v.process(a)
        with self.assertRaises(FileExistsError):
            v.process(a)
        a.out = self.root / "b"
        self.assertEqual(first, v.process(a))
        for name in (v.OUTPUT, "manifest.json"):
            self.assertEqual((self.root/"a"/name).read_bytes(), (a.out/name).read_bytes())
        a.command, a.candidate = "verify", a.out / v.OUTPUT
        self.assertEqual(first, v.process(a))
        data = a.candidate.read_bytes()
        ks, rs = struct.unpack_from("<II", data, 8)
        self.assertEqual(data[4096:4096+ks], KERNEL)
        self.assertLess(rs, len(data) - 12288)
        self.assertEqual(first["output"]["sections"][2]["bytes"], rs)
        self.assertEqual(data[16:1580], (self.root/v.STOCK).read_bytes()[16:1580])
        raw = rd.decompress(data[12288:12288+rs])
        self.assertEqual(raw[:len(BEFORE)], BEFORE)
        self.assertIn(AFTER, raw)
        self.assertEqual(independent_cpio(data[12288:12288+rs]), [(b".", b""), (b"etc", b""),
                         (b"init", self.new), (b"etc/example", b"fixture")])
        self.assertEqual(self.inputs, {n: v.sha((self.root/n).read_bytes()) for n in self.inputs})

    @unittest.skipUnless(AOSP, "requires pinned AOSP")
    def test_stock_recipe(self):
        (self.root / v.TEST5).unlink()
        self.args.image = self.root / "Image"
        self.args.image.write_bytes(KERNEL)
        m = v.process(self.args)
        self.assertEqual(m["inputs"][v.TEST5]["status"], "absent")
        self.assertEqual(m["template"], v.STOCK)
        self.assertEqual(m["output"]["generic"]["init_sha256"], v.sha(self.new))

    def test_wrong_release_and_unpacker(self):
        with patch.object(v, "RELEASE", "near-match"):
            with self.assertRaisesRegex(ValueError, "release"):
                v.check_kernel(KERNEL)
        (self.root/"unpack_bootimg.py").write_text("raise RuntimeError")
        with self.assertRaisesRegex(ValueError, "unpacker SHA"):
            v.independent(self.root, b"", b"", b"")

    def test_bad_image(self):
        base = (self.root/v.STOCK).read_bytes()
        r = rd.compress(RAW)
        good = boot(KERNEL, r)
        for data, why in [(good + bytes(4096), "trailer"), (good[:-1], "truncated"),
                          (good[:-1]+b"x", "padding"), (good[:44]+b"z"+good[45:], "header"),
                          (boot(KERNEL+b"DTB", r), "digest"), (boot(KERNEL, r, True), "signature"),
                          (boot(KERNEL, RAW), "legacy"), (boot(KERNEL, rd.compress(RAW+b"\0")), "content")]:
            with self.subTest(why=why), self.assertRaisesRegex(ValueError, why):
                v.verify(data, base, KERNEL, RAW, self.args.aosp)

    def test_baseline_guard(self):
        self.args.init.write_bytes(elf())
        self.args.init_sha256 = v.sha(elf())
        with self.assertRaisesRegex(ValueError, "unchanged Test 5"):
            v.process(self.args)
        baseline = self.root / v.TEST5
        baseline.write_bytes(boot(KERNEL, rd.compress(RAW.replace(b"fixture", b"altered"))))
        self.inputs[v.TEST5] = v.sha(baseline.read_bytes())
        self.assertEqual(v.audit(self.root)[0][v.TEST5]["other_content_delta"], ["etc/example"])
        with self.assertRaisesRegex(ValueError, "non-init payloads differ"):
            v.process(self.args)
        self.assertFalse(self.args.out.exists())

    def test_wrong_inputs(self):
        for name in self.inputs:
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(original + b"x")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                v.process(self.args)
            path.write_bytes(original)
        self.args.init_sha256 = "incorrect"
        with self.assertRaisesRegex(ValueError, "init SHA"):
            v.process(self.args)
        self.args.init = self.root / "link"
        self.args.init.symlink_to("new")
        with self.assertRaisesRegex(ValueError, "symlink"):
            v.process(self.args)
        (self.root/v.TEST5).unlink()
        with self.assertRaisesRegex(ValueError, "missing baseline"):
            v.process(self.args)
        self.assertFalse(self.args.out.exists())

    def test_bad_cpio(self):
        for bad in [INIT, entry(b"./init"), entry(b"../x"), entry(b"/abs"), entry(b"a//b"),
                    entry(b"etc"), entry(b"x", links=2), entry(b"x", mode=0o120777),
                    entry(b"x", mode=0o020777), entry(b"init/a"), entry(b"a\0b")]:
            with self.assertRaises(ValueError):
                rd.parse(BEFORE + bad + INIT + AFTER)
        for bad in [RAW[:-1], RAW+RAW, RAW[1:], TRAILER, INIT, RAW+b"x",
                    entry(b"init", b"x", 0o100644)+TRAILER]:
            with self.assertRaises(ValueError):
                rd.parse(bad)

    def test_bad_init(self):
        for bad in [elf(), elf(tag=2), elf(tag=3), b"text", elf()[:100],
                    elf()[:18]+b"xx"+elf()[20:], elf()[:24]+bytes(8)+elf()[32:]]:
            with self.assertRaises(ValueError):
                rd.replace(RAW, bad)

    def test_codec(self):
        raw = bytes(rd.BLOCK) + b"last"
        self.assertEqual(rd.decompress(rd.compress(raw)), raw)
        for bad in [b"bad", rd.compress(RAW)[:-1], rd.compress(RAW)+b"x",
                    rd.MAGIC+bytes(4), rd.MAGIC+b"\xff"*4]:
            with self.assertRaises(ValueError):
                rd.decompress(bad)


if __name__ == "__main__":
    unittest.main()
