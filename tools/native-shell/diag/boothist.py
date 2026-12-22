#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One line per start, in the phone's own order. Offline, read-only.

  boothist.py boots.txt journal.json.gz

boots.txt is `journalctl --list-boots`; the journal is the JSON export.
Each start writes the next ramdisk log slot (kmsg.0-5), so a skipped slot is a
start that reached the ramdisk but left no journal. Counts are modulo 6.
sig15: init's reboot handler ran in a leftover child at the handoff.
"""
import gzip, json, re, sys

def main(order, journal):
    ids = [m.group(1) for m in (re.search(r"\b([0-9a-f]{32})\b", l) for l in open(order)) if m]
    b = {i: {"slot": None, "sig": False, "end": "none", "mods": "-", "last": 0.0} for i in ids}
    with (gzip.open if journal.endswith(".gz") else open)(journal, "rt", errors="replace") as f:
        for line in f:
            try: e = json.loads(line)
            except ValueError: continue
            r, m = b.get(e.get("_BOOT_ID")), e.get("MESSAGE")
            if r is None or not isinstance(m, str): continue
            t = e.get("_SOURCE_BOOTTIME_TIMESTAMP") or e.get("_SOURCE_MONOTONIC_TIMESTAMP") or e.get("__MONOTONIC_TIMESTAMP")
            if t: r["last"] = max(r["last"], int(t) / 1e6)
            x = re.search(r"ramdisk log -> \S*kmsg\.(\d)", m)
            if x: r["slot"] = int(x.group(1))
            if "signal 15, reboot" in m: r["sig"] = True
            x = re.search(r"full set kept \((\d+)\)|(boot subset only)", m)
            if x: r["mods"] = x.group(1) or "subset"
            x = re.search(r"Reached target (reboot|poweroff)\.target", m)
            if x: r["end"] = x.group(1)
    print(" idx boot     after     slot missed sig15 modules   last_s end")
    prev, tab = None, {}
    for n, i in enumerate(ids):
        r = b[i]; known = prev and prev["slot"] is not None and r["slot"] is not None
        miss = (r["slot"] - prev["slot"] - 1) % 6 if known else None
        after = prev["end"] if prev else "?"
        if miss is not None:
            k = tab.setdefault(after, [0, 0, 0, 0]); k[0] += 1; k[1] += miss > 0; k[2] += miss; k[3] += r["sig"]
        print("%4d %s %-9s %4s %6s %5s %7s %8.1f %s" % (n - len(ids) + 1, i[:8], after, "-" if r["slot"] is None else r["slot"],
              "-" if miss is None else miss, "YES" if r["sig"] else "no", r["mods"], r["last"], r["end"]))
        prev = r
    print("\nprevious end   starts  with missed  missed total  sig15")
    for k, v in sorted(tab.items()): print("%-13s %7d %12d %13d %6d" % (k, *v))

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
