# SPDX-License-Identifier: GPL-2.0-only
"""Offline fixture: no actual /proc, /sys, dmesg or USB access."""
from pathlib import Path
import subprocess
import tempfile

watch = Path(__file__).resolve().parents[1] / "dp-role-watch"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    def put(path, content):
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    (root / "run").mkdir()
    (root / "sys/class/typec/port0-partner").mkdir(parents=True)
    for path, content in {
        "sys/class/typec/port0/data_role": "device [host]\n",
        "sys/class/typec/port0/power_role": "[sink] source\n",
        "sys/class/typec/port0/orientation": "reverse\n",
        "sys/class/usb_role/dwc3/role": "host\n",
        "sys/class/udc/dwc3/state": "not attached\n",
        "sys/class/drm/card0-DP-1/status": "connected\n",
        "sys/bus/usb/devices/1-1/idVendor": "0bda\n",
        "sys/bus/usb/devices/1-1/idProduct": "8153\n",
        "sys/class/net/eth0/operstate": "up\n",
        "proc/uptime": "123.45 456.78\n",
        "proc/dynamic_debug/control": "test =p oneli-ucsi\n",
        "dmesg": "[ 1.0] oneli-ucsi notify-rx len=24 raw=00000002\n[ 1.1] USB SerialNumber: TEST_OMIT\n[ 2.0] USB disconnect, device number 2\n",
    }.items():
        put(path, content)
    def run(duration, tag):
        return subprocess.run(["sh", str(watch), "--fixture", str(root), str(duration), tag], capture_output=True, text=True)
    assert run(2, "valid").returncode == 0
    out = root / "run/usb-role-valid"
    log = (out / "state.log").read_text()
    for s in ("partner=1", "device [host]", "power=[sink]", "orientation=reverse", "usb_role:dwc3=host", "usb:1-1=0bda:8153", "dp:card0-DP-1=connected", "net:eth0=up", "end"):
        assert s in log, s
    assert "TEST_OMIT" not in (out / "final-kernel.log").read_text()
    assert "USB disconnect" in (out / "final-kernel.log").read_text()
    assert "oneli-ucsi" in (out / "initial-sites.txt").read_text()
    for args in ((0, "reject"), (601, "reject"), (1, "../reject"), (1, "valid")):
        assert run(*args).returncode != 0
    (root / "sys/class/typec/port0/data_role").unlink()
    (root / "proc/dynamic_debug/control").unlink()
    (root / "dmesg").unlink()
    assert run(1, "missing").returncode == 0
    out = root / "run/usb-role-missing"
    assert "port0 partner" not in (out / "state.log").read_text()
    assert "unavailable" in (out / "final-kernel.log").read_text()
    assert "unavailable" in (out / "final-sites.txt").read_text()
    put("dmesg", "[ 3.0] oneli-ucsi test\n" * 1501)
    assert run(1, "truncated").returncode == 0
    log = (root / "run/usb-role-truncated/final-kernel.log").read_text()
    assert "TRUNCATED" in log and log.count("oneli-ucsi") == 1500
    print("PASS sampler state, redaction, duration/path/overwrite rejection, missing inputs and truncation")
