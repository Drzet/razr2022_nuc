#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""One RAM check on the phone, foreground under a sleep inhibitor."""
import os
import signal
from pathlib import Path
from statistics import mean
import subprocess
import time

ROOT = Path("/run/paired58")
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


def state():
    tokens = (FLIP / "state").read_text().split()
    need(tokens[0] not in ("fault", "off-unconfirmed", "out-of-range"), " ".join(tokens))
    return tokens[0], dict(t.split("=", 1) for t in tokens[1:])


def sample():
    fields = (FLIP / "monitor").read_text().split()
    need(len(fields) == 13 and fields[0] == "v1", "No fresh battery sample")
    temp, _, ma, mv, _, ch, main, load, _, latch, _, live = map(int, fields[1:])
    need(not latch and not live and 0 <= temp < 450 and 0 <= main < 450, "Battery fault or temperature")
    return load, ma, mv, ch


def off():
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


def idle(mode):
    rows = []
    for _ in range(36):
        time.sleep(5)
        need(screen_off() and int(USB.read_text()) == 0, "Screen on or cable connected during idle")
        phase, s = state()
        need(phase == mode and s["watch"] == "0", "Idle interrupted by " + phase)
        a, b, mv, ch = sample()
        need(not ch and (mode != "disabled" or abs(b) <= 30), "Unexpected current while isolated")
        rows.append((a, b))
        with (ROOT / "result").open("a") as log:
            print(mode, a, b, mv, s["interval_ms"], file=log)
        print(mode, a, b, mv, flush=True)
    a, b = map(mean, zip(*rows))
    need(a < 0 and (mode != "direct" or b < 0), "No measured discharge from the expected packs")
    print(f"{mode} mean drain mA main {-a:.1f} flip {-b:.1f} total {-a-b:.1f}", flush=True)
    return -a-b


def check():
    need(int(USB.read_text()) == 0, "Disconnect USB before the check")
    print("Turn the screen off now. Leave it off for nine minutes, then wake it and follow the prompt.", flush=True)
    wait_for(screen_off, 120, "Screen stayed on")
    time.sleep(15)
    alone = idle("disabled")
    system("start")
    wait_for(lambda: state()[0] == "direct", 90, "No automatic direct connection")
    time.sleep(15)
    together = idle("direct")
    with (ROOT / "result").open("a") as log:
        print(f"Total mean drain mA disabled {alone:.1f} direct {together:.1f} change {together-alone:+.1f}", file=log)
    print(f"Change in total drain with both packs {together-alone:+.1f} mA", flush=True)
    off()
    system("start")
    print("Switch verified. Connect the wall charger now. Leave cat5 disconnected.", flush=True)
    wait_for(lambda: int(USB.read_text()) == 1, 300, "No charger")

    def charging():
        phase, s = state()
        if phase != "charge-enabled" or s["watch"] != "1":
            return False
        _, current, _, status = sample()
        return current > 30 and status in (1, 2)

    wait_for(charging, 120, "No automatic charge")
    for _ in range(10):
        time.sleep(1)
        need(charging(), "Charge interrupted")
        with (ROOT / "result").open("a") as log:
            print("Charging, main mA, flip mA, flip mV, charger state", *sample(), file=log)
        print("Charging, main mA, flip mA, flip mV, charger state", *sample(), flush=True)


def main():
    need(os.uname().release == "7.3.0-rc6-margay4-paired", "Wrong kernel")
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    need((ROOT / "boot").read_text().strip() == boot, "Wrong RAM boot")
    (ROOT / "attempt").mkdir()
    def interrupted(*_):
        raise KeyboardInterrupt
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, interrupted)
    try:
        check()
    finally:
        off()
    (ROOT / "pass").write_text(boot + "\n")
    print("PASS. Both paths off. Reconnect cat5 and run ./run result.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        raise SystemExit(f"STOP: {exc}. Unplug the charger and use ./run back on cat5.")
