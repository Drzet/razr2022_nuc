#!/usr/bin/env python3
"""Explain the difference between the software and hardware stills.
  compare-stills.py [RUN_DIR ...]   default: the newest run of each browser"""
import json, pathlib, re, sys
def newest(b):
    r = [p for p in pathlib.Path(".").glob(b + "-*") if (p / "comparison.json").exists()]
    return [max(r, key=lambda p: p.stat().st_mtime)] if r else []
def mean(v): return sum(v) / len(v)
def fit(x, y):
    a, b = mean(x), mean(y); d = sum((i - a) ** 2 for i in x)
    k = sum((i - a) * (j - b) for i, j in zip(x, y)) / d if d else 0
    return k, b - k * a, mean([abs(k * i + b - k * a - j) for i, j in zip(x, y)])
for d in [pathlib.Path(a) for a in sys.argv[1:]] or newest("firefox") + newest("vivaldi"):
    s, h = (json.loads((d / m / "result.json").read_text())["samples"] for m in ("software", "hardware"))
    print("==", d)
    for t in sorted(s.keys() & h.keys(), key=float):
        a, b = s[t], h[t]
        rgb = lambda v: "/".join(f"{mean(v[c::3]):.0f}" for c in range(3))
        flat = max(max(b[c::3]) - min(b[c::3]) for c in range(3)) < 4
        print(f"{t}s software RGB {rgb(a)}  hardware RGB {rgb(b)}" + ("  HARDWARE STILL IS ONE FLAT COLOUR" if flat else ""))
    k = sorted(s.keys() & h.keys(), key=float)
    for c, n in enumerate("RGB"):
        x = [v for t in k for v in s[t][c::3]]; y = [v for t in k for v in h[t][c::3]]
        print(n, "hardware = %.3f x software %+.1f, left over %.1f" % fit(x, y))
    log = (d / "hardware/browser.log").read_text(errors="replace").splitlines()
    seen = []
    for l in log:
        if re.search(r"fail|error|not supported|unsupported|dmabuf|modifier|EGL|fallback|colou?r", l, re.I) and "Oneli:" not in l:
            m = re.sub(r"^\S+ \[\d+\] |\[[^\]]*\]:? ?|0x[0-9a-f]+|\d+", "", l)[:60]
            if m not in seen: seen.append(m); print("log:", l[:230])
        if len(seen) > 14: break
