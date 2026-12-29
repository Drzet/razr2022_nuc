#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Supervise first use, then one charge. Run in the foreground on the phone, on battery."""
import contextlib
import io
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from observe import TRIAL_RELEASE, PS, need, check_off, outputs, registers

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
    print(f"Main capacity {read(bat, 'capacity')} %. Charging needs main current >= 0 and spare >= 400 mA.")
    print("Driver sample (v1 flip dC, die dC, mA, mV, %, state, main dC, mA, flags, latch, history, fault)",
          (root / "oneli-flip/monitor").read_text().strip())
    print("U502 REG01 02 08 0B 05 04 0F", (root / "oneli-flip/registers").read_text().strip())


def may(bit):
    """Bit 1: the next use step may start. Bit 2: the charge may start."""
    active, setting, retry, allowed = state()[1:]
    return not (active or setting or retry) and bool(allowed & bit)


def consent():
    terminal()
    row = phase()
    need(row[2], "no fresh reading, run the command again")
    ma, mv, t, pct, charging = sample()
    need(not charging, "charger already active")
    lead = mv - row[5]
    print(f"Flip battery {mv} mV, {pct}%, {t/10:.1f} C. Main battery {row[5]} mV. "
          f"The flip battery is {abs(lead)} mV {'higher' if lead >= 0 else 'lower'}.")
    if row[3] or row[4]:
        raise ValueError("unplug every cable first, then run the command again")
    if not may(1):
        numbers()
        if lead < 40:
            raise ValueError("the flip battery is not far enough above the main one. "
                             "Use the phone on battery for a while, then run the command again")
        raise ValueError("the driver is not ready. Wait ten seconds, then run the command again")
    return input("Let the flip battery help power the phone for about four minutes? "
                 "Keep all cables out. Type y only. ") == "y"


def control(command):
    need(TRIAL.write_text(command) == len(command), "driver rejected " + command)


def state():
    return list(map(int, TRIAL.read_text().split()))


def sample(limit=330):
    version, *data = (PS / "monitor").read_text().split()
    need(version == "v1", "no fresh reading")
    t, die, ma, mv, soc, charging, main, load, flags, latch, history, live = map(int, data)
    need(not (latch or live) and flags & 0xc03a == 8 and 0 <= t < 450 and
         0 <= main < 450 and 3000 <= mv <= 4480 and 0 < soc <= 100 and
         -30 <= ma <= limit, "pack, temperature, current or driver fault")
    return ma, mv, t, soc, charging


def feed(fd):
    need(CPU.read_text().strip() == "0,2-7" and os.write(fd, b"x") == 1,
         "watchcat not watching")


def phase():
    step, path, fresh, usb, vbus, mv, ma, dc, fv, fa, fc, gap = map(int, (PS / "phase").read_text().split())
    need(step != 7, "driver ended the session")
    return step, path, fresh, usb, vbus, mv, ma, dc, fv, fa, fc, gap


def describe(row, reason):
    step, path, fresh, usb, vbus, mv, ma, dc, fv, fa, fc, gap = row
    need(fresh and path in (0, 1, 2), "no verified sample")
    name = ("isolated", "resistor", "resistor and direct")[path]
    print(f"{reason}. {name}, main {mv} mV {ma:+d} mA {dc/10:.1f} C, "
          f"flip {fv} mV {fa:+d} mA {fc/10:.1f} C, corrected gap {gap} mV", flush=True)


def pulse(fd):
    terminal()
    feed(fd)


def off_between(fd, expected):
    end = now() + 15
    while now() < end:
        pulse(fd)
        row = phase()
        need(row[0] == expected, "unexpected session state")
        if row[2] and row[1] == 0 and abs(row[9]) <= 30:
            need(state()[1:4] == [0, 0, 0], "pending stop")
            check_off("last", outputs(), registers(True))
            describe(row, "Time limit reached and outputs checked")
            return
        time.sleep(0.4)
    raise ValueError("no fresh off reading")


def run_phase(fd, command, step, seconds):
    """Returns the strongest flip current seen for each path, in mA."""
    pulse(fd)
    control(command)
    start = now()
    report = start
    previous = None
    seen = {}
    while now() < start + seconds + 3:
        pulse(fd)
        row = phase()
        if row[0] == step + 1:
            off_between(fd, step + 1)
            return seen
        need(row[0] == step, "unexpected phase")
        if now() < start + seconds:
            try:
                control("ping")
            except PermissionError:
                if phase()[0] != step + 1:
                    raise
                continue
        if row[2] and row[1] >= 0:
            if step == 5:
                sample(1260)
            else:
                need(not any(row[3:5]), "power returned while using the pack")
            if row[1] == previous:
                pick = max if step == 5 else min
                seen[row[1]] = pick(seen.get(row[1], row[9]), row[9])
            if previous != row[1] or now() >= report:
                setting = state()[2]
                reason = ((f"Charging, {setting} mA allowed" if setting else
                           "Charge paused until the main battery catches up") if step == 5 else
                          ("Batteries apart", "Connected through the resistor",
                           "Connected directly")[row[1]])
                describe(row, reason)
                report = now() + 10
                previous = row[1]
        time.sleep(0.5)
    raise ValueError("driver missed its stop deadline")


