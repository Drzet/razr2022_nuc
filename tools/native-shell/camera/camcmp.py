#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""Compare a stock CamX sensor module with published GPL register tables.

  camcmp.py MODULE.bin INIT[+INIT2...]:MODE[+LINK...] ...

Every operand is FILE (a list of 0xADDR, 0xVALUE pairs) or FILE#ARRAY (one C
array). For each large register table of the stock file the closest candidate
is reported: how many registers agree, and the ADDRESSES that do not. Stock
values are never printed, so the output may be posted. A table's sha256 lets
two stock files be compared without exchanging them.
"""
import hashlib
import importlib.util
import os
import re
import sys

_s = importlib.util.spec_from_file_location("camfacts", os.path.join(os.path.dirname(os.path.abspath(__file__)), "camfacts.py"))
camfacts = importlib.util.module_from_spec(_s)
_s.loader.exec_module(camfacts)


def table(spec):
    path, _, name = spec.partition("#")
    with open(path, encoding="latin-1") as f:
        t = f.read()
    t = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", t, flags=re.S))
    if name:
        m = re.search(r"\b" + re.escape(name) + r"\[\]\s*=\s*\{(.*?)\n\};", t, re.S)
        if not m:
            sys.exit(f"{name} not found in {path}")
        t = m[1]
    v = [int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", t)]
    if not v or len(v) % 2:
        sys.exit(f"{spec}: not a pair list")
    return dict(zip(v[::2], v[1::2]))


def stock(m, nid):
    d = {}
    for a, vals, _, dt, _, _ in m.regs(nid):
        for i, v in enumerate(vals):
            d[a + i * (camfacts.WIDTH.get(dt, 8) // 8)] = v
    return d


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    m = camfacts.Module(a[0])
    print(os.path.basename(a[0]))
    tabs = [(n, stock(m, n)) for n in m.named("regSetting") if m.nodes[n][2]]
    init = max(tabs, key=lambda t: len(t[1]))
    cands = []
    for spec in a[1:]:
        i, _, mode = spec.partition(":")
        first, full = {}, {}
        for x in i.split("+"):
            first.update(table(x))
        full.update(first)
        for x in filter(None, mode.split("+")):
            full.update(table(x))
        label = "+".join(os.path.basename(x).split("#")[-1] for x in (mode or i).split("+"))
        cands.append((label, first, full))
    for n, t in tabs:
        if len(t) < 40:
            continue
        text = "".join(f"{k:04x}={v:x};" for k, v in sorted(t.items()))
        is_init = n == init[0]
        print(f"  table {n}{' (init)' if is_init else ''}: {len(t)} registers, sha256 {hashlib.sha256(text.encode()).hexdigest()[:16]}")
        best = None
        for label, first, full in cands:
            # The mode is judged by the state left in the sensor, init included
            s, g = (t, first) if is_init else ({**init[1], **t}, full)
            keys = set(s) & set(g)
            diff = sorted(k for k in keys if s[k] != g[k])
            score = len(diff) + len(set(s) ^ set(g))
            if best is None or score < best[0]:
                best = (score, label, len(keys) - len(diff), diff, sorted(set(s) - set(g)), sorted(set(g) - set(s)))
        _, label, same, diff, so, go = best
        short = lambda l: " ".join(f"{x:04x}" for x in l[:48]) + (" ..." if len(l) > 48 else "")
        print(f"    closest published: {label}: {same} equal, {len(diff)} different, {len(so)} only in stock, {len(go)} only published")
        for what, l in (("different", diff), ("only stock", so), ("only published", go)):
            if l:
                print(f"      {what}: {short(l)}")


main(sys.argv[1:])
