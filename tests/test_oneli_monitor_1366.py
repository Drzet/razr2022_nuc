"""Offline tests for tools/oneli-dp/monitor-1366 and the matching kernel fix.

    python3 -m unittest tests.test_oneli_monitor_1366
"""
import importlib.machinery
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("m1366", str(ROOT / "tools/oneli-dp/monitor-1366"))
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("m1366", loader))
loader.exec_module(m)


def dtd(clock, w, ws, we, wt, h, hs, he, ht):
    b, f, s, vb, vf, vs = wt - w, ws - w, we - ws, ht - h, hs - h, he - hs
    c = clock // 10
    return bytes([c & 255, c >> 8, w & 255, b & 255, w >> 8 << 4 | b >> 8, h & 255, vb & 255, h >> 8 << 4 | vb >> 8,
                  f & 255, s & 255, (vf & 15) << 4 | vs & 15, f >> 8 << 6 | s >> 8 << 4 | vf >> 4 << 2 | vs >> 4, 0, 0, 0, 0, 0, 0x1e])


DMT = (85500, 1366, 1436, 1579, 1792, 768, 771, 774, 798)
HD720 = (74250, 1280, 1390, 1430, 1650, 720, 725, 730, 750)
FHD = (148500, 1920, 2008, 2052, 2200, 1080, 1084, 1089, 1125)


def edid(base, ext=()):
    e = bytearray(256 if ext else 128)
    e[:8] = b"\0\xff\xff\xff\xff\xff\xff\0"
    for i, t in enumerate(base):
        e[54 + 18 * i:72 + 18 * i] = dtd(*t)
    if ext:
        e[126], e[128], e[129], e[130] = 1, 2, 3, 4
        for i, t in enumerate(ext):
            e[132 + 18 * i:150 + 18 * i] = dtd(*t)
        e[255] = -sum(e[128:255]) & 255
    e[127] = -sum(e[:127]) & 255
    return e


class Test(unittest.TestCase):
    def test_reads_the_timing(self):
        t = m.read(edid([DMT]), 54)
        self.assertEqual((t["clock"], t["w"], t["h"], t["front"], t["sync"], t["back"], t["total"], t["lines"]),
                         (85500, 1366, 768, 70, 143, 213, 1792, 798))
        self.assertEqual(m.sent(t), 1790)

    def test_even_version(self):
        for e, at in ((edid([DMT, HD720]), 54), (edid([HD720], [FHD, DMT]), 150)):
            before = bytes(e)
            self.assertEqual(m.even(e), [at])
            t = m.read(e, at)
            self.assertEqual((t["front"], t["sync"], t["back"], t["total"]), (70, 142, 214, 1792))
            self.assertEqual(m.sent(t), t["total"])
            for b in range(0, len(e), 128):
                self.assertEqual(sum(e[b:b + 128]) & 255, 0)
            changed = {i for i in range(len(e)) if e[i] != before[i]}
            self.assertLessEqual(changed, {at + 9, at + 11, at // 128 * 128 + 127})

    def test_good_timings_stay(self):
        e = edid([HD720], [FHD])
        before = bytes(e)
        self.assertEqual(m.even(e), [])
        self.assertEqual(bytes(e), before)

    def test_kernel_fix_keeps_the_line(self):
        patch = next((ROOT / "tools/native-shell/optional/dp-odd-timing").glob("*.patch")).read_text()
        self.assertIn("(mode->htotal >> 1) - timing->width", patch)
        for _, w, ws, we, wt, *_ in (DMT, HD720, FHD):
            new = (wt >> 1) - (w >> 1) - ((we - ws) >> 1)
            self.assertEqual(2 * ((w >> 1) + ((we - ws) >> 1) + new), wt)
            if (w, wt) != (1366, 1792):  # unchanged where it was right before
                self.assertEqual(new, (ws - w + wt - we) >> 1)


if __name__ == "__main__":
    unittest.main()
