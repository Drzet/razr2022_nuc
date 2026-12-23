#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Which stock firmware image names the flip charger, its gauge or its switches?

  scan-owner.py FILE_OR_DIR...

Searches bootloader, ADSP and configuration images, including UEFI
volumes compressed with LZMA or gzip, for part names and policy words in ASCII and UTF-16. Prints file
names, sizes, SHA-256 and the short matching strings only. No image content is
written. A missing name does not prove a missing function.
"""
import hashlib, json, lzma, re, sys, zlib
from pathlib import Path

STRONG = rb"sgm4|sgm_?41|bq2560|bq2589|bq27|flip|paired|low_load|high_load|loaden|NM40|NM50|SB18D|dual_?batt|slave_?ch|sec(ond)?_?batt"
WEAK = rb"charger|/i2c/|chg_?en|battery_?prof|smb5|smb1|fuel_?gauge"
TEXT = re.compile(rb"[\x20-\x7e]{4,160}")
WIDE = re.compile(rb"(?:[\x20-\x7e]\x00){4,160}")


def streams(data, depth=0):
    yield "raw", data
    if depth > 2:
        return
    at = 0
    while (at := data.find(b"\x5d\x00\x00", at)) >= 0:
        size = int.from_bytes(data[at + 5:at + 13], "little")
        if 4096 < size < 64 << 20:
            try:
                out = lzma.LZMADecompressor(lzma.FORMAT_ALONE).decompress(data[at:], size)
                if len(out) > 4096:
                    for tag, d in streams(out, depth + 1):
                        yield "lzma@%#x/%s" % (at, tag), d
            except lzma.LZMAError:
                pass
        at += 3
    at = 0
    while (at := data.find(b"\x1f\x8b\x08", at)) >= 0:
        try:
            out = zlib.decompressobj(31).decompress(data[at:], 64 << 20)
            if len(out) > 4096:
                for tag, d in streams(out, depth + 1):
                    yield "gzip@%#x/%s" % (at, tag), d
        except zlib.error:
            pass
        at += 3


def strings(data):
    for m in TEXT.finditer(data):
        yield m[0]
    for m in WIDE.finditer(data):
        yield m[0][::2]


files = [p for a in map(Path, sys.argv[1:]) for p in ([a] if a.is_file() else sorted(a.rglob("*"))) if p.is_file()]
for p in files:
    data = p.read_bytes()
    strong, weak, unpacked = set(), set(), 0
    for tag, d in streams(data):
        unpacked += tag != "raw"
        for s in strings(d):
            if re.search(STRONG, s, re.I):
                strong.add(s.decode()[:120])
            elif re.search(WEAK, s, re.I):
                weak.add(s.decode()[:90])
    if strong or weak or unpacked:
        print(json.dumps({"file": p.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                          "unpacked_streams": unpacked, "strong": sorted(strong)[:80], "weak_count": len(weak),
                          "weak": sorted(weak)[:160]}))
    else:
        print(json.dumps({"file": p.name, "bytes": len(data), "none": True}))
