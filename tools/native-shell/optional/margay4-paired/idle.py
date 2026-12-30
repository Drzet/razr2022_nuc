#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Repeat incomplete checks within one RAM boot with optional drain measurements."""
import fcntl
import json
import os
import pwd
import signal
import shutil
from pathlib import Path
from statistics import mean
import subprocess
import time

ROOT = Path("/run/paired58")
SAVE = Path("/var/lib/oneli-margay4-flip")
PS = Path("/sys/class/power_supply")
FLIP = PS / "oneli-flip"
USB = PS / "qcom-battmgr-usb/online"
UNIT = "oneli-paired.service"


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def system(action):
    subprocess.run(["systemctl", action, UNIT], check=True, timeout=45)


def screen_off():
    paths = list(Path("/sys/class/drm").glob("card*-DSI-*/dpms"))
    need(paths, "No panel power indication")
    return all(p.read_text().strip() == "Off" for p in paths)


def desktop():
    need(shutil.which("kscreen-doctor") and shutil.which("runuser"), "Display tools unavailable")
    sockets = [p for p in Path("/run/user").glob("[0-9]*/wayland-*")
               if p.is_socket() and p.parent.name == str(p.stat().st_uid) and p.stat().st_uid >= 1000]
    need(len(sockets) == 1, "Expected one desktop Wayland socket")
    sock, = sockets
    user = pwd.getpwuid(sock.stat().st_uid).pw_name
    return ["runuser", "-u", user, "--", "env", f"XDG_RUNTIME_DIR={sock.parent}",
            f"WAYLAND_DISPLAY={sock.name}", "QT_QPA_PLATFORM=wayland", "kscreen-doctor", "--dpms"]


def screen(command, action):
    subprocess.run([*command, action], check=True, timeout=10)
    wait_for(lambda: screen_off() == (action == "off"), 10, "Screen did not turn " + action)


class Fault(RuntimeError):
    pass


def state():
    tokens = (FLIP / "state").read_text().split()
    if tokens[0] in ("fault", "off-unconfirmed", "out-of-range"):
        raise Fault(" ".join(tokens))
    return tokens[0], dict(t.split("=", 1) for t in tokens[1:])


def sample():
    fields = (FLIP / "monitor").read_text().split()
    need(len(fields) == 13 and fields[0] == "v1", "No fresh battery sample")
    temp, _, ma, mv, _, ch, main, load, _, latch, _, live = map(int, fields[1:])
    if latch or live or not (0 <= temp < 450 and 0 <= main < 450):
        raise Fault("Battery fault or temperature")
    return load, ma, mv, ch


def off():
    # Capture a fault before disabling hides a range error. Always attempt stop.
    try:
        try:
            state()
        finally:
            isolate()
    except Exception as exc:
        raise Fault(f"Check stopped at isolation: {exc}") from exc


def isolate():
    system("stop")
    mode, s = state()
    need(mode == "disabled" and all(s[k] == "0" for k in ("enabled", "watch", "fcc_ma", "input_ma")),
         "Switch did not isolate the pack")
    en, fcc, ch, *_ = map(int, (FLIP / "registers").read_text().split())
    need(not (en & 48 or fcc & 63 or ch & 24), "Charger still active")


def wait_for(test, seconds, why):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return
        time.sleep(1)
    raise RuntimeError(why)


class Wake(Exception):
    pass


def window(mode):
    rows = []
    lines = []
    short = False
    # Read at direct entry too. Even a short connection has a first sample.
    for i in range(40):
        if i:
            time.sleep(5)
        phase, s = state()
        need(int(USB.read_text()) == 0, "Cable connected early")
        if not screen_off():
            raise Wake
        if mode == "direct" and phase == "paused" and s.get("last_stop") == "evened-out" and rows:
            short = True
            break
        need(phase == mode and s["watch"] == "0", "Idle interrupted by " + phase)
        a, b, mv, ch = sample()
        if ch or (mode == "disabled" and abs(b) > 30):
            raise Fault("Unexpected current during idle")
        rows.append((a, b))
        lines.append(f"{mode} {a} {b} {mv} {s['interval_ms']}")
    # Discard the first 15 s only for a full window.
    values = rows if short else rows[4:]
    a, b = map(mean, zip(*values))
    if not short:
        need(a < 0 and (mode != "direct" or b < 0), "Expected discharge missing")
    label = "evened-out" if short else "full window"
    return {"drain": -a-b, "lines": lines + [
        f"{mode} {label}, {len(values)} samples, main {-a:.1f} flip {-b:.1f} mA"]}


def optional_window(command, mode):
    skipped = {"lines": [mode + " drain unavailable"]}
    if command is None:
        return skipped
    for _ in range(4):
        try:
            if not screen_off():
                screen(command, "off")
            return window(mode)
        except Wake:
            print("Screen woke. Repeating", mode, flush=True)
        except Fault:
            raise
        except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
            print("Skipping drain measurement:", exc, flush=True)
            break
    return skipped


