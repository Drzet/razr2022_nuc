#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host regressions for cape-vx.py. All inputs are generated in memory or a temp directory."""
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().with_name("cape-vx.py")
decode = runpy.run_path(str(CLI))["decode"]
# Independent byte positions from Motorola kernel-msm a509c5f71831, drv_names_cape.
LABELS = ("TZ", "HYP", "HLOS", "L3", "SECPROC", "AUDIO", "SENSOR", "AOP",
          "DEBUG", "GPU", "DISPLAY", "COMPUTE_DSP", "TME_SW", "TME_HW",
          "MDM SW", "MDM HW", "WLAN RF", "WLAN BB", "DDR AUX", "ARC CPRF")


def window(capacity=42):
    # CXPC, 1000 ms, shift 1, flush 1. Fill every physical slot even
    # for smaller advertised capacities, and poison the unused tail.
    data = bytearray([0xff] * 1024)
    data[:8] = bytes([0xcc, capacity, 0, 0, 0xe8, 3, 1, 1])
    for i in range(42):
        offset = 8 + 24 * i
        struct.pack_into("<I", data, offset, 0xf0000001 + i)
        data[offset + 4:offset + 24] = bytes(range(1, 21))
    return data


class CapeWindow(unittest.TestCase):
    def test_all_capacities(self):
        for n in range(256):
            with self.subTest(capacity=n):
                if 1 <= n <= 42:
                    rows = decode(window(n))["rows"]
                    self.assertEqual(len(rows), n)
                    self.assertEqual(rows[-1]["raw_timestamp"], 0xf0000000 + n)
                else:
                    with self.assertRaises(ValueError):
                        decode(window(n))

    def test_byte_positions_and_raw_timestamp(self):
        raw = window(1)
        raw[6] = 31
        self.assertEqual(decode(raw), {
            "mode": "CXPC", "duration_ms": 1000, "capacity": 1, "flush": 1,
            "shift": 31, "rows": [{"raw_timestamp": 0xf0000001,
                                   "nonzero": dict(zip(LABELS, range(1, 21)))}]})

    def test_marker_then_terminator(self):
        raw = window()
        raw[12:32] = bytes(20)
        raw[32:36] = bytes(4)
        self.assertEqual(decode(raw)["rows"], [
            {"raw_timestamp": 0xf0000001, "nonzero": {}}])
        raw[8:12] = bytes(4)
        with self.assertRaises(ValueError):
            decode(raw)

    def test_unsupported_header(self):
        for index, value in [(0, 0xaa), (0, 0xdd), (2, 1), (3, 1),
                             (6, 32), (6, 255), (7, 0), (7, 43)]:
            raw = window()
            raw[index] = value
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                decode(raw)
        raw = window()
        raw[4:6] = bytes(2)
        with self.assertRaises(ValueError):
            decode(raw)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "saved.bin"
            def invoke():
                return subprocess.run([sys.executable, str(CLI), str(path)],
                                      capture_output=True, timeout=10)
            for bad in (window()[:-1], window() + b"x", window(43), bytes(1024)):
                path.write_bytes(bad)
                result = invoke()
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"Cannot decode", result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)
            raw = window()
            raw[7] = 5
            path.write_bytes(raw)
            result = invoke()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), decode(raw))
            self.assertEqual(path.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
