#!/usr/bin/env python3
"""Offline v4 layout and overlay differential. Never creates a boot image."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
from oneli_recovery import PINS, require

DTB = 'a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2'
BASE = '8e269672cd9d77da8575bf201c646c966219064cc0f9001bf512e7bf47455652'
PVT = '4fd14c771ecf9f6eadd8e9e56215bcb2858beda6808ce107ae45a9ce18173aad'
COMPOSED = '9fa210471b442d9cc2be41ae9480114ccb3e27e9f82742672ee000cafd42d6a1'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def page(n):
    return (n+4095) & ~4095


def stock_layout(boot, vendor, table):
    for name, blob in zip(('boot.img', 'vendor_boot.img', 'dtbo.img'), (boot, vendor, table)):
        require(sha(blob) == PINS[name], 'stock hash '+name)
    require(boot[:8] == b'ANDROID!' and struct.unpack_from('<I', boot, 40)[0] == 4, 'boot v4')
    kernel, ramdisk = struct.unpack_from('<II', boot, 8)
    signature = struct.unpack_from('<I', boot, 1580)[0]
    version, unit, _, _, vr = struct.unpack_from('<5I', vendor, 8)
    require(vendor[:8] == b'VNDRBOOT' and (version, unit) == (4, 4096), 'vendor v4')
    header, trees, _, entries, count, stride, config = struct.unpack_from('<IIQIIII', vendor, 2096)
    require(entries == count*stride, 'vendor table length')
    sections = {}
    for key, blob, sizes in [('boot', boot, [1584, kernel, ramdisk, signature]),
                             ('vendor_boot', vendor, [header, vr, trees, entries, config])]:
        offset = 0
        parts = []
        for n in sizes:
            parts.append(blob[offset:offset+n].ljust(page(n), b'\0'))
            offset += page(n)
        require(offset == struct.unpack_from('>Q', blob, len(blob)-52)[0], key+' AVB length')
        require(b''.join(parts) == blob[:offset], key+' payload reassembly')
        sections[key] = sizes
    dt_start = page(header)+page(vr)
    base_length = struct.unpack_from('>I', vendor, dt_start+4)[0]
    base = vendor[dt_start:dt_start+base_length]
    magic, _, _, step, total, start = struct.unpack_from('>6I', table)
    require(magic == 0xd7b7ab1e and total == 4, 'DTBO table')
    n, at = struct.unpack_from('>II', table, start+3*step)
    pvt = table[at:at+n]
    require(sha(base) == BASE and sha(pvt) == PVT, 'base or overlay mismatch')
    return sections, base, pvt


def path_probe():
    """Tiny in-memory FDT fixture, fragment@0 with target-path = "/" and one marker."""
    def words(*values):
        return struct.pack(">"+"I"*len(values), *values)

    def padded(data):
        return data + bytes(-len(data) % 4)

    def node(name):
        return words(1) + padded(name+b"\0")

    def prop(offset, data):
        return words(3, len(data), offset) + padded(data)

    names = b"target-path\0oneli,offline-test\0"
    body = (node(b"") + node(b"fragment@0") + prop(0, b"/\0") +
            node(b"__overlay__") + prop(12, b"round47-host-only\0") + words(2, 2, 2, 9))
    return (words(0xd00dfeed, 56+len(body)+len(names), 56, 56+len(body), 40,
                  17, 16, 0, len(names), len(body)) + bytes(16) + body + names)


def compare(tool, base, pvt, native):
    require(sha(native) == DTB, 'wrong diagnostic DTB')
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        overlay = tmp/'pvt.dtbo'
        overlay.write_bytes(pvt)
        result = {}
        for label, blob in [('stock', base), ('native', native)]:
            src, dst = tmp/(label+'.dtb'), tmp/(label+'-merged.dtb')
            src.write_bytes(blob)
            cp = subprocess.run([str(tool.resolve()), '-i', str(src), '-o', str(dst), str(overlay)],
                                capture_output=True, timeout=30)
            if label == 'stock':
                require(cp.returncode == 0 and sha(dst.read_bytes()) == COMPOSED,
                        'stock control failed, check pinned fdtoverlay')
                result[label] = COMPOSED
            else:
                require(cp.returncode > 0 and b'FDT_ERR_BADOFFSET' in cp.stderr and b'/__symbols__' in cp.stderr,
                        f'overlay outcome {cp.returncode} {cp.stderr!r} {cp.stdout!r}')
                result[label] = 'FDT_ERR_BADOFFSET (missing /__symbols__)'
        # Positive control on the same native base. No selection IDs or partition wrapper.
        overlay.write_bytes(path_probe())
        subprocess.run([str(tool.resolve()), '-i', str(src), '-o', str(dst), str(overlay)],
                       capture_output=True, timeout=30, check=True)
        marker = b'round47-host-only\0'
        require(marker not in native and marker in dst.read_bytes(), 'path marker missing')
        result['native_path_probe'] = 'host marker applied'
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock', type=Path)
    parser.add_argument('native_dtb', type=Path)
    parser.add_argument('fdtoverlay', type=Path)
    args = parser.parse_args()
    sections, base, pvt = stock_layout(*[(args.stock / k).read_bytes() for k in
                                         ('boot.img', 'vendor_boot.img', 'dtbo.img')])
    result = compare(args.fdtoverlay, base, pvt, args.native_dtb.read_bytes())
    print(json.dumps({'v4_lengths': sections, 'pvt3': result}, indent=2))


if __name__ == '__main__':
    main()
