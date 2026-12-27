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


def white_balance(p):
    # Match 0.4.0 process2 and processLine0 for a 1920x1080 main stream.
    # The 4096 mode is analysed over its entire field as a separate control.
    if p.shape == (1152, 2048):
        # process2 passes absolute y, processLine0 stops at window height.
        p = p[36:1080, 64:1984]
    b, g1 = p[::4, ::4] // 4, p[::4, 1::4] // 4
    g2, r = p[1::4, ::4] // 4, p[1::4, 1::4] // 4
    green = (g1 + g2) // 2
    rgb = np.stack((r, green, b), axis=-1).astype(np.int64)
    peak = np.maximum.reduce((b, g1, g2, r))
    valid = peak < 250
    n, kept = valid.size, int(valid.sum())
    sums = rgb.sum(axis=(0, 1))
    adjusted = sums.copy()
    weight = 0
    if 0 < kept < n:
        good = rgb[valid].sum(axis=0)
        light = max(0, int(good[1]) - 16 * kept)
        weight = min(256, 1024 * kept // n, 16 * light // kept)
        scaled = (good * n + kept // 2) // kept
        adjusted = (scaled * weight + sums * (256 - weight) + 128) // 256
        # Check the integer arithmetic against direct floating-point means.
        expected = (rgb.mean(axis=(0, 1)) * (256 - weight)
                    + rgb[valid].mean(axis=0) * weight) * n / 256
        assert np.max(np.abs(expected - adjusted)) <= 1.0001

    def estimate(values):
        red, g, blue = np.maximum(values - 16 * n, 1)
        gains = np.minimum([g / red, 1., g / blue], 4.)
        # A channel-balance proxy, not a rendering or a neutral reference.
        bright = rgb[(peak >= 190) & (peak < 235)]
        gap = float("nan")
        if len(bright):
            means = ((bright - 16) * gains).clip(0, 239).mean(axis=0)
            gap = means[1] - (means[0] + means[2]) / 2
        return gains[0], gains[2], gap

    return 100 * (n - kept) / n, weight, *estimate(sums), *estimate(adjusted)


def compare(raw, limit=1000, tiles=False, awb=False):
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
    if awb:
        a[:] = left
        b[:] = right
        return white_balance(p)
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--awb", action="store_true", help="compare OV50A white balance estimates")
    mode.add_argument("--sweep", action="store_true",
                        help="compare brightness thresholds on 32x32 pixel tiles")
    args = parser.parse_args()
    w = args.width
    h = 1152 if w == 2048 else 3072
    stride = w * 5 // 4
    try:
        count, rest = divmod(args.capture.stat().st_size, h * stride)
        if not count or rest:
            parser.error("Expected complete tightly packed main RAW10 frames.")
        if args.awb:
            print("frame limit clipped_pct weight R B gap R_filtered B_filtered gap_filtered")
            for frame in range(count):
                raw = unpack(args.capture, w, h, stride, frame)
                for limit in (1000, 800):
                    result = compare(raw, limit, awb=True)
                    print(frame, limit, *(f"{v:.4f}" for v in result))
            return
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