def connect(command):
    system("start")

    def direct():
        phase, s = state()
        need(int(USB.read_text()) == 0, "Unplug for the connection check")
        return phase == "direct" and s["enabled"] == "1" and s["watch"] == "0"

    wait_for(direct, 90, "No automatic direct connection")
    # part() records success only after the off switch and register checks.
    return optional_window(command, "direct")


def charge():
    system("start")
    print("The screen may be locked. Unlock it to read the prompt.", flush=True)
    print("Connect the wall charger now. Leave cat5 disconnected.", flush=True)

    def connected():
        state()
        return int(USB.read_text()) == 1

    wait_for(connected, 300, "No charger")

    def charging():
        phase, s = state()
        if phase != "charge-enabled" or s["watch"] != "1":
            return False
        _, current, _, status = sample()
        return current > 30 and status in (1, 2)

    wait_for(charging, 120, "No automatic charge")
    lines = []
    for _ in range(10):
        time.sleep(1)
        need(charging(), "Charge interrupted")
        lines.append("Charging main mA, flip mA, flip mV, charger state " + " ".join(map(str, sample())))
    return {"lines": lines}


def record(path, text):
    tmp = path.with_suffix(".new")
    with tmp.open("w") as out:
        out.write(text)
        out.flush()
        os.fsync(out.fileno())
    tmp.replace(path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def check(identity, command):
    progress = ROOT / "progress"
    done = json.loads(progress.read_text()) if progress.exists() else {}

    def part(name, operation):
        if name in done:
            return
        try:
            try:
                result = operation()
            finally:
                off()
        except Fault:
            (ROOT / "fault").touch()
            raise
        except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
            print(f"Incomplete {name}: {exc}", flush=True)
            return
        done[name] = result
        record(progress, json.dumps(done))

    if command and "direct" not in done:
        print("The screen may lock. Unlock it when it lights up for the charger prompt.", flush=True)
    try:
        part("disabled", lambda: optional_window(command, "disabled"))
        part("direct", lambda: connect(command))
    finally:
        if command:
            try:
                screen(command, "on")
            except (OSError, RuntimeError, subprocess.SubprocessError):
                if screen_off():
                    raise
    part("charge", charge)
    missing = [k for k in ("direct", "charge") if k not in done]
    need(not missing, "Missing " + ", ".join(missing))
    alone = done.get("disabled", {}).get("drain")
    both = done["direct"].get("drain")
    summary = "Total drain comparison unavailable"
    if alone is not None and both is not None:
        summary = f"Total mean drain mA disabled {alone:.1f} direct {both:.1f} change {both-alone:+.1f}"
    report = [identity, *done.get("disabled", {}).get("lines", []), "Connected direct",
              *done["direct"]["lines"], "Switch verified", summary, *done["charge"]["lines"], "PASS"]
    record(SAVE / "paired.pass", "\n".join(report) + "\n")
    print(done["direct"]["lines"][-1], summary, sep="\n", flush=True)


def main():
    need(os.uname().release == "7.3.0-rc6-margay4-paired", "Wrong kernel")
    identity = (ROOT / "session").read_text().strip()
    recipe, image, boot = identity.split()
    need(boot == Path("/proc/sys/kernel/random/boot_id").read_text().strip(), "Wrong RAM boot")
    os.umask(0o077)
    with (ROOT / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (ROOT / "fault").exists():
            raise Fault("Previous fault in this boot")
        if (SAVE / "paired.pass").exists():
            need((SAVE / "paired.pass").read_text().splitlines()[0] == identity, "Stale result")
            return
        need(int(USB.read_text()) == 0, "Disconnect USB before starting")
        try:
            command = desktop()
        except (RuntimeError, OSError, KeyError) as exc:
            print("Skipping idle drain:", exc, flush=True)
            command = None

        def interrupted(*_):
            raise KeyboardInterrupt
        for sig in (signal.SIGHUP, signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, interrupted)
        try:
            check(identity, command)
        except BaseException as exc:
            try:
                if command:
                    screen(command, "on")
            finally:
                if (ROOT / "fault").exists():
                    raise Fault(str(exc)) from exc
            raise


if __name__ == "__main__":
    try:
        main()
        print("PASS. Reconnect cat5 for ./run result. Restart normally if USB does not return.")
    except Fault as exc:
        raise SystemExit(f"STOP: {exc}. Unplug and use ./run back. Do not repeat.")
    except (Exception, KeyboardInterrupt) as exc:
        raise SystemExit(f"STOP: {exc}. Unplug and repeat the same command in this RAM boot.")
