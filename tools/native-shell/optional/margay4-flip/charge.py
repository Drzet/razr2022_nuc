#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Supervise one charge. A new challenge must cross the cable both ways."""
import contextlib
import io
import os
from pathlib import Path
import secrets
import select
import signal
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from observe import BASE, PS, need, check_off, outputs, registers

TRIAL = PS / "trial"
CPU = Path("/sys/devices/system/cpu/online")
ID = Path("/sys/module/oneli_core_wdt/parameters/id")
BOOT = Path("/proc/sys/kernel/random/boot_id")
now = time.monotonic


def interrupt(*_):
    raise InterruptedError("connection interrupted")


def contact():
    nonce = secrets.token_hex(16)
    start = now()
    print("ACK", nonce, flush=True)
    need(select.select([sys.stdin], [], [], 1.5)[0] and
         sys.stdin.readline() == nonce + "\n" and now() - start < 1.5, "cat5 did not answer")


def control(command):
    need(TRIAL.write_text(command) == len(command), "driver rejected " + command)


def state():
    return list(map(int, TRIAL.read_text().split()))


def sample():
    version, *data = (PS / "monitor").read_text().split()
    need(version == "v1", "no fresh reading")
    t, die, ma, mv, soc, charging, main, load, flags, latch, history, live = map(int, data)
    need(not (latch or live) and flags & 0xc03a == 8 and 0 <= t < 450 and
         0 <= main < 450 and 3000 <= mv <= 4480 and 0 < soc <= 100 and
         -30 <= ma <= 330, "pack, temperature, current or driver fault")
    return ma, mv, t, soc, charging


def feed(fd):
    need(CPU.read_text().strip() == "0,2-7" and os.write(fd, b"x") == 1,
         "watchcat not watching")


def supervise(fd):
    # Exercise the live-core check (at least one second between checks).
    time.sleep(1.1)
    contact()
    feed(fd)
    need(state() == [0, 0, 0, 0, 1], "driver not locked")
    check_off("trial", outputs(), registers(True))
    need(sample()[-1] == 0, "charger already active")
    contact()
    feed(fd)
    start = now()
    control("start")
    report = 0
    while True:
        elapsed = now() - start
        if elapsed >= 600:
            return
        contact()
        feed(fd)
        if now() - start >= 600:
            return
        control("ping")
        used, active, setting, retry, _ = state()
        need(used and active and not retry and 0 <= setting <= 300, "permission lost")
        ma, mv, t, pct, charging = sample()
        if elapsed >= 5:
            need(setting and charging in (1, 2) and ma > 10, "no confirmed charge")
        if elapsed >= report:
            print(f"{elapsed:.0f}s  {ma:+d} mA  {mv} mV  {t/10:.1f} C  {pct}%  set {setting} mA", flush=True)
            report += 10
        time.sleep(min(0.65, max(0, 600 - (now() - start))))


def stop(fd):
    # Ignore disconnects during the stop. Do not print to a broken pipe
    # until the permission is gone and readback has succeeded.
    for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, signal.SIG_IGN)
    control("stop")
    need(state()[1:4] == [0, 0, 0], "stop still pending")
    time.sleep(1.2)
    report = io.StringIO()
    with contextlib.redirect_stdout(report):
        check_off("last", outputs(), registers(True))
    need(os.write(fd, b"V") == 1, "watchcat close failed")
    return report.getvalue()


def main(boot):
    need(os.uname().release == BASE + "-flip" and BOOT.read_text().strip() == boot,
         "different boot")
    for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, interrupt)
    contact()
    need(CPU.read_text().strip() == "0-7" and not ID.exists(), "unexpected watchdog state")
    subprocess.run(["insmod", "/run/watchcat/oneli-core-wdt.ko", "timeout=10"], check=True)
    device = "watchdog" + str(int(ID.read_text()))
    # This configuration lacks WATCHDOG_SYSFS. The module exports its minor index.
    need(int(ID.with_name("timeout").read_text()) == 10 and
         int(ID.with_name("cpu").read_text()) == 1, "wrong watchcat")
    os.sync()
    fd = os.open("/dev/" + device, os.O_WRONLY | os.O_CLOEXEC)
    try:
        supervise(fd)
    finally:
        try:
            evidence = stop(fd)
        finally:
            # Without V watchcat stays armed, including on a failed stop.
            os.close(fd)
        need(CPU.read_text().strip() == "0-7", "watchcat did not release core")
        subprocess.run(["rmmod", "oneli_core_wdt"], check=True)
        print(evidence, end="")
    print("STOP VERIFIED, watchcat off", flush=True)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except Exception as exc:
        sys.exit(f"STOP: {exc}. Unplug USB and check the return to margay4.")