def plug_consent(fd):
    import termios
    termios.tcflush(0, termios.TCIFLUSH)
    print("Now connect the wall charger. Charge the flip battery for ten minutes, 300 mA first, "
          "then in steps up to 1200 mA? Type y and Enter.", flush=True)
    end = now() + 300
    while now() < end:
        pulse(fd)
        if select.select([0], [], [], 0.5)[0]:
            return os.read(0, 32) == b"y\n"
    return False


def wait_for(fd, bit, seconds):
    end = now() + seconds
    while now() < end:
        pulse(fd)
        if may(bit):
            return True
        time.sleep(0.5)
    return False


def used(name, seen, path):
    return (f"{name}: never connected." if path not in seen else
            f"{name}: the flip battery gave up to {max(0, -seen[path])} mA.")


def supervise(fd):
    result = []
    time.sleep(1.1)
    pulse(fd)
    need(may(1), "the flip battery is no longer the higher one")
    check_off("trial", outputs(), registers(True))
    result.append(used("Resistor", run_phase(fd, "resistor", 1, 35), 1))
    if wait_for(fd, 1, 60):
        result.append(used("Direct", run_phase(fd, "paired", 3, 210), 2))
    else:
        result.append("Direct: skipped, the flip battery was no longer the higher one.")
    print("\n".join(result), flush=True)
    if not plug_consent(fd):
        return "\n".join(result + ["Charge: declined or no answer."])
    if not wait_for(fd, 2, 60):
        numbers()
        return "\n".join(result + ["Charge: not started, see the numbers above."])
    seen = run_phase(fd, "start", 5, 600)
    result.append(f"Charge: up to {max(seen.values(), default=0)} mA.")
    return "\n".join(result)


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


REASONS = {
    "power-returned": "external power or charging was detected, or the input check failed",
    "use-current": "flip current left the range of -1200 to +300 mA",
    "use-gap": "the voltage difference between the batteries was too large",
    "main-too-high": "main battery voltage exceeded 4450 mV",
    "pack-range": "a battery reading was outside the allowed range",
    "protection": "battery voltage or current protection tripped",
    "cooling": "thermal protection blocked charging",
    "vbus-mismatch": "USB and the charger disagreed about input power",
    "pack-gap": "the estimated pack voltage difference exceeded 800 mV",
    "paired-gap": "the estimated pack voltage difference exceeded 150 mV",
    "offline": "external power was disconnected",
    "usb-backoff": "the USB recovery interval was still active",
    "full": "the pack reached the charge cutoff",
    "charger-not-ready": "the charger was not ready",
    "usb-current": "USB current was outside the allowed range",
    "usb-limit": "the reported USB current limit was invalid or too low",
    "usb-voltage": "USB voltage was outside 4500–12000 mV",
    "initial-deficit": "there was insufficient power to start",
    "deficit-30s": "the main pack was discharging or USB spare current was below 200 mA for 30 seconds",
    "usb-grant": "insufficient USB current was available",
    "locked": "charging permission was already closed",
    "ten-minutes": "the ten-minute limit was reached",
    "lease-expired": "the supervisor missed its three-second deadline",
    "watchcat-off": "watchcat was unavailable",
    "watchcat-stale": "watchcat progress was at least 2500 ms old",
    "inhibit-retry": "the previous attempt to switch charging off failed",
    "sample-expired": "the last battery sample was at least three seconds old",
    "read-main": "the main battery or USB reading failed",
    "read-gauge": "the flip gauge reading failed",
    "read-charger": "the charger reported a fault or could not be read",
    "slow-read": "reading the batteries took at least one second",
    "latched": "a previous protection fault remained active",
    "bridge-request": "the policy requested a forbidden pack connection",
    "no-demand": "the policy allowed no charge current",
    "flip-current": "flip current was more than 60 mA above its setting, or negative",
    "apply": "setting or checking the charger failed",
    "slow-apply": "the control cycle took at least one second",
    "not-running": "the battery controller was unavailable",
    "input-lost": "input power or charger readiness was lost",
    "start-refused": "the start conditions were no longer met",
    "bad-command": "the controller rejected a command",
    "shutdown": "the phone was shutting down",
    "suspend": "the phone was entering sleep",
    "resume-retry": "the previous stop needed another attempt after sleep",
}


