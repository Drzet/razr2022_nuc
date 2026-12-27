# SPDX-License-Identifier: GPL-2.0-only
"""Offline fixtures. Never use the host's sysfs or send notifications."""
import runpy
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from check_recovery import check


def test(root, watch):
    supply = root / "sys/class/power_supply/oneli-flip/monitor"
    supply.parent.mkdir(parents=True)
    sample, alarm = watch["sample"], watch["alarm"]
    assert alarm(sample(root))[0] == "blind"
    for line in ("error -11 2 0 1 0", "v1 1", "v2", "v1 " + "x " * 12):
        supply.write_text(line)
        row = sample(root)
        assert row["flip_c"] == "" and alarm(row, 1) is None and alarm(row, 2)[0] == "blind"
    for temp, ma, state, main, flags, latch, expected in [
        (299, -50, 0, 321, 8, 0, None),
        (450, 0, 0, 321, 8, 0, "hot"),
        (299, 0, 0, 450, 8, 0, "hot"),
        (299, 1, 0, 321, 8, 0, "charging"),
        (299, 0, 2, 321, 8, 0, "charging"),
        (299, 0, 0, 321, 0, 0, "blind"),
        (299, 0, 0, 321, 8, 1, "blind"),
    ]:
        supply.write_text(f"v1 {temp} 300 {ma} 3900 80 {state} {main} -400 {flags} {latch} 0 0")
        row = sample(root)
        assert row["flip_ma"] == ma and row["main_c"] == main / 10
        result = alarm(row)
        assert (result and result[0]) == expected
    wd = root / "sys/class/watchdog/watchdog0"
    wd.mkdir(parents=True)
    kernel = root / "proc/sys/kernel"
    kernel.mkdir(parents=True)
    for key in ("watchdog", "nmi_watchdog", "soft_watchdog", "softlockup_panic",
                "hardlockup_panic", "panic_on_oops", "panic"):
        (kernel / key).write_text("5" if key == "panic" else "1")
    for key, value in dict(identity="Gunyah Watchdog", state="active", timeout="30", timeleft="20").items():
        (wd / key).write_text(value)
    check(root)
    for key, value in dict(identity="Software Watchdog", state="inactive", timeout="60", timeleft="0").items():
        old = (wd / key).read_text()
        (wd / key).write_text(value)
        try:
            check(root)
        except ValueError:
            pass
        else:
            raise AssertionError(key)
        (wd / key).write_text(old)


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        test(Path(d), runpy.run_path(sys.argv[1]))
    print("PASS monitor and recovery fixtures")
