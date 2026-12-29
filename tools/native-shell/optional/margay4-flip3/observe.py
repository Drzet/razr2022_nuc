#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""On Oneli. Only read the two PMICs, the monitor and the charger."""
import runpy
from types import SimpleNamespace
import os
from pathlib import Path
import subprocess
import sys
import time

complete_rows = runpy.run_path(str(Path(__file__).with_name("csv58.py")))["complete_rows"]
COLUMNS = ("time uptime_s flip_c gauge_chip_c flip_ma flip_mv flip_pct charger "
           "main_c main_ma cpu_max_c gpu_max_c linux_throttle error").split()
BASE = "7.3.0-rc6-margay4"
TRIAL_RELEASE = BASE + "-flip3"
PS = Path("/sys/class/power_supply/oneli-flip")
FIELDS = ("flip_mv", "flip_ma", "flip_c", "flip_pct")
# Across boots, engineering screening limits only (mV, mA, tenths C, %).
LIMITS = (100, 30, 30, 2)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def decode(row):
    kind, subtype, mode, vin, source, drive, enable = row
    if (kind != 0x10 or not 0x10 <= subtype <= 0x15 or not enable & 128 or
            mode & 3 != 1 or vin & 7 or source & 15 or drive & 0x30 or not drive & 3):
        return None
    return int(bool(source & 128))


def outputs():
    # Ctrl+C in the middle of an earlier reading can leave it loaded.
    if Path("/sys/module/flip_pins").exists():
        subprocess.run(["rmmod", "flip_pins"], check=True)
    subprocess.run(["insmod", "./flip_pins.ko"], check=True)
    try:
        data = Path("/sys/module/flip_pins/parameters/outputs").read_text()
    finally:
        subprocess.run(["rmmod", "flip_pins"], check=True)
    rows = [list(map(int, line.split())) for line in data.splitlines()]
    pins = [decode(row) for row in rows]
    print("PMIC type subtype mode VIN source drive enable", rows)
    print("CE_N, low-load, high-load outputs (1 high, 0 low, None unknown)", pins)
    return pins


def registers(trial):
    if trial:
        return list(map(int, (PS / "registers").read_text().split()))
    need(not PS.exists(), "unexpected flip driver")
    packs = SimpleNamespace(**runpy.run_path("/usr/local/lib/oneli-packs/oneli-packs"))
    bus = packs.Smbus(packs.find_bus(Path("/")), packs.CHARGER)
    try:
        return [bus.byte(n) for n in (1, 2, 8, 11, 5, 4, 15)]
    finally:
        bus.close()


def check_off(stage, pins, regs):
    en, fcc, status, part, timer, voltage, trim = regs
    print("U502 REG01 02 08 0B 05 04 0F", " ".join(f"{v:02x}" for v in regs))
    need(all(0 <= v <= 255 for v in regs) and part & 0x78 == 0x68, "charger identity")
    need(not (en & 0x30 or status & 0x18), "charge, boost or charging state active")
    if stage in ("rehearsal", "after"):
        need(len(pins) == 3 and 1 not in pins[1:], "load switch driven high on installed margay4")
    elif stage != "before":
        need(pins == [1, 0, 0], "CE_N not high or switches not both driven low")
    if stage != "before":
        need(not (fcc & 63), "zero charge current setting did not hold")


def recent(trial):
    # Require a new row written after this check started, never yesterday's log.
    now = lambda: time.clock_gettime(time.CLOCK_BOOTTIME)
    start = now()
    wall = time.time_ns()
    while now() - start < 26:
        time.sleep(1)
        log = Path("/var/log/oneli-flip") / time.strftime("%Y-%m-%d.csv")
        if not log.exists() or log.stat().st_mtime_ns <= wall:
            continue
        row = next(reversed(list(complete_rows(log, COLUMNS))), None)
        if row and row["time"][:10] == log.stem and start < int(row["uptime_s"]) <= now() + 1:
            need(not row["error"] and row["charger"] == "no" and 0 <= float(row["main_c"]) < 45, "monitor error or charger active")
            values = [int(row[k]) if k != "flip_c" else round(float(row[k])*10) for k in FIELDS]
            print("Fresh monitor mV mA dC percent", *values)
            if trial:
                v, *a = (PS / "monitor").read_text().split()
                need(v == "v1" and len(a) == 12, "driver sample format")
                t, die, ma, mv, soc, state, main, load, flags, latch, history, live = map(int, a)
                need(not (state or latch or live) and flags & 0xc038 == 8, "driver state or faults")
                compare(values, [mv, ma, t, soc])
            return values
    raise ValueError("no new monitor row")


def compare(left, right):
    need(len(left) == len(right) == 4, "missing fields")
    for row in (left, right):
        mv, ma, t, pct = row
        need(2000 <= mv <= 5000 and abs(ma) <= 30 and 0 <= t < 450 and 0 <= pct <= 100,
             "pack outside observation limits")
    diff = [abs(x-y) for x, y in zip(left, right)]
    print("Absolute differences mV mA dC percent", *diff)
    need(all(delta <= limit for delta, limit in zip(diff, LIMITS)), "samples disagree")


def main(stage):
    need(stage in ("before", "rehearsal", "trial", "last", "after"), "unknown stage")
    trial = stage in ("trial", "last")
    need(os.uname().release == (TRIAL_RELEASE if trial else BASE), "wrong kernel")
    pins = outputs()
    regs = registers(trial)
    check_off(stage, pins, regs)
    values = recent(trial)
    if stage in ("rehearsal", "trial"):
        compare(list(map(int, Path("reference").read_text().split())), values)
    else:
        compare(values, values)
    # Take a second reading at the end of the sampling interval.
    check_off(stage, outputs(), registers(trial))
    print("SAMPLE", *values)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except Exception as e:
        sys.exit(f"STOP: {e}")
