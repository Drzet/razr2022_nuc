#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Decode a packed RAW10 capture to PNG. Needs only numpy.

  rawview.py RAW WIDTH HEIGHT STRIDE ORDER OUT.png [FRAME]

ORDER is what the driver reported (GBRG, GRBG, RGGB, BGGR). Prints signal
statistics and also writes OUT-orders.png with all four orders side by side:
if another one has the right colours, that is the driver's cfa_phase value.
"""
import struct
import sys
import zlib

import numpy as np

ORDERS = ("RGGB", "GRBG", "GBRG", "BGGR")


def png(path, rgb):
    h, w, _ = rgb.shape
    raw = np.concatenate([np.zeros((h, 1), np.uint8), rgb.reshape(h, -1)], axis=1).tobytes()

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def unpack(path, w, h, stride, frame):
    size = stride * h
    with open(path, "rb") as f:
        f.seek(size * frame)
        buf = np.frombuffer(f.read(size), np.uint8)
    if buf.size != size:
        sys.exit(f"frame {frame} is incomplete: {buf.size} of {size} bytes")
    if stride < w * 5 // 4:
        sys.exit("stride too small for packed RAW10")
    b = buf.reshape(h, stride)[:, :w // 4 * 5].reshape(h, -1, 5).astype(np.uint16)
    px = np.empty((h, w // 4 * 4), np.uint16)
    for i in range(4):
        px[:, i::4] = b[:, :, i] << 2 | (b[:, :, 4] >> (2 * i)) & 3
    return px


def render(px, order):
    p = {}
    for i, c in enumerate(order):
        p.setdefault(c, []).append(px[i // 2::2, i % 2::2].astype(np.float32) - 64)
    r, g, b = (np.clip(sum(p[c]) / len(p[c]), 0, None) for c in "RGB")
    r *= g.mean() / max(r.mean(), 1e-3)     # grey world white balance
    b *= g.mean() / max(b.mean(), 1e-3)
    rgb = np.stack([r, g, b], -1)
    rgb = np.clip(rgb / max(np.percentile(rgb, 99.5), 1), 0, 1) ** (1 / 2.2)
    return (rgb * 255).astype(np.uint8)


def main():
    if len(sys.argv) < 7:
        sys.exit(__doc__)
    path, w, h, stride, order, out = sys.argv[1], *map(int, sys.argv[2:5]), *sys.argv[5:7]
    if order not in ORDERS:
        sys.exit(f"order must be one of {ORDERS}")
    px = unpack(path, w, h, stride, int(sys.argv[7]) if len(sys.argv) > 7 else 0)
    print(f"min {px.min()} max {px.max()} mean {px.mean():.1f} (black is about 64, white 1023)")
    for i, c in enumerate(order):
        q = px[i // 2::2, i % 2::2]
        print(f"  {c}{'' if c != 'G' else i // 2}: mean {q.mean():.1f} std {q.std():.1f}")
    if px.std() < 2:
        print("WARNING: almost no variation: dark, covered or no real image data")
    png(out, render(px, order))
    small = px[: h // 4 * 4]
    tiles = [render(small, o)[::2, ::2] for o in ORDERS]
    t = np.concatenate([np.concatenate(tiles[:2], 1), np.concatenate(tiles[2:], 1)], 0)
    name = out.rsplit(".", 1)[0] + "-orders.png"
    png(name, t)
    base = ("BGGR", "GBRG", "GRBG", "RGGB").index(order)
    print(f"{out}\n{name}: top {ORDERS[0]} | {ORDERS[1]}, bottom {ORDERS[2]} | {ORDERS[3]}")
    print("  cfa_phase to use: " + ", ".join(
        f"{o}={('BGGR', 'GBRG', 'GRBG', 'RGGB').index(o) ^ base}" for o in ORDERS))


if __name__ == "__main__":
    main()
