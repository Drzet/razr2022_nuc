#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Oneli +oneli9. Close Snapshot. stdout is a private ZIP, stderr is text."""
import io
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib

import numpy as np


def png(rgb):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    h, w, _ = rgb.shape
    rows = b"".join(b"\0" + row.tobytes() for row in rgb)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 2)) + chunk(b"IEND", b""))


def measure(rgb):
    # Average 2x2 before measuring edges to reduce noise and Bayer-grid influence.
    g = rgb[:, :, 1].astype(np.float32).reshape(180, 2, 320, 2).mean((1, 3))
    light = g.mean()
    dx = np.diff(g, axis=1)
    dy = np.diff(g, axis=0)
    return (float(1000 * ((dx*dx).mean() + (dy*dy).mean()) / max(1, light)**2),
            float(light), float((rgb[:, :, 1] >= 253).mean() * 100))


def capture(folder, camera):
    cmd = ["timeout", "-k", "3", "22", "cam", "-c", camera, "-s",
           "width=1920,height=1080,pixelformat=XRGB8888", "--strict-formats",
           "-C210", "--file=" + str(folder / "frame-#.bin")]
    env = dict(os.environ, LIBCAMERA_LOG_NO_COLOR="1", LIBCAMERA_LOG_LEVELS="SimplePipeline:DEBUG")
    if "ONELI_FIXED_FOCUS" in env or "LIBCAMERA_IPA_CONFIG_PATH" in env:
        sys.exit("STOP: focus override active")
    samples = []
    log = folder / "cam.log"
    with log.open("w") as out, subprocess.Popen(cmd, env=env, stdout=out, stderr=out) as proc:
        while True:
            done = proc.poll() is not None
            paths = sorted(folder.glob("frame-*.bin"), key=lambda f: int(f.stem.rsplit("-", 1)[-1]))
            for f in paths if done else paths[:-1]:
                if f.stat().st_size != 1920 * 1080 * 4:
                    sys.exit("STOP: incomplete frame")
                with f.open("rb") as src:
                    src.seek(360 * 1920 * 4)
                    rows = np.fromfile(src, np.uint8, 360 * 1920 * 4).reshape(360, 1920, 4)
                f.unlink()
                crop = rows[:, 640:1280, 2::-1].copy()
                samples.append((measure(crop), crop))
            if done:
                break
            time.sleep(0.015)
    lines = log.read_text(errors="replace").splitlines()
    events = [line for line in lines if "Oneli AF" in line or "Lens at " in line]
    print(*events, sep="\n", file=sys.stderr)
    if proc.returncode or len(samples) != 210 or not any("AF started" in x for x in events):
        print(*lines[-6:], sep="\n", file=sys.stderr)
        sys.exit(f"STOP: {len(samples)} frames, cam exit {proc.returncode}")
    return samples, events


def report(samples, events):
    scores = np.array([s for s, _ in samples])
    # Use the middle frame of the strongest consecutive five-frame window.
    windows = np.lib.stride_tricks.sliding_window_view(scores[:, 0], 5)
    best = int(np.median(windows[18:-15], axis=1).argmax()) + 20
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("focus.log", "\n".join(events))
        z.writestr("scores.csv", "frame,edge,green,green_ge253_percent\n" +
                   "".join(f"{i+1},{a:.4f},{b:.2f},{c:.2f}\n" for i, (a,b,c) in enumerate(scores)))
        for label, i in [("start", 12), ("best-window", best), ("end", len(samples)-5)]:
            a, b, c = np.median(scores[i-2:i+3], axis=0)
            print(f"{label} frame {i+1} edge {a:.3f} green {b:.1f} near-limit {c:.1f}%",
                  file=sys.stderr)
            z.writestr(label + ".png", png(samples[i][1]))
    sys.stdout.buffer.write(data.getvalue())


if __name__ == "__main__":
    version = subprocess.check_output(["dpkg-query", "-W", "-f=${Version}", "libcamera0.4"], text=True)
    if version.strip() != "0.4.0-7+oneli9":
        sys.exit("STOP: expected +oneli9")
    if shutil.disk_usage("/dev/shm").free < 256 * 1024**2:
        sys.exit("STOP: insufficient temporary space")
    with tempfile.TemporaryDirectory(dir="/dev/shm") as d:
        result = capture(Path(d), "/base/soc@0/cci@ac15000/i2c-bus@1/camera@10")
    report(*result)
