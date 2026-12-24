#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""Copy one logical partition out of a stock "super" partition or raw image.

  lpvendor.py SUPER                      list the logical partitions
  lpvendor.py SUPER vendor_a OUT.img     copy one of them

SUPER is /dev/disk/by-partlabel/super on the phone or an unsparsed super.img.
It is only ever opened for reading. Layout: AOSP liblp metadata_format.h.
"""
import hashlib
import struct
import sys

SECTOR = 512


def read(f, off, n):
    f.seek(off)
    b = f.read(n)
    if len(b) != n:
        sys.exit("unexpected end of the image")
    return b


def table(blob, desc, size):
    off, num, ent = desc
    if ent < size:
        sys.exit("unexpected table entry size")
    return [blob[off + i * ent:off + i * ent + size] for i in range(num)]


def main(a):
    if len(a) not in (1, 3):
        sys.exit(__doc__)
    with open(a[0], "rb") as f:
        geo = read(f, 4096, 52)
        magic, gsize, _, meta_max, slots, _ = struct.unpack("<2I32s3I", geo)
        if magic != 0x616C4467:
            sys.exit("no logical partition metadata: not a super partition, or a sparse image (use simg2img)")
        head = read(f, 4096 * 3, 128)
        hmagic, major, _, hsize = struct.unpack_from("<I2HI", head)
        tsize, tsum = struct.unpack_from("<I32s", head, 44)
        if hmagic != 0x414C5030 or major != 10 or hsize + tsize > meta_max:
            sys.exit("unknown metadata version")
        blob = read(f, 4096 * 3 + hsize, tsize)
        if hashlib.sha256(blob).digest() != tsum:
            sys.exit("metadata checksum mismatch")
        d = struct.unpack_from("<12I", head, 80)
        parts = table(blob, d[0:3], 52)
        extents = [struct.unpack("<QIQI", e) for e in table(blob, d[3:6], 24)]
        for p in parts:
            name = p[:36].split(b"\0")[0].decode()
            _, first, num, _ = struct.unpack_from("<4I", p, 36)
            ex = extents[first:first + num]
            size = sum(e[0] for e in ex) * SECTOR
            if len(a) == 1:
                print(f"{name:24s} {size / 1048576:9.1f} MiB  {num} extents")
            elif name == a[1]:
                if not size:
                    sys.exit(f"{name} is empty, try the other slot")
                with open(a[2], "xb") as out:
                    for sectors, kind, start, source in ex:
                        if kind == 1:           # zero extent
                            out.seek(sectors * SECTOR, 1)
                            continue
                        if kind or source:
                            sys.exit("unsupported extent")
                        f.seek(start * SECTOR)
                        left = sectors * SECTOR
                        while left:
                            b = f.read(min(left, 4 << 20))
                            if not b:
                                sys.exit("unexpected end of the image")
                            out.write(b)
                            left -= len(b)
                    out.truncate(size)
                print(f"{a[2]}: {size} bytes")
                return
        if len(a) == 3:
            sys.exit(f"{a[1]} not found")


main(sys.argv[1:])
