#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""oneli-screens on an invented phone, files in the form that KWin 6.3.6 writes."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
TOOL = Path(__file__).resolve().parent.parent / "oneli-screens"
SDDM, USER = "var/lib/sddm/.config/kwinoutputconfig.json", "home/zet/.config/kwinoutputconfig.json"
pos = lambda i, x, p, e=True: {"enabled": e, "outputIndex": i, "position": {"x": x, "y": 0}, "priority": p}


def cover(extra=False):
    o = [{"connectorName": "DP-1", "edidHash": "aa", "edidIdentifier": "M 1 2", "scale": 1, "transform": "Normal"},
         {"connectorName": "DSI-1", "mode": {"width": 800, "height": 573, "refreshRate": 60000}, "scale": 1.65, "transform": "Rotated180"}]
    s = [{"lidClosed": False, "outputs": [pos(0, 0, 0)]}, {"lidClosed": False, "outputs": [pos(1, 0, 0)]}, {"lidClosed": False, "outputs": [pos(1, 0, 0), pos(0, 485, 1)]}]
    if extra:       # left over from a trial
        o.append({"connectorName": "DSI-2", "scale": 1.6, "transform": "Rotated180"})
        s.append({"lidClosed": False, "outputs": [pos(1, 0, 0), pos(2, 655, 1)]})
    return [{"name": "outputs", "data": o}, {"name": "setups", "data": s}]


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    size = lambda s: (t / "sys/class/drm/card0-DSI-1/modes").write_text(s + "\n")
    run = lambda c: subprocess.run([sys.executable, str(TOOL), c], env={**os.environ, "ROOT": str(t)}, capture_output=True, text=True)
    for d in ("sys/class/drm/card0-DSI-1", "var/lib/sddm/.config", "home/zet/.config", "etc/systemd/system"):
        (t / d).mkdir(parents=True)
    first = {SDDM: json.dumps(cover(True)), USER: json.dumps(cover())}
    for f, c in first.items():
        (t / f).write_text(c)
    os.chmod(t / USER, 0o600)
    text = lambda: {f: (t / f).read_text() for f in first}
    size("1080x2400"); assert run("install").returncode, "installs only under cover3"
    size("800x573"); assert run("install").returncode == 0 and text() == first
    assert run("install").returncode, "twice"
    assert run("boot").returncode == 0 and text() == first, "cover3 again: nothing changes"
    size("1080x2400"); r = run("boot"); assert r.returncode == 0, r.stderr
    for f in first:
        d = {p["name"]: p["data"] for p in json.loads((t / f).read_text())}
        name = [o["connectorName"] for o in d["outputs"]]
        a, b = d["outputs"][name.index("DSI-1")], d["outputs"][name.index("DSI-2")]
        assert name.count("DSI-2") == 1 and a["transform"] == "Normal" and "mode" not in a and a["scale"] == 1.65
        assert b["transform"] == "Rotated180" and b["mode"]["width"] == 800
        see = [sorted((name[o["outputIndex"]], o["enabled"]) for o in s["outputs"]) for s in d["setups"]]
        assert [("DSI-1", True), ("DSI-2", False)] in see and [("DP-1", True), ("DSI-1", True), ("DSI-2", False)] in see and [("DP-1", True)] in see, see
        assert len({str(s) for s in see}) == len(see), "one layout per set of screens"
        assert all(sorted(o["priority"] for o in s["outputs"]) == list(range(len(s["outputs"]))) for s in d["setups"])
    assert (t / USER).stat().st_mode & 0o777 == 0o600
    (t / USER).write_text(own := '{"changed": "in KDE"}')
    size("800x573"); run("boot"); assert text() == first, "cover3 has its own layout back"
    size("1080x2400"); run("boot"); assert (t / USER).read_text() == own, "and the change made in KDE is kept"
    size("640x480"); run("boot"); assert (t / USER).read_text() == own, "unknown screen: nothing"
    panels = t / "home/zet/.config/plasmashellrc"; rule = t / "run/udev/rules.d/61-oneli-cover-touch.rules"
    size("800x573"); run("boot"); panels.write_text("cover"); rule.unlink(); run("boot"); assert not rule.exists(), "cover3 keeps its touch"
    size("1080x2400"); run("boot"); assert panels.read_text() == "cover" and 'inhibited}="1"' in rule.read_text()
    panels.write_text("inner"); size("800x573"); run("boot"); assert panels.read_text() == "cover"
    size("1080x2400"); run("boot"); assert panels.read_text() == "inner", "panels per kernel"
    on = subprocess.run([sys.executable, str(TOOL), "cover-touch", "on"], env={**os.environ, "ROOT": str(t)}); run("boot"); assert on.returncode == 0 and 'inhibited}="0"' in rule.read_text()
    assert run("remove").returncode == 0 and text() == first and panels.read_text() == "cover" and not rule.exists()
    assert not any((t / p).exists() for p in ("var/lib/oneli-screens", "etc/systemd/system/oneli-screens.service", "usr/local/sbin/oneli-screens"))
    size("800x573"); (t / USER).write_text("{"); run("install"); size("1080x2400"); r = run("boot")
    assert r.returncode == 0 and (t / USER).read_text() == "{" and "left as it is" in r.stdout, "damaged file"
print("ok: both layouts, panels and cover touch, changes kept per kernel, trial leftovers, damaged file, removed without a trace")
