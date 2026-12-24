#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One JSON line for the cover screen widget. Read-only, no root needed.

Load, memory, network and chip temperature are read live. Batteries, surface
estimate and real clocks come from the newest line of the two monitoring logs,
because the flip gauge must have one reader only. A log line that is old or
from another boot is left out, so the widget shows "--" and never an old value.
With --slow it also reads the main battery and the USB input voltage (ADSP requests).
The USB current is left out on purpose: the phone reports far too little, see
docs/handoffs/oneli-cover-hwinfo.md.
"""
import json, os, sys, time
from pathlib import Path

ROOT = Path(os.environ.get("HWINFO_ROOT", "/"))
FRESH = 35  # both logs write every 10 s


def text(p):
    try:
        return (ROOT / p).read_text().strip()
    except (OSError, ValueError):
        return ""


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def last(folder, uptime):
    """Newest complete line of a log as a dict, or {} if it is not from now."""
    try:
        p = max((ROOT / folder).glob("*.csv"))
        with p.open("rb") as f:
            head = f.readline().decode().strip().split(",")
            f.seek(max(f.tell(), p.stat().st_size - 4096))
            body = f.read().decode(errors="replace")
    except (OSError, ValueError):
        return {}
    lines = body[:body.rfind("\n") + 1].splitlines()
    if not lines:
        return {}
    import csv
    r = dict(zip(head, next(csv.reader(lines[-1:]))))
    up = num(r.get("uptime_s"))
    try:
        wall = time.time() - time.mktime(time.strptime(r["time"], "%Y-%m-%dT%H:%M:%S"))
    except (KeyError, ValueError):
        return {}
    return r if up is not None and -2 <= uptime - up <= FRESH and abs(wall) <= FRESH + 5 else {}


def main():
    up = num((text("proc/uptime").split() or [None])[0]) or 0
    out = {"uptime": round(up), "t": time.monotonic()}
    # Load: idle and total per core, the widget takes the difference.
    out["cpu"] = []
    for l in text("proc/stat").splitlines():
        f = l.split()
        if f and f[0].startswith("cpu"):
            v = [int(x) for x in f[1:9]]
            out["cpu"].append([v[3] + v[4], sum(v)])
    m = dict(l.split(":", 1) for l in text("proc/meminfo").splitlines() if ":" in l)
    kb = lambda k: int(m[k].split()[0]) if k in m else 0
    out["mem"] = [(kb("MemTotal") - kb("MemAvailable")) / 1048576, kb("MemTotal") / 1048576]
    s = os.statvfs(ROOT)
    out["disk"] = [(s.f_blocks - s.f_bfree) * s.f_frsize / 2 ** 30, s.f_blocks * s.f_frsize / 2 ** 30]
    route = [l.split() for l in text("proc/net/route").splitlines()[1:]]
    route = sorted((int(r[6]), r[0]) for r in route if len(r) > 7 and r[1] == "00000000" and r[7] == "00000000")
    if route:
        n = route[0][1]
        out["net"] = [n] + [num(text("sys/class/net/%s/statistics/%s_bytes" % (n, d))) for d in ("rx", "tx")]
    hot = {"cpu": [], "gpu": []}
    for z in (ROOT / "sys/class/thermal").glob("thermal_zone*"):
        k = text(z.relative_to(ROOT) / "type")[:3]
        if k in hot:
            v = num(text(z.relative_to(ROOT) / "temp"))
            if v is not None and -40000 <= v <= 150000:
                hot[k].append(v / 1000)
    out["temp"] = {k: max(v) if v else None for k, v in hot.items()}
    f, h = last("var/log/oneli-flip", up), last("var/log/oneli-heat", up)
    out["flip"] = {k: num(f.get("flip_" + k)) for k in ("c", "ma", "pct")}
    out["main"] = {k: num(f.get("main_" + k)) for k in ("c", "ma")}
    out["surface"] = num(h.get("surface_c"))
    out["clock"] = [{"real": num(h.get(c + "_real")), "max": num(h.get(c + "_max")), "cap": num(h.get(c + "_cap")),
                     "events": num(h.get(c + "_events"))} for c in ("cpu0", "cpu4", "cpu7")]
    out["gpu"] = {"real": num(h.get("gpu_real")), "busy": num(h.get("gpu_busy"))}
    out["logs"] = [bool(f), bool(h)]
    if "--slow" in sys.argv:
        b = "sys/class/power_supply/qcom-battmgr-bat/"
        u = "sys/class/power_supply/qcom-battmgr-usb/"
        v, i, on = num(text(b + "voltage_now")), num(text(b + "current_now")), num(text(u + "online"))
        uv = num(text(u + "voltage_now"))
        out["battery"] = {"pct": num(text(b + "capacity")), "v": v and v / 1e6, "a": None if i is None else i / 1e6,
                          "usb": None if on is None else on > 0, "usb_v": uv and uv / 1e6}
    print(json.dumps(out))


main()
