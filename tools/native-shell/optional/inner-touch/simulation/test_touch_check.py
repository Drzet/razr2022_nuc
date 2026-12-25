#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""touch-check taps, fed with invented fingers: right way, turned, swapped, stuck, missing."""
import os, struct, subprocess, sys, tempfile, threading
from pathlib import Path
TOOL = Path(__file__).resolve().parent.parent / "touch-check"
SPOTS = [(.1, .05), (.9, .05), (.9, .95), (.1, .95), (.5, .5)]


def report(*ev):
    return b"".join(struct.pack("llHHi", 0, 0, *e) for e in ev + ((0, 0, 0),))


def down(slot, x, y, n):
    return report((3, 0x2F, slot), (3, 0x39, n), (3, 0x35, int(x * 8639)), (3, 0x36, int(y * 19199)))


def up(slot):
    return report((3, 0x2F, slot), (3, 0x39, -1))


def run(turn, stuck=False, two=True, seconds="2"):
    out = b"".join(down(0, *turn(x, y), i) + (b"" if stuck and i == 2 else up(0)) for i, (x, y) in enumerate(SPOTS))
    if two:
        out += down(0, .2, .2, 8) + down(1, .7, .7, 9) + up(0) + up(1)
    with tempfile.TemporaryDirectory() as d:
        p = d + "/ev"
        os.mkfifo(p)
        keep = os.open(p, os.O_RDWR)
        threading.Thread(target=os.write, args=(keep, out)).start()
        r = subprocess.run([sys.executable, str(TOOL), "taps", seconds, p], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        os.close(keep)
    return r.returncode, r.stdout.strip().split("\n")[-1]


for name, want, got in [
        ("right way", (0, "PASS"), run(lambda x, y: (x, y))),
        ("turned by 180", (1, "touchscreen-inverted-x, touchscreen-inverted-y"), run(lambda x, y: (1 - x, 1 - y))),
        ("mirrored", (1, "wrong: touchscreen-inverted-x"), run(lambda x, y: (1 - x, y))),
        ("axes swapped", (1, "touchscreen-swapped-x-y"), run(lambda x, y: (y, x))),
        ("always the middle", (1, "do not fit"), run(lambda x, y: (.5, .5))),
        ("one finger only", (1, "two fingers not seen"), run(lambda x, y: (x, y), two=False)),
        ("not released", (1, "RESULT"), run(lambda x, y: (x, y), stuck=True, two=False))]:
    ok = got[0] == want[0] and want[1] in got[1]
    print("%-18s %s  %s" % (name, "ok" if ok else "FAILED", got[1]))
    if not ok:
        sys.exit(1)
