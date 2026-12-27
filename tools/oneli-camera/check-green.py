# SPDX-License-Identifier: GPL-2.0-only
"""Read-only comparison of green sites in Oneli main-camera BGGR RAW10."""
import argparse
from pathlib import Path

import numpy as np

from rawview import unpack


def residual(first, second, mask):
    # Evaluate against the other green lattice, including neighbouring cells.
    delta = 4 * first[1:-1, 1:-1] - (second[1:-1, 1:-1] + second[:-2, 1:-1]
                                      + second[1:-1, 2:] + second[:-2, 2:])
    return np.abs(delta[mask]).sum(dtype=np.int64) / 4


def tile_counts(first, second):
    # Signed mean first. Random noise and straight gradients mostly cancel.
    d = first[1:-1, 1:-1] - (second[1:-1, 1:-1] + second[:-2, 1:-1]
                            + second[1:-1, 2:] + second[:-2, 2:]) / 4
    rows, cols = (n // 16 for n in d.shape)
    tiles = d[:rows * 16, :cols * 16].reshape(rows, 16, cols, 16)
    error = np.abs(tiles.mean(axis=(1, 3)))
    return [np.count_nonzero(error > t) for t in (20, 40, 80)]


def compare(raw, limit=1000, tiles=False):
    # One full cell of margin. Never pair across the edge of the image.
    p = raw.astype(np.int32)
    g1 = p[::2, 1::2]
    g2 = p[1::2, ::2]
    a, b = g1[1:-1, 1:-1], g2[1:-1, 1:-1]
    diff = a - b
    # All four opposite-phase neighbours of both sites must agree.
    lo, hi = diff.copy(), diff.copy()
    for d in (a - g2[:-2, 1:-1], a - g2[1:-1, 2:], a - g2[:-2, 2:],
              g1[2:, 1:-1] - b, g1[1:-1, :-2] - b, g1[2:, :-2] - b):
        np.minimum(lo, d, out=lo)
        np.maximum(hi, d, out=hi)
    coherent = (lo > 40) | (hi < -40)
    strong = (np.abs(diff) > 150) & (np.maximum(a, b) == 1023)
    # Independent edge proxy from red and blue, two sensor pixels apart.
    edge = np.zeros_like(strong)
    for c in (p[::2, ::2], p[1::2, 1::2]):
        for n in (c[2:, 1:-1], c[:-2, 1:-1], c[1:-1, 2:], c[1:-1, :-2]):
            edge |= np.abs(c[1:-1, 1:-1] - n) > 96
    use = coherent & (np.maximum(a, b) >= limit) & ~edge
    # Offline candidate only. Keep the exact sum, including odd totals.
    left = np.where(use, (a + b) // 2, a)
    right = a + b - left
    assert np.array_equal(left + right, a + b)
    assert not np.any(use & edge)
    before = residual(g1, g2, strong)
    first, second = g1.copy(), g2.copy()
    first[1:-1, 1:-1], second[1:-1, 1:-1] = left, right
    if tiles:
        return np.array([use.sum(), *tile_counts(first, second)])
    after = residual(first, second, strong)
    return np.array([strong.sum(), (strong & edge).sum(), use.sum(),
                     (strong & use).sum(), (strong & ~use & ~edge).sum(),
                     before, after])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--width", type=int, choices=(2048, 4096), required=True)
    parser.add_argument("--sweep", action="store_true",
                        help="compare brightness thresholds on 32x32 pixel tiles")
    args = parser.parse_args()
    w = args.width
    h = 1152 if w == 2048 else 3072
    stride = w * 5 // 4
    try:
        count, rest = divmod(args.capture.stat().st_size, h * stride)
        if not count or rest:
            parser.error("Expected complete tightly packed main RAW10 frames.")
        if args.sweep:
            limits = (1024, 1000, 900, 800, 750)
            totals = np.zeros((len(limits), 4), dtype=np.int64)
            for frame in range(count):
                raw = unpack(args.capture, w, h, stride, frame)
                for index, limit in enumerate(limits):
                    totals[index] += compare(raw, limit, tiles=True)
            print("threshold changed_cells tiles_gt20 tiles_gt40 tiles_gt80")
            for limit, row in zip(limits, totals):
                print(limit, *row)
            return
        print("frame strong edge_strong changed changed_strong missed_smooth diagonal_before diagonal_after")
        total = np.zeros(7)
        for frame in range(count):
            values = compare(unpack(args.capture, w, h, stride, frame))
            total += values
            print(frame, *(f"{x:.2f}" for x in values))
        print("total", *(f"{x:.2f}" for x in total))
    except OSError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
