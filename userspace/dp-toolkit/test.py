#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

src=pathlib.Path(__file__).resolve().parent
host=pathlib.Path(sys.argv[1]).resolve()
arm=pathlib.Path(sys.argv[2]).resolve()
def run(argv, expected=0):
    p=subprocess.run([str(a) for a in argv],capture_output=True,text=True,timeout=10)
    if p.returncode!=expected:
        raise AssertionError((argv,p.returncode,p.stdout,p.stderr))
    print(p.stdout,end="")
    return p.stdout

with tempfile.TemporaryDirectory() as t:
    root=pathlib.Path(t)
    b=bytearray(128)
    b[:8]=bytes([0,255,255,255,255,255,255,0])
    b[8:12]=bytes([4,67,1,0])
    b[18:20]=bytes([1,4])
    # 148.5 MHz, 1920x1080, totals 2200x1125
    b[54:62]=bytes([2,58,128,24,113,56,45,64])
    b[127]=(-sum(b))%256
    valid=root/"valid.edid";valid.write_bytes(b)
    invalid=root/"invalid.edid";bad=bytearray(b);bad[20]^=1;invalid.write_bytes(bad)
    empty=root/"empty.edid";empty.touch()
    for prefix,build in [([],host),(["qemu-aarch64"],arm)]:
        edid=prefix+[build/"dp-edid"]
        assert "1920x1080 60.000 Hz" in run(edid+[valid])
        assert "checksum" in run(edid+[invalid],3)
        assert "absent" in run(edid+[empty],2)
        assert "MODE_SELECTION_PASS" in run(prefix+[build/"dp-pattern","--selftest"])
    print("EDID_AND_MODE_PASS_HOST_ARM64")
    for build,prefix in [(host,[]),(arm,["qemu-aarch64"])]:
        fixture=root/build.name
        bindir=fixture/"bin";bindir.mkdir(parents=True)
        shutil.copy2(src/"dp-capture",bindir/"dp-capture")
        (bindir/"dp-capture").chmod(0o755)
        if prefix:
            (bindir/"dp-edid").write_text("#!/bin/sh\nexec qemu-aarch64 "+str(build/"dp-edid")+" \"$@\"\n")
            (bindir/"dp-edid").chmod(0o755)
        else:
            shutil.copy2(build/"dp-edid",bindir/"dp-edid")
        d=fixture/"sys/class/drm/card0-DP-1";d.mkdir(parents=True)
        (d/"status").write_text("disconnected\n")
        (d/"edid").touch()
        cmd=[bindir/"dp-capture","--fixture",fixture]
        run(cmd+["10"])
        run(cmd+["10"],2)
        time.sleep(2.2)
        (d/"edid").write_bytes(bad)
        (d/"status").write_text("connected\n")
        time.sleep(2.2)
        (d/"status").write_text("disconnected\n")
        time.sleep(2.2)
        (d/"edid").write_bytes(b)
        (d/"status").write_text("connected\n")
        deadline=time.monotonic()+10
        while not (fixture/"run/finished").exists():
            if time.monotonic()>deadline:raise AssertionError("capture timeout")
            time.sleep(.2)
        report=run(cmd+["--report"])
        assert report.count("status: connected")>=2,report
        assert report.count("status: disconnected")>=2,report
        assert "EDID absent" in report and "checksum" in report and "EDID valid" in report
        assert "Capture finished" in report
        assert not (fixture/"run/active").exists()
        print("CAPTURE_TRANSITIONS_PASS",build.name)
print("TOOLKIT_OFFLINE_FIXTURES_PASS")
