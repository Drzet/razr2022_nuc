# SPDX-License-Identifier: GPL-2.0-only
"""vendor-out.py SUPER > vendor.img: copies the logical partition vendor_a, opened for reading only.

Layout: AOSP liblp metadata_format.h, as in tools/sensors/sensor-check. It may lie in several pieces.
"""
import hashlib
import struct
import sys


def stop(text):
    sys.exit("STOP: " + text)


def pieces(f):
    def at(o, n):
        f.seek(o)
        return f.read(n)
    if at(4096, 4) != struct.pack("<I", 0x616C4467):
        stop("no logical partition table")
    head = at(12288, 128)
    if struct.unpack_from("<IH", head) != (0x414C5030, 10):
        stop("unknown table version")
    size, want = struct.unpack_from("<I32s", head, 44)
    blob = at(12288 + struct.unpack_from("<I", head, 8)[0], size)
    if hashlib.sha256(blob).digest() != want:
        stop("table checksum is wrong")
    d = struct.unpack_from("<6I", head, 80)
    for i in range(d[1]):
        p = blob[d[0] + i * d[2]:][:52]
        if p[:36].rstrip(b"\0") != b"vendor_a":
            continue
        first, num = struct.unpack_from("<2I", p, 40)
        for k in range(first, first + num):
            sectors, kind, start, dev = struct.unpack_from("<QIQI", blob, d[3] + k * d[5])
            if kind or dev:
                stop("vendor_a is not plain")
            yield start * 512, sectors * 512
        return
    stop("no vendor_a")


with open(sys.argv[1], "rb") as f:
    n = 0
    for start, left in list(pieces(f)):
        f.seek(start)
        while left:
            b = f.read(min(left, 1 << 22))
            if not b:
                stop("unexpected end")
            sys.stdout.buffer.write(b)
            left -= len(b)
            n += len(b)
    if not n:
        stop("vendor_a is empty")
