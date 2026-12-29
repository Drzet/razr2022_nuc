#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Supervise one charge. Run in the foreground on the phone with wall power."""
import contextlib
import io
import os
from pathlib import Path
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
    raise InterruptedError("terminal interrupted")


def terminal():
    poll = select.poll()
    for fd in (0, 1):
        need(os.isatty(fd) and os.tcgetpgrp(fd) == os.getpgrp(), "keep the terminal in the foreground")
        poll.register(fd, select.POLLHUP | select.POLLERR)
    need(not poll.poll(0), "terminal closed")


def numbers(root=PS.parent):
    def read(name, key):
        try:
            return int((root / name / key).read_text())
        except (OSError, ValueError):
            return None
    usb = "qcom-battmgr-usb"
    bat = "qcom-battmgr-bat"
    def milli(name, key):
        v = read(name, key)
        return None if v is None else int(v / 1000)
    current, maximum, limit = (milli(usb, k) for k in
                              ("current_now", "current_max", "input_current_limit"))
    spare = None if None in (current, maximum, limit) else min(maximum, limit) - current
    print(f"USB online {read(usb, 'online')}, {milli(usb, 'voltage_now')} mV, current_now {current} mA, "
          f"current_max {maximum} mA, input_current_limit {limit} mA, spare {spare} mA")
    print(f"Main {milli(bat, 'current_now')} mA, {milli(bat, 'voltage_now')} mV, "
          f"temperature {read(bat, 'temp')} tenths C")
    print(f"Main capacity {read(bat, 'capacity')} %. Start needs at most 60%. Main voltage limit 4400 mV.")
    print("Start needs main current >= 0 and spare >= 400 mA for the minimum 200 mA input grant.")
    print("Driver sample (v1 flip dC, die dC, mA, mV, %, state, main dC, mA, flags, latch, history, fault)",
          (root / "oneli-flip/monitor").read_text().strip())
    print("U502 REG01 02 08 0B 05 04 0F", (root / "oneli-flip/registers").read_text().strip())


def main_capacity():
    return int((PS.parent / "qcom-battmgr-bat/capacity").read_text())


def eligible():
    flags = state()
    if flags != [0, 0, 0, 0, 1] or not 0 <= main_capacity() <= 60:
        print("Trial used, active, set mA, stop pending, eligible", *flags)
        numbers()
        raise ValueError("no safe grant")


def consent():
    terminal()
    eligible()
    ma, mv, t, pct, charging = sample()
    need(not charging, "charger already active")
    print(f"Flip {ma:+d} mA  {mv} mV  {t/10:.1f} C  {pct}%")
    return input("Wall charger connected? Allow up to 300 mA for 10 minutes? Type y only. ") == "y"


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
    # Check for a stalled core before asking for power.
    time.sleep(1.1)
    terminal()
    feed(fd)
    eligible()
    check_off("trial", outputs(), registers(True))
    need(sample()[-1] == 0, "charger already active")
    terminal()
    feed(fd)
    start = now()
    control("start")
    report = 0
    while True:
        elapsed = now() - start
        if elapsed >= 600:
            return
        terminal()
        feed(fd)
        if now() - start >= 600:
            return
        control("ping")
        used, active, setting, retry, _ = state()
        need(used and active and not retry and 0 <= setting <= 300, "permission lost")
        ma, mv, t, pct, charging = sample()
        if elapsed >= report:
            print(f"{elapsed:.0f}s  {ma:+d} mA  {mv} mV  {t/10:.1f} C  {pct}%  set {setting} mA  charger state {charging}", flush=True)
            report += 10
        time.sleep(min(0.65, max(0, 600 - (now() - start))))


def stop(fd):
    # Ignore disconnects during the stop. Do not print to a broken pipe
    # until the permission is gone and readback has succeeded.
    for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM, signal.SIGTSTP):
        signal.signal(sig, signal.SIG_IGN)
    control("stop")
    need(state()[1:4] == [0, 0, 0], "stop still pending")
    time.sleep(1.2)
    report = io.StringIO()
    with contextlib.redirect_stdout(report):
        check_off("last", outputs(), registers(True))
    need(os.write(fd, b"V") == 1, "watchcat close failed")
    return report.getvalue()


def main():
    os.chdir(Path(__file__).resolve().parent)
    checked = Path("checked")
    boot = checked.read_text().strip()
    need(os.uname().release == BASE + "-flip2" and BOOT.read_text().strip() == boot,
         "different boot")
    for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM, signal.SIGTSTP):
        signal.signal(sig, interrupt)
    terminal()
    eligible()
    subprocess.run(["bash", "phone", "ready"], check=True)
    subprocess.run(["bash", "phone", "last"], check=True)
    # Atomically consume the boot-specific handoff. No second prompt.
    checked.unlink()
    if not consent():
        print("No charge. Restart normally when ready.")
        return
    terminal()
    eligible()
    subprocess.run(["bash", "phone", "ready"], check=True)
    need(CPU.read_text().strip() == "0-7" and not ID.exists(), "unexpected watchdog state")
    subprocess.run(["insmod", "/run/watchcat/oneli-core-wdt.ko", "timeout=10"], check=True)
    device = "watchdog" + str(int(ID.read_text()))
    # This configuration lacks WATCHDOG_SYSFS. The module exports its minor index.
    need(int(ID.with_name("timeout").read_text()) == 10 and
         int(ID.with_name("cpu").read_text()) == 1, "wrong watchcat")
    os.sync()
    fd = os.open("/dev/" + device, os.O_WRONLY | os.O_CLOEXEC)
    cause = "time limit"
    try:
        supervise(fd)
    except Exception as exc:
        cause = str(exc)
        raise
    finally:
        try:
            evidence = stop(fd)
        finally:
            # Without V watchcat stays armed, including on a failed stop.
            os.close(fd)
        need(CPU.read_text().strip() == "0-7", "watchcat did not release core")
        subprocess.run(["rmmod", "oneli_core_wdt"], check=True)
        print(evidence, end="")
        print("Supervisor stop", cause)
        subprocess.run(["journalctl", "-k", "-b", "--no-pager", "-o", "short-monotonic",
                        "--grep=flip-(stop|budget)", "-n", "12"], check=False)
    print("STOP VERIFIED, watchcat off. Restart normally when ready, then use back on cat5.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"STOP: {exc}. Unplug power. If no reset follows, restart normally and use back on cat5.")
