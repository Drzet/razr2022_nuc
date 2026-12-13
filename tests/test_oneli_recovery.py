"""Portable host checks. No network, Android device or firmware necessary."""
import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import io

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import oneli_recovery as r
import oneli_native_check as native
from oneli_replay_test9 import record
from oneli_reservations import classify


class Fixture(io.BytesIO):
    status = 206
    headers = {"Content-Range": "bytes 2-4/5"}


class Check(unittest.TestCase):
    def test_resume_then_offline(self):
        with tempfile.TemporaryDirectory() as d, patch.object(r, 'SIZE', 5), \
                patch.object(r, 'SHA', hashlib.sha256(b'abcde').hexdigest()), \
                patch.object(r.urllib.request, 'urlopen', return_value=Fixture(b'cde')) as fetch:
            p = Path(d)/r.URL.split('/')[-1]
            p.with_suffix('.zip.partial').write_bytes(b'ab')
            self.assertEqual(r.download(Path(d)), p)
            r.verify(p)
            self.assertEqual(r.download(Path(d)), p)
            self.assertEqual(fetch.call_count, 1)
            p.write_bytes(b'abcdf')
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                r.verify(p)

    def test_range_rejection(self):
        with tempfile.TemporaryDirectory() as d, \
                patch.object(r.urllib.request, 'urlopen', return_value=Fixture(b'cde')):
            with self.assertRaisesRegex(ValueError, 'mirror response'):
                r.download(Path(d))
            self.assertFalse(list(Path(d).iterdir()))

    def test_stock_mismatch(self):
        with self.assertRaisesRegex(ValueError, 'stock hash boot'):
            native.stock_layout(b'wrong', b'', b'')
        with self.assertRaisesRegex(ValueError, 'wrong diagnostic'):
            native.compare(None, b'', b'', b'wrong')

    def test_half_open_ranges(self):
        self.assertEqual(classify(1, 5, [(3, 5), (0, 3)]), 'covered')
        self.assertEqual(classify(1, 5, [(0, 3), (4, 5)]), 'partial')
        self.assertEqual(classify(1, 5, [(0, 1), (5, 6)]), 'absent')
        self.assertEqual(classify(1, 5, [(3, 6)]), 'partial')

    def test_geometry_missing(self):
        with self.assertRaisesRegex(ValueError, 'missing GPT'):
            r.geometry(b'')

    def test_avb_corruption(self):
        v = bytearray(256)
        v[:4] = b'AVB0'
        images = {}
        for name in r.TARGETS:
            footer = bytearray(64)
            footer[:4] = b'AVBf'
            struct.pack_into('>Q', footer, 12, 4)
            images[name+'.img'] = b'data' + footer
            desc = bytearray(132)
            tail = name.encode() + b'x' + hashlib.sha256(b'xdata').digest()
            struct.pack_into('>QQQ32sIII', desc, 0, 2, 116+len(tail), 4, b'sha256', len(name), 1, 32)
            v.extend(desc+tail)
        struct.pack_into('>Q', v, 104, len(v)-256)
        self.assertEqual(r.avb(v, images)['dtbo'], 4)
        images['dtbo.img'] = b'bad!' + footer
        with self.assertRaisesRegex(ValueError, 'dtbo AVB digest'):
            r.avb(v, images)

    def test_template_case(self):
        h = record("init", 15, 0, 0, 0, 1, 0, 0, 0, 0, 0, b'x'*15)
        self.assertEqual((h[6:14], h[54:62]), (b'0000000F', b'0000000f'))


if __name__ == "__main__":
    unittest.main()
