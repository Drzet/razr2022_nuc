#!/usr/bin/env python3
"""Pack an Android boot image v4 (no vendor parts, no signature), matching the
earlier working oneli images: empty cmdline, os_version 12.0.0 / 2025-09.
Usage: pack-v4.py Image ramdisk out.img [cmdline]
An optional cmdline (e.g. "oneli.shell") goes into the header; the bootloader
appends its own."""
import hashlib, struct, sys
P = 4096
k = open(sys.argv[1], 'rb').read(); r = open(sys.argv[2], 'rb').read()
assert k[56:60] == b'ARMd', 'not a raw arm64 Image'
osv = (12 << 25) | (0 << 18) | (0 << 11) | ((2025 - 2000) << 4) | 9
assert osv == 0x18000199
h = bytearray(P)
h[:8] = b'ANDROID!'
struct.pack_into('<4I', h, 8, len(k), len(r), osv, 1584)
struct.pack_into('<I', h, 40, 4)            # header_version; cmdline (44..1580) empty
if len(sys.argv) > 4:
    c = sys.argv[4].encode(); assert len(c) < 1536, 'cmdline too long'
    h[44:44 + len(c)] = c
struct.pack_into('<I', h, 1580, 0)          # signature_size
pad = lambda b: b + bytes((-len(b)) % P)
img = bytes(h) + pad(k) + pad(r)
open(sys.argv[3], 'wb').write(img)
print('kernel', len(k), hashlib.sha256(k).hexdigest()[:16])
print('ramdisk', len(r), hashlib.sha256(r).hexdigest()[:16])
print('image', sys.argv[3], len(img), hashlib.sha256(img).hexdigest())
