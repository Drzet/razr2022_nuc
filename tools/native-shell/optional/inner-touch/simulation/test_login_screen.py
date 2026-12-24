#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""login-screen on files in the form that KWin 6.3.6 writes (outputconfigurationstore.cpp)."""
import json, subprocess, sys, tempfile
from pathlib import Path
TOOL = Path(__file__).resolve().parent.parent / "login-screen"
out = lambda i, x, p, e=True: {"enabled": e, "outputIndex": i, "priority": p, "position": {"x": x, "y": 0}}
OUTPUTS = {"name": "outputs", "data": [{"connectorName": "DSI-2", "scale": 1}, {"edidIdentifier": "X 1 2", "connectorName": "DP-1"}, {"connectorName": "DSI-1", "scale": 2}]}


def run(doc):
    with tempfile.NamedTemporaryFile("w+", suffix=".json") as f:
        f.write(doc if isinstance(doc, str) else json.dumps(doc)); f.flush()
        r = subprocess.run([sys.executable, str(TOOL), f.name], capture_output=True, text=True)
        return r.returncode, Path(f.name).read_text()


setups = [{"lidClosed": False, "outputs": o} for o in ([out(0, 0, 0)], [out(0, 0, 0), out(2, 800, 1)], [out(0, 0, 0), out(1, 800, 1), out(2, 3360, 2)])]
rc, t = run([OUTPUTS, {"name": "setups", "data": setups}])
d = json.loads(t); s = d[1]["data"]
assert rc == 0 and d[0] == OUTPUTS and s[0] == setups[0], "other parts changed"
assert s[1]["outputs"] == [out(0, 0, 1, False), out(2, 0, 0)], s[1]
assert s[2]["outputs"] == [out(0, 0, 2, False), out(1, 0, 1), out(2, 2560, 0)], s[2]
for bad in ("{", "[]", [OUTPUTS, {"name": "setups", "data": setups[:1]}]):
    rc, t = run(bad)
    assert rc and t == (bad if isinstance(bad, str) else json.dumps(bad)), "changed although it does not fit"
print("ok: inner alone, inner with a monitor, cover alone untouched, damaged files untouched")
