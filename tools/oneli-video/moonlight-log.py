#!/usr/bin/env python3
"""Summarise the decoder test Moonlight runs at startup (stderr log)."""
import re, sys
t = open(sys.argv[1], errors="replace").read()
keep = r"VAAPI driver|VAAPI accelerated renderer|Test decode|decoder chosen|Using \w+ renderer|Failed to find ANY|Iris Decoder|Trying .*decoder|indirect rendering|EGL.*(fail|error)|Failed to initialize VAAPI"
seen = []
for l in t.splitlines():
    if re.search(keep, l):
        l = re.sub(r"^\d\d:\d\d:\d\d( - )?", "", l).strip()[:150]
        if l not in seen: seen.append(l)
for l in seen[:25]: print(" ", l)
n = t.count("Oneli: decoded CAPTURE picture")
codecs = sorted({c.upper() for c in re.findall(r"\b(h264|hevc|av1)\b", t, re.I)})
print("codecs named in the log:", ", ".join(codecs) or "none", "| chip pictures", n)
# The successful hardware pass: VA-API renderer, then a good test decode before the next choice.
ok = bool(re.search(r"Using VAAPI accelerated renderer(?:(?!decoder chosen|Test decode failed).)*Test decode successful", t, re.S))
print("RESULT:", "PASS, Moonlight's own test decoded on the video chip" if ok and n else "CHECK, no complete chip decode in the log: " + sys.argv[1])
