#!/usr/bin/env python3
"""Synthetic tests for scripts/oneli-bugreport-pstore.py. Run: python3 -I tests/readback/test_bugreport_pstore.py"""
import importlib.util
import io
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('bp', ROOT / 'scripts' / 'oneli-bugreport-pstore.py')
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

HEAD = b'== dumpstate: 2026-12-14 10:00:00\nBuild: synthetic\n'
OTHER = b'------ KERNEL LOG (dmesg) ------\n[    1.000000] current boot\n------ 0.010s was the duration of \'KERNEL LOG (dmesg)\' ------\n'
TAIL = b"------ 0.002s was the duration of 'LAST KMSG' ------\n------ LAST LOGCAT (logcat -L -b all -v threadtime) ------\n"


def report(kmsg):
    return HEAD + OTHER + kmsg + b'------ SYSTEM PROPERTIES (getprop) ------\n'


RETAINED = report(b'------ LAST KMSG (/sys/fs/pstore/console-ramoops-0: 2026-12-14 09:58:01) ------\n'
                  b'[  120.100000] init: Reboot start\n'
                  b'<6>[  121.200000] ONELI-N1 reason=9 site=4\n'
                  b'[  121.500000] reboot: Restarting system with command \'\'\n' + TAIL)
CRASH = report(b'------ LAST KMSG (/sys/fs/pstore/console-ramoops-0) ------\n'
               b'[   12.000000] Internal error: Oops: 96000004\n' + TAIL)
EMPTY = report(b'------ LAST KMSG (/sys/fs/pstore/console-ramoops-0) ------\n\n' + TAIL)
DENIED = report(b'*** Error dumping /sys/fs/pstore/console-ramoops-0 (LAST KMSG): Permission denied\n')
ABSENT = report(b'*** Error dumping /proc/last_kmsg (LAST KMSG): No such file or directory\n')
NOTHING = report(b'')


class T(unittest.TestCase):
    def outcome(self, data):
        return bp.last_kmsg(data)

    def test_retained(self):
        o, d = self.outcome(RETAINED)
        self.assertEqual(o, 'RETAINED')
        self.assertEqual(d['kernel_lines'], 3)
        self.assertEqual(d['last_timestamp_s'], 121.5)
        self.assertEqual(d['path'], '/sys/fs/pstore/console-ramoops-0')
        self.assertFalse(d['panic_marker'])

    def test_crash_without_shutdown(self):
        o, d = self.outcome(CRASH)
        self.assertEqual(o, 'PRESENT_NO_SHUTDOWN')
        self.assertTrue(d['panic_marker'])

    def test_empty(self):
        self.assertEqual(self.outcome(EMPTY)[0], 'EMPTY')

    def test_denied(self):
        self.assertEqual(self.outcome(DENIED)[0], 'DENIED')

    def test_not_visible(self):
        o, d = self.outcome(ABSENT)
        self.assertEqual(o, 'NOT_VISIBLE')
        self.assertEqual(d['path'], '/proc/last_kmsg')

    def test_unrecognised(self):
        self.assertEqual(self.outcome(NOTHING)[0], 'UNRECOGNISED')

    def test_section_ignores_current_boot_log(self):
        o, d = self.outcome(RETAINED)
        self.assertNotIn('current boot', str(d))

    def test_marker_only_inside_last_kmsg(self):
        data = RETAINED.replace(b'[    1.000000] current boot', b'[    1.000000] ONELI-N1 reason=1 site=0')
        hits = bp.marker_lines(data, r'ONELI-N1 ')
        self.assertEqual(hits, ['<6>[  121.200000] ONELI-N1 reason=9 site=4'])

    def test_zip_main_entry_and_cli_prints_no_content(self):
        with tempfile.TemporaryDirectory() as td:
            z = Path(td) / 'bugreport.zip'
            with zipfile.ZipFile(z, 'w') as f:
                f.writestr('bugreport-small.txt', b'decoy')
                f.writestr('bugreport-oneli-real.txt', RETAINED)
                f.writestr('main_entry.txt', 'bugreport-oneli-real.txt')
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = bp.main([str(z), '--marker', 'ONELI-N1 '])
            out = buf.getvalue()
            self.assertEqual(rc, 0)
            self.assertIn('RETAINED', out)
            self.assertIn('marker_lines: 1', out)
            self.assertNotIn('Reboot start', out)
            self.assertNotIn('reason=9', out)

    def test_zip_fallback_largest_and_bad_input(self):
        with tempfile.TemporaryDirectory() as td:
            z = Path(td) / 'b.zip'
            with zipfile.ZipFile(z, 'w') as f:
                f.writestr('bugreport-a.txt', b'x')
                f.writestr('bugreport-b.txt', ABSENT)
            self.assertEqual(bp.last_kmsg(bp.load(z))[0], 'NOT_VISIBLE')
            bad = Path(td) / 'bad.zip'
            bad.write_bytes(b'not a zip')
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(bp.main([str(bad)]), 2)
            self.assertIn('STOP', buf.getvalue())

    def test_crlf(self):
        self.assertEqual(self.outcome(RETAINED.replace(b'\n', b'\r\n'))[0], 'RETAINED')


if __name__ == '__main__':
    unittest.main(verbosity=1)
