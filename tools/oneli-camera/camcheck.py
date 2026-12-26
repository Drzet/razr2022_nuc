#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Accept or reject a capture. Exit status 0 only for a complete one.

  camcheck.py raw RAW LOG WIDTH HEIGHT STRIDE COUNT [bars]
        RAW and LOG from: v4l2-ctl --verbose --stream-mmap=4 --stream-to=RAW
  camcheck.py cam LOG STREAM_BYTES COUNT MIN_FPS [FRAME_FILE...]
        LOG from: cam --strict-formats -C COUNT
  camcheck.py sharp RAW WIDTH HEIGHT STRIDE
        one number for the sharpness of the middle of the last frame
  camcheck.py png XRGB8888_FILE WIDTH HEIGHT OUT.png
        a libcamera frame as a picture

Byte counts cannot show a cut-off frame here: the kernel's camss driver marks
every buffer as full before the hardware writes to it. So the raw check looks
at the content. A row that is all zero was never written (sensor black is 64),
and a row equal to the same row of an earlier frame is left over from the
buffer's last use (sensor noise never repeats a row).
"""
import os
import re
import sys

import numpy as np

BUFFERS = 4


def fail(errors):
    for e in errors:
        print("REJECT: " + e)
    sys.exit(1 if errors else 0)


def sequence(seqs, errors):
    gaps = [(a, b) for a, b in zip(seqs, seqs[1:]) if b != a + 1]
    if gaps:
        errors.append(f"sequence jumps {gaps[:4]}: frames were lost or repeated")


def raw(a):
    path, log, w, h, stride, count = a[0], a[1], *map(int, a[2:6])
    bars = a[6:] == ["bars"]
    errors, size = [], stride * h
    with open(log, errors="replace") as f:
        text = f.read()
    got = re.findall(r"cap dqbuf:\s*\d+ seq:\s*(\d+) bytesused: (\d+)(.*)", text)
    if len(got) != count:
        errors.append(f"{len(got)} frames reported, {count} requested")
    if any("error" in g[2] for g in got):
        errors.append("the driver flagged a frame as faulty")
    if any(int(g[1]) != size for g in got):
        errors.append(f"frame sizes {sorted({int(g[1]) for g in got})}, expected {size}")
    if re.search(r"select timeout|failed|error:|EIO|Broken pipe", text):
        errors.append("v4l2-ctl reported: " + re.search(r".*(select timeout|failed|error:|EIO|Broken pipe).*", text)[0].strip()[-120:])
    sequence([int(g[0]) for g in got], errors)
    if stride * 8 < w * 10:
        errors.append(f"stride {stride} is too small for {w} pixels")
    have = os.path.getsize(path) if os.path.exists(path) else 0
    if have != size * count:
        errors.append(f"file has {have} bytes, {count} complete frames need {size * count}")
        fail(errors)
    b = np.memmap(path, np.uint8, "r", shape=(count, h, stride))[:, :, : w * 5 // 4]
    for i in range(count):
        empty = np.flatnonzero(~b[i].any(axis=1))
        if empty.size:
            errors.append(f"frame {i}: {empty.size} of {h} rows were never written, from row {empty[0]}")
        if not bars:
            for k in range(1, min(i, BUFFERS) + 1):
                same = np.flatnonzero((b[i] == b[i - k]).all(axis=1))
                if same.size:
                    errors.append(f"frame {i}: {same.size} rows are identical to frame {i - k}, from row {same[0]}: old data")
                    break
    if not bars and count <= BUFFERS:
        errors.append(f"{count} frames cannot show stale data, capture more than {BUFFERS}")
    if b[-1].std() < 1:
        errors.append("the picture is uniform: no image content")
    if not errors:
        print(f"PASS: {count} complete frames of {w}x{h}, no gap, no stale or empty row")
    fail(errors)


def cam(a):
    log, size, count, minfps, frames = a[0], int(a[1]), int(a[2]), float(a[3]), a[4:]
    errors = []
    with open(log, errors="replace") as f:
        text = re.sub(r"\x1b\[[0-9;]*m", "", f.read())     # libcamera colours its log, in files too
    got = re.findall(r"^(\d+\.\d+) \(([\d.]+) fps\) \S+ seq: (\d+) bytesused: (\d+)\s*$", text, re.M)
    if re.search(r"configuration (adjusted|invalid)|disallowed by --strict", text):
        errors.append("libcamera changed or refused the requested format")
    # Warnings do not count. The main sensor has no helper in this libcamera, which
    # says "WARN IPASoft ... Failed to create camera sensor helper" and goes on.
    text = "\n".join(l for l in text.split("\n") if not re.search(r"\] +WARN ", l))
    bad = re.findall(r"^.*(?:\bERROR\b|\bFATAL\b|[Ff]ailed to|timed? ?out).*$", text, re.M)
    if bad:
        errors.append("libcamera reported: " + bad[0].strip()[-160:])
    if len(got) != count:
        errors.append(f"{len(got)} frames, {count} requested")
    if any(int(g[3]) != size for g in got):
        errors.append(f"frame sizes {sorted({int(g[3]) for g in got})}, expected {size}")
    sequence([int(g[2]) for g in got], errors)
    if len(got) > 60:       # leave out start-up and exposure settling
        t = [float(g[0]) for g in got[30:]]
        fps, worst = (len(t) - 1) / (t[-1] - t[0]), max(y - x for x, y in zip(t, t[1:]))
        print(f"average {fps:.2f} fps over {len(t)} frames, longest gap {worst * 1000:.1f} ms")
        if fps < minfps:
            errors.append(f"{fps:.2f} fps is below {minfps:g}")
    elif minfps:
        errors.append("too few frames for a frame rate")
    seen = []
    for p in frames:
        if not os.path.exists(p):
            errors.append("no picture files were written")
            continue
        b = np.fromfile(p, np.uint8)
        if b.size != size:
            errors.append(f"{os.path.basename(p)} has {b.size} bytes, expected {size}")
        elif b.reshape(-1, 4)[:, :3].std() < 1:
            errors.append(f"{os.path.basename(p)} is uniform: no image content")
        elif any(np.array_equal(b, s) for s in seen):
            errors.append(f"{os.path.basename(p)} repeats an earlier frame")
        else:
            seen.append(b)
    if not errors:
        print(f"content ok: {len(frames)} frames, going on with the timed run" if frames else f"PASS: {count} frames of {size} bytes")
    fail(errors)


def sharp(a):
    """Fine detail against brightness. Only comparable for the same scene."""
    w, h, stride = map(int, a[1:4])
    b = np.memmap(a[0], np.uint8, "r")[-stride * h:].reshape(h, stride)[:, : w * 5 // 4]
    # the high eight bits of one colour out of the middle half
    g = b.reshape(h, -1, 5)[h // 4 & ~1: h * 3 // 4: 2, :, 0:3:2].reshape(h // 4, -1).astype(np.float32)
    g = g[:, g.shape[1] // 4: g.shape[1] * 3 // 4] - 16
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    print(f"{lap.var() / max(g.mean(), 1) ** 2 * 1000:.2f}")


if len(sys.argv) == 6 and sys.argv[1] == "png":
    from rawview import png
    w, h = int(sys.argv[3]), int(sys.argv[4])
    b = np.fromfile(sys.argv[2], np.uint8).reshape(h, w, 4)[:, :, 2::-1]
    png(sys.argv[5], b)
    print("sample: mean R %.0f G %.0f B %.0f of 255" % tuple(b.reshape(-1, 3).mean(0)))
elif len(sys.argv) == 6 and sys.argv[1] == "sharp":
    sharp(sys.argv[2:])
elif len(sys.argv) >= 7 and sys.argv[1] == "raw" and len(sys.argv) in (8, 9):
    raw(sys.argv[2:])
elif len(sys.argv) >= 6 and sys.argv[1] == "cam":
    cam(sys.argv[2:])
else:
    print(__doc__)
    sys.exit(2)
