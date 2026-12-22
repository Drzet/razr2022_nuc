#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Summarise a VA-API run: which frame went in, which picture came out, when.
  va-trace.py RUN_DIR"""
import pathlib, re, sys
d = pathlib.Path(sys.argv[1]); log = (d / "vaapi/vaapi.log").read_text(errors="replace").splitlines()
h = lambda p: [l.split(",")[-1].strip() for l in p.read_text().splitlines() if l and l[0] != "#"]
a, b = h(d / "software.sha256frames"), h(d / "vaapi/vaapi.sha256frames")
print(f"--- VA trace: {len(b)}/{len(a)} frames, exact so far: {sum(x == y for x, y in zip(a, b))}")
for l in log:
    if re.search(r"decode order|display delay|CAPTURE buffers|CAPTURE layout|OUTPUT buffers|Failed|no picture for|did not arrive", l): print(l.split(": ", 1)[-1][:150])
ev, n, out, lag = [], 0, [], []
for l in log:
    if "Queue bitstream:" in l: n += 1; ev.append(f"in{n}")
    m = re.search(r"decoded CAPTURE picture ts=(\d+)", l)
    if m: t = int(m[1]); out.append(t); lag.append(n - t); ev.append(f"out{t}")
    m = re.search(r"CAPTURE buffer (\d+) \(ts (\d+), (\d+) bytes, flags (\S+)\)", l)
    if m: ev.append(f"[buf{m[1]} ts{m[2]} {m[3]}B {m[4]}]")
    if "SyncSurface: no picture" in l: ev.append("TIMEOUT")
print("fed", n, "| pictures", len(out), "| in decode order", out == sorted(out), "| largest wait in frames", max(lag, default=0))
print("never came out:", [t for t in range(1, n + 1) if t not in set(out)][:20])
print("start:", *ev[:45]); print("end:", *ev[-45:])