def first_stop(lines, since):
    # stop_outputs records the old limit before clearing it. Later pings
    # and cleanup therefore have requested=0, even if the first row was lost.
    for line in lines:
        try:
            entry = json.loads(line)
            if int(entry["__MONOTONIC_TIMESTAMP"]) < since:
                continue
            fields = dict(item.split("=", 1) for item in
                          entry["MESSAGE"].split("flip-stop ", 1)[1].split() if "=" in item)
            if int(fields["requested"]) <= 0:
                continue
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            continue
        reason = fields.get("reason")
        if reason in ("ten-minutes", "use-time", "evened-out", "full") and fields.get("next") in ("2", "4", "6"):
            continue
        if reason == "supervisor":
            return None
        why = REASONS.get(reason, "the cause was not recognized")
        try:
            code = int(fields["err"])
        except (ValueError, KeyError):
            return "The driver stopped. The stop record was incomplete."
        detail = ""
        if reason == "watchcat-stale":
            detail = f" (observed {fields.get('watch_ms', '?')} ms)"
        elif reason == "main-too-high":
            detail = f" (observed {fields.get('main_mV_mA_dC', '?').split('/')[0]} mV)"
        elif reason == "flip-current" and "/" in fields.get("flip_mV_mA_dC_pct", ""):
            detail = f" (observed {fields['flip_mV_mA_dC_pct'].split('/')[1]} mA)"
        return f"The driver stopped because {why}{detail} (driver code {code})."
    return None


def driver_stop(since):
    try:
        rows = subprocess.run(["journalctl", "-k", "-b", "--no-pager", "-o", "json",
                               "--grep=flip-stop "], capture_output=True, timeout=5, check=True)
        return first_stop(rows.stdout.splitlines(), since)
    except (OSError, subprocess.SubprocessError):
        return None


def main():
    os.chdir(Path(__file__).resolve().parent)
    checked = Path("checked")
    boot = checked.read_text().strip()
    need(os.uname().release == TRIAL_RELEASE and BOOT.read_text().strip() == boot,
         "different boot")
    for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM, signal.SIGTSTP):
        signal.signal(sig, interrupt)
    terminal()
    subprocess.run(["bash", "phone", "ready"], check=True)
    subprocess.run(["bash", "phone", "last"], check=True)
    if not consent():
        print("Nothing started. Run the command again or restart normally.")
        return
    terminal()
    # Consumed only after the yes. A refusal above can be repeated.
    checked.unlink()
    subprocess.run(["bash", "phone", "ready"], check=True)
    need(CPU.read_text().strip() == "0-7" and not ID.exists(), "unexpected watchdog state")
    subprocess.run(["insmod", "/run/watchcat/oneli-core-wdt.ko", "timeout=10"], check=True)
    device = "watchdog" + str(int(ID.read_text()))
    # This configuration lacks WATCHDOG_SYSFS. The module exports its minor index.
    need(int(ID.with_name("timeout").read_text()) == 10 and
         int(ID.with_name("cpu").read_text()) == 1, "wrong watchcat")
    os.sync()
    fd = os.open("/dev/" + device, os.O_WRONLY | os.O_CLOEXEC)
    since = time.monotonic_ns() // 1000
    failure = None
    try:
        result = supervise(fd)
    except Exception as exc:
        failure = exc
    finally:
        try:
            evidence = stop(fd)
        finally:
            # Without V watchcat stays armed, including on a failed stop.
            os.close(fd)
        need(CPU.read_text().strip() == "0-7", "watchcat did not release core")
        subprocess.run(["rmmod", "oneli_core_wdt"], check=True)
        print(evidence, end="")
    reason = driver_stop(since)
    try:
        subprocess.run(["journalctl", "-k", "-b", "--no-pager", "-o", "short-monotonic",
                        "--grep=flip-(stop|budget|step)", "-n", "12"], check=False)
    except OSError:
        pass
    if failure is not None:
        print("Stop verified. Watchcat off. Unplug power, restart normally and use back on cat5.")
        if reason:
            sys.exit(reason)
        if isinstance(failure, PermissionError):
            sys.exit("Permission was denied. No matching driver stop reason was available.")
        sys.exit(f"Supervisor ended the session. {failure}")
    print(result)
    print("STOP VERIFIED, watchcat off. Restart normally when ready, then use back on cat5.", flush=True)
    if reason:
        print(reason)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"STOP: {exc}. Unplug power. If no reset follows, restart normally and use back on cat5.")
