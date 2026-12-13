#!/usr/bin/env python3
"""Verify the historical Test 9 hash in memory without the Test 5 template."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile
from oneli_recovery import PINS, require

BUNDLE = "f091341ec477f0a484e9bbbc38ac9da030a4be2e645a698f4ee354b21c84302e"
EXPECTED = "7174ac15a9135c1942c5e62305c85deefdf833d8e577aef262f294d220078202"


def record(name, ino, mode, uid, gid, links, stamp, major, minor, rmajor, rminor, data):
    path = name.encode("ascii") + b"\0"
    fields = (ino, mode, uid, gid, links, stamp, len(data), major, minor,
              rmajor, rminor, len(path), 0)
    header = ("070701"+"".join(f"{n:08X}" for n in fields)).encode("ascii") + path
    # Historical PID 1 replacement rewrote only c_filesize in lowercase.
    if name == "init":
        header = header[:54] + header[54:62].lower() + header[62:]
    return header + bytes(-len(header) % 4) + data + bytes(-len(data) % 4)


def replay(boot, bundle):
    require(hashlib.sha256(boot).hexdigest() == PINS["boot.img"], "stock boot mismatch")
    with bundle.open('rb') as src:
        require(hashlib.file_digest(src, 'sha256').hexdigest() == BUNDLE, "bundle mismatch")
    sys.path.insert(0, str(bundle.resolve()) + "/scripts")
    import oneli_v4_ramdisk as recipe
    with zipfile.ZipFile(bundle) as z:
        image, init = z.read("payload/Image"), z.read("payload/init")
    old = recipe.decompress(boot[46862336:46862336+1380093])
    members, _ = recipe.parse(old)
    rows = json.loads((Path(__file__).resolve().parents[1] /
                       "docs/boot/evidence/test9-newc.json").read_text())
    entries = []
    for row in rows:
        k = row[0]
        data = init if k == "init" else b"" if k == "." else members[k].payload(old)
        entries.append(record(*row, data=data))
    entries.append(record("TRAILER!!!", 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, b""))
    raw = b"".join(entries)
    ramdisk = recipe.compress(raw + bytes(-len(raw) % 512))
    header = bytearray(boot[:4096])
    struct.pack_into("<II", header, 8, len(image), len(ramdisk))
    struct.pack_into("<I", header, 1580, 0)
    h = hashlib.sha256(header)
    for payload in (image, ramdisk):
        h.update(payload)
        h.update(bytes(-len(payload) % 4096))
    require(h.hexdigest() == EXPECTED, "historical digest mismatch, check tool versions")
    print(h.hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("boot", type=Path)
    cli.add_argument("bundle", type=Path)
    args = cli.parse_args()
    replay(args.boot.read_bytes(), args.bundle)
