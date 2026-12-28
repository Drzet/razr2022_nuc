# SPDX-License-Identifier: GPL-2.0-only
"""Read metadata only. Never open a watchdog or PID 1 descriptor."""
import sys
from pathlib import Path


def check_panic(root):
    kernel = root / "proc/sys/kernel"
    for key, expected in (("panic", "5"), ("panic_on_oops", "1")):
        if (kernel / key).read_text().strip() != expected:
            raise ValueError(f"{key} must be {expected}")


def check(root):
    check_panic(root)
    # The base config omits WATCHDOG_SYSFS. Use the class device parent.
    device = root / "sys/class/watchdog/watchdog0/device"
    if not device.samefile(root / "sys/bus/platform/devices/gunyah-wdt"):
        raise ValueError("watchdog0 is not the Gunyah device")
    if not (device / "driver").samefile(root / "sys/bus/platform/drivers/gunyah-wdt"):
        raise ValueError("Gunyah driver not bound")
    for fd in (root / "proc/1/fd").iterdir():
        try:
            if str(fd.readlink()) == "/dev/watchdog0":
                return
        except FileNotFoundError:
            continue
    raise ValueError("PID 1 does not hold /dev/watchdog0")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--panic-only"]):
        sys.exit("Usage: check_recovery.py [--panic-only]")
    try:
        if sys.argv[1:]:
            check_panic(Path("/"))
            print("Panic settings present. Hang recovery unchecked.")
        else:
            check(Path("/"))
            print("Panic settings and PID 1 descriptor present. Timeout, pings and reset unverified.")
    except (OSError, ValueError) as error:
        sys.exit(f"Stop. Recovery check failed ({error}).")
