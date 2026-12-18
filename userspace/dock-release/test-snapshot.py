#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

script = Path(__file__).with_name("dp-snapshot")
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    def put(name, data):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data)
    def snap(phase):
        return subprocess.run(["sh", str(script), "--fixture", tmp, phase], capture_output=True, text=True, check=False)
    put("release", "7.3.0-rc6-dpdiag-g6ae444199945\n")
    put("proc/uptime", "23.45 31.67\n")
    put("sys/class/drm/card2-DP-4/status", "connected\n")
    put("sys/class/drm/card2-DP-4/modes", "1280x720\n")
    put("sys/class/drm/card2-DP-4/edid", "SYNTHETIC_SERIAL_NEVER_EXPORT")
    put("sys/class/typec/port1/data_role", "[device] host\n")
    put("sys/class/usb_role/test/role", "device\n")
    put("sys/class/net/enx0/statistics/tx_bytes", "200\n")
    put("sys/class/remoteproc/remoteproc7/state", "offline\n")
    put("dmesg", "oneli-dp probe caps=2\nUSB SerialNumber: OMIT\n")
    r = snap("initial")
    assert r.returncode == 0 and all(x in r.stdout for x in ["card2-DP-4","1280x720","edid_sha256=","[device] host","role=device","tx_bytes=200","state=offline","oneli-dp probe"])
    assert "SYNTHETIC_SERIAL_NEVER_EXPORT" not in r.stdout and "USB SerialNumber" not in r.stdout and "1920x1080" not in r.stdout
    put("sys/class/drm/card2-DP-4/modes", "1280x720\n1920x1080\n")
    put("sys/class/typec/port1/data_role", "device [host]\n")
    put("sys/class/usb_role/test/role", "host\n")
    r = snap("after-detect")
    assert r.returncode == 0 and "1920x1080" in r.stdout and "role=host" in r.stdout
    put("sys/class/drm/card2-DP-4/status", "disconnected\n")
    put("sys/class/usb_role/test/role", "device\n")
    put("sys/class/net/enx0/statistics/tx_bytes", "4096\n")
    assert "status=disconnected" in snap("teardown").stdout
    assert "tx_bytes=4096" in snap("return").stdout
    assert snap("wrong").returncode == 2
    put("release", "7.3.0-rc6-dpdiag-old\n")
    r = snap("initial")
    assert r.returncode == 3 and "RELEASE_MISMATCH" in r.stdout and "connector=" not in r.stdout
    print("SNAPSHOT_FIXTURES_PASS initial/reprobe, stale role, disconnect, network counters, remoteproc, missing inputs, release mismatch, redaction")
