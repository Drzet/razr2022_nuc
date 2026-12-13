#!/usr/bin/env python3
"""Compute the pinned package's two-structure SHA-256 AVB digest, offline."""
import argparse
import hashlib
from pathlib import Path
import struct
import zipfile
from oneli_recovery import PINS, require

SYSTEM = 'ceda5ff2ba60142132349e78426d2719fce3c8c909cc000490feebaf82740b2f'


def digest(archive):
    # The package has one chain descriptor in vbmeta and none in vbmeta_system.
    # Pin both complete files. Skip partition padding when hashing AVB structures.
    combined = hashlib.sha256()
    total = 0
    with zipfile.ZipFile(archive) as z:
        for name, length, pin in [('vbmeta.img', 8192, PINS['vbmeta.img']),
                                  ('vbmeta_system.img', 4096, SYSTEM)]:
            require(z.getinfo(name).file_size == length, 'wrong size '+name)
            blob = z.read(name)
            require(hashlib.sha256(blob).hexdigest() == pin, 'wrong digest '+name)
            auth, aux = struct.unpack_from('>QQ', blob, 12)
            end = 256+auth+aux
            require(blob[:4] == b'AVB0' and end <= length, 'invalid AVB header')
            combined.update(blob[:end])
            total += end
    return total, combined.hexdigest()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive', type=Path)
    args = cli.parse_args()
    print(*digest(args.archive))
