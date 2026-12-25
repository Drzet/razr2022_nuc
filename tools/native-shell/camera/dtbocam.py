#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""Print the camera wiring that the shipped DTBO image contains.

  dtbocam.py dtbo.img WORKDIR      (needs dtc)

Splits an Android DTBO table and prints pins, supply votes, clock rate, bus
and CSIPHY of each camera node. Entries with the same text are grouped.
"""
import os
import re
import struct
import subprocess
import sys

KEEP = ("cell-index", "csiphy-sd-index", "cci-master", "clock-rates", "gpios", "gpio-req-tbl-label", "regulator-names",
        "rgltr-min-voltage", "rgltr-load-current", "sensor-position-roll", "semi,cs-gpios", "reg", "status")
NODE = re.compile(r"(qcom,cam-sensor\d|qcom,actuator\d|qcom,ois\d|qcom,eeprom@\d|wl2864c@29|mclk\d_active|active_rst\d)")


def num(v):
    return " ".join(str(int(x, 16)) for x in re.findall(r"0x[0-9a-f]+", v)) if "0x" in v and '"' not in v else v


def nodes(text):
    stack, out = [], []
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"(?:[\w-]+:\s*)*([\w@,.+/-]+) \{$", line)
        if m:
            stack.append((m[1], []))
        elif line == "};" and stack:
            name, props = stack.pop()
            if props and any(NODE.search(n) for n in [s[0] for s in stack] + [name]):
                out.append("/".join([s[0] for s in stack][-1:] + [name]) + ": " + "; ".join(props))
        elif stack and (m := re.match(r"([\w,#.+-]+)(?: = (.*))?;$", line)):
            if m[1] in KEEP or (m[1] == "pins" and "gpio" in (m[2] or "")):
                stack[-1][1].append(f"{m[1]}={num(m[2] or '')}")
    return out


def main(a):
    if len(a) != 2:
        sys.exit(__doc__)
    b = open(a[0], "rb").read()
    magic, _, _, esize, n, first = struct.unpack_from(">6I", b)
    if magic != 0xd7b7ab1e:
        sys.exit("not a DTBO image")
    groups = {}
    for i in range(n):
        size, off = struct.unpack_from(">2I", b, first + i * esize)
        p = os.path.join(a[1], f"dtbo{i}.dtb")
        with open(p, "wb") as f:
            f.write(b[off:off + size])
        t = subprocess.run(["dtc", "-q", "-I", "dtb", "-O", "dts", p], check=True, capture_output=True, text=True).stdout
        groups.setdefault("\n".join(nodes(t)), []).append(i)
    for text, ids in groups.items():
        print("== DTBO entries", *ids)
        print(text or "(no camera nodes)")


main(sys.argv[1:])
