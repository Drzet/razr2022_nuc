#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""Check what the camera patches do to the supplies they share.

  rails.py BASE.dts CANDIDATE.dts     (from dtc -I dtb -O dts)

Fails if the candidate changes a limit or mode of a shared rail, removes a
user, or if a rail would have the cameras as its only Linux user: then closing
the camera would withdraw Linux's vote while other hardware may depend on it.
Offline: requests in the device tree, not measurements.
"""
import re
import sys

RAILS = ("oneli-bobc-from-variable-bplus", "oneli-s12b-radio-rf-ufs", "oneli-l5b-ufs-phy", "oneli-l10c-ufs-pll")


def parse(path):
    root = cur = {"name": "", "props": {}, "kids": [], "up": None}
    for line in open(path):
        line = line.strip()
        if m := re.match(r"(?:[\w-]+:\s*)*([\w@,.+/-]+) \{$", line):
            node = {"name": m[1], "props": {}, "kids": [], "up": cur}
            cur["kids"].append(node)
            cur = node
        elif line == "};":
            cur = cur["up"] or cur
        elif m := re.match(r"([\w,#.+-]+)(?: = (.*))?;$", line):
            cur["props"][m[1]] = m[2] or ""
    return root


def walk(n, path=""):
    p = f"{path}/{n['name']}" if n["name"] not in ("", "/") else path
    yield p, n
    for k in n["kids"]:
        yield from walk(k, p)


cells = lambda v: [int(x, 16) for x in re.findall(r"0x[0-9a-f]+", v or "")]
usable = lambda n: n is None or (n["props"].get("status", '"okay"') in ('"okay"', '"ok"') and usable(n["up"]))
camera = lambda s: re.search(r"/(isp|camera|cam|actuator|regulator@29|regulator-oneli-cam)[^/]*:", s) is not None


def rail(root, name):
    nodes = [(p, n) for p, n in walk(root)]
    r = next(n for _, n in nodes if n["props"].get("regulator-name") == f'"{name}"')
    limits = {k: v for k, v in r["props"].items() if k.startswith("regulator-") or k == "status"}
    ph = cells(r["props"].get("phandle"))
    users = {f"{p}:{k}" for p, n in nodes for k, v in n["props"].items() if k.endswith("-supply") and cells(v)[:1] == ph and usable(n)}
    return limits, users


def main(a):
    if len(a) != 2:
        sys.exit(__doc__)
    base, cand = map(parse, a)
    bad = []
    for name in RAILS:
        l0, u0 = rail(base, name)
        l1, u1 = rail(cand, name)
        print(f"{name}: {cells(l1['regulator-min-microvolt'])[0] / 1e6:.3f} to {cells(l1['regulator-max-microvolt'])[0] / 1e6:.3f} V")
        for u in sorted(u0):
            print("    already " + u.rsplit("/", 1)[-1])
        for u in sorted(u1 - u0):
            print("    camera  " + u.rsplit("/", 1)[-1])
            if not camera(u):
                bad.append(f"{name}: new user is not a camera part: {u}")
        if l0 != l1:
            bad.append(f"{name}: limits changed")
        if u0 - u1:
            bad.append(f"{name}: lost {sorted(u0 - u1)}")
        if not [u for u in u1 if not camera(u)]:
            bad.append(f"{name}: only the cameras hold this rail")
    print("\n".join("FAIL " + b for b in bad) or "PASS: limits unchanged, every shared rail keeps its earlier users")
    return bool(bad)


sys.exit(main(sys.argv[1:]))
