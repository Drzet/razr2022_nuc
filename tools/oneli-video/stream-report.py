#!/usr/bin/env python3
"""Summarise moonlight-stream: Moonlight's own final statistics per mode."""
import pathlib, re, subprocess, sys
d = pathlib.Path(sys.argv[1]); fps = {}; irq = {}
F = {"in": r"Incoming frame rate from network: ([\d.]+)", "shown": r"Rendering frame rate: ([\d.]+)", "lost by network %": r"dropped by your network connection: ([\d.]+)",
     "late %": r"dropped due to network jitter: ([\d.]+)", "decode ms": r"Average decoding time: ([\d.]+)", "queue ms": r"Average frame queue delay: ([\d.]+)", "host ms": r"Host processing latency min/max/average: [\d.]+/[\d.]+/([\d.]+)", "draw ms": r"Average rendering time[^:]*: ([\d.]+)"}
for m in ("hardware", "software"):
    t = (d / f"{m}.log").read_text(errors="replace"); s = t.split("Global video stats")[-1] if "Global video stats" in t else ""
    v = {k: float(x[1]) for k, r in F.items() if (x := re.search(r, s))}
    irq[m], c, hz = map(int, (d / f"{m}.count").read_text().split()); fps[m] = v
    r = re.findall(r"Renderer '(.+?)' chosen|Using ([\w ]+?) renderer", t.split("Video stream is")[-1]); r = ["/".join(dict.fromkeys(a or b for a, b in r))] if r else []; dec = sorted(set(re.findall(r"\[(h264\w*) @", t)))
    print(f"{m}: " + (", ".join(f"{k} {x:g}" for k, x in v.items()) or "NO STREAM"))
    print(f"   renderer {r[-1] if r else '?'}, decoder {'/'.join(dec) or '?'}, chip signals {irq[m]}, CPU {c / hz:.1f} s")
    if not v:
        for l in [l for l in t.splitlines() if re.search(r"Error|Warn|fail", l)][-6:]: print("   ", l[:150])
def shot(m):
    p = d / f"{m}.png"
    if not p.exists(): return None
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=64:36", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
a, b = shot("hardware"), shot("software"); diff = None
if a and b and len(a) == len(b): diff = sum(abs(x - y) for x, y in zip(a, b)) / len(a); print(f"screenshots: difference {diff:.1f} of 255, mean RGB chip {[sum(a[i::3]) // (len(a) // 3) for i in range(3)]}, CPU {[sum(b[i::3]) // (len(b) // 3) for i in range(3)]}")
else: print("screenshots: none, judge by eye")
h = fps["hardware"]; ok = bool(h) and irq["hardware"] >= 300 and h.get("shown", 0) >= 0.95 * h.get("in", 99) and (diff is None or diff < 12)
print("RESULT:", ("PASS, played on the video chip" + ("" if diff is not None else " if the picture was right")) if ok else "CHECK", "|", d)
if not ok:
    print("chip run, decoder and picture messages:"); n = {}
    for l in (d / "hardware.log").read_text(errors="replace").splitlines():
        if re.search(r"EGL|DRM|[Vv]4l2|VAAPI|iris|[Ww]arn|[Ee]rror|chosen|fail|drop|Unable", l) and not re.search(r"Executing request|audio|nal_unit_type|VUI|ALSA|Qt Warning|^Frames dropped", l):
            if m := re.match(r"\d+\.\d+ \[\d+\] \S+ (.*)", l):
                l = "driver: " + re.sub(r"\d+", "#", m[1])
                if not re.search(r"no picture|not arrive|[Ff]ailed|does not fit", l): continue
            l = re.sub(r"0x[0-9a-f]+", "", re.sub(r"^\d\d:\d\d:\d\d( - )?", "", l)).strip()[:140]; n[l] = n.get(l, 0) + 1
    rows = [f"  {c}x {l}" for l, c in n.items()]; print("\n".join(rows if len(rows) <= 45 else rows[:30] + ["  ..."] + rows[-15:]))
