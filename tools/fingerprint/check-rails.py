#!/usr/bin/env python3
"""Print what each PM8350C/PM8350 rail in a decompiled Oneli DTB shares, and
fail if the fingerprint supply is not the one Motorola describes.

  check-rails.py oneli.dts     (from dtc -I dtb -O dts)

Offline only. Voltages are device tree limits rounded to the PMIC grid as the
kernel does it. They are requests, not measurements.
"""
import re, sys

def parse(text):
    root = cur = {"name": "/", "props": {}, "kids": [], "up": None}
    for line in text.splitlines():
        line = line.strip()
        if m := re.match(r"(?:[\w-]+:\s*)*([\w@,.+/-]+) \{$", line):
            node = {"name": m[1], "props": {}, "kids": [], "up": cur}
            cur["kids"].append(node); cur = node
        elif line == "};":
            cur = cur["up"] or cur
        elif m := re.match(r"([\w,#.+-]+)(?: = (.*))?;$", line):
            cur["props"][m[1]] = m[2] or ""
    return root

def walk(n):
    yield n
    for k in n["kids"]:
        yield from walk(k)

cells = lambda v: [int(x, 16) for x in re.findall(r"0x[0-9a-f]+", v or "")]
uv = lambda n, k: (cells(n["props"].get("regulator-%s-microvolt" % k)) or [0])[0]
grid = lambda v, base, step: base + -(-(v - base) // step) * step

root = parse(open(sys.argv[1]).read())
nodes = list(walk(root))
by_name = {n["props"].get("regulator-name", "").strip('"'): n for n in nodes}
l9c, bob = by_name["oneli-l9c-fingerprint"], by_name["oneli-bobc-from-variable-bplus"]
users = lambda reg: sorted(n["name"] + ":" + p for n in nodes for p, v in n["props"].items()
                           if p.endswith("-supply") and cells(v)[:1] == cells(reg["props"].get("phandle")))
lset, bset = grid(uv(l9c, "min"), 1504000, 8000), grid(uv(bob, "min"), 3000000, 32000)
print("L9C request %d uV, users: %s" % (lset, users(l9c)))
print("BOB request %d uV, users: %s" % (bset, users(bob)))
print("nominal L9C headroom %d uV (stock initial votes: %d uV)" % (bset - lset, 3296000 - 3300000))
assert (uv(l9c, "min"), uv(l9c, "max")) == (3300000, 3308000) and lset <= 3308000
assert users(l9c) == ["fingerprint:vdd-supply"], "L9C has another consumer"
assert bset >= 3008000 and bset <= 3960000, "BOB outside the stock range"
