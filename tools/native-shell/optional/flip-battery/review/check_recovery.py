# SPDX-License-Identifier: GPL-2.0-only
"""Read sysfs only. Opening a watchdog device would arm it."""
import sys
from pathlib import Path


def check(root):
    wd = root / "sys/class/watchdog/watchdog0"
    expected = {
        wd / "identity": "Gunyah Watchdog",
        wd / "state": "active",
        wd / "timeout": "30",
        root / "proc/sys/kernel/panic": "5",
        root / "proc/sys/kernel/watchdog": "1",
        root / "proc/sys/kernel/nmi_watchdog": "1",
        root / "proc/sys/kernel/soft_watchdog": "1",
        root / "proc/sys/kernel/panic_on_oops": "1",
        root / "proc/sys/kernel/softlockup_panic": "1",
        root / "proc/sys/kernel/hardlockup_panic": "1",
    }
    for path, value in expected.items():
        if path.read_text().strip() != value:
            raise ValueError(f"{path} must report {value}")
    if not 0 < int((wd / "timeleft").read_text()) <= 30:
        raise ValueError("no valid watchdog countdown")


if __name__ == "__main__":
    try:
        check(Path("/"))
    except (OSError, ValueError) as error:
        sys.exit(f"Stop. Recovery check failed ({error}).")
    print("Recovery settings present. Reset and electrical state remain unverified.")
