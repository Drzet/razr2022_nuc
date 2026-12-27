# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
from tempfile import TemporaryDirectory

from check_recovery import check, check_panic


def reject(root):
    try:
        check(root)
    except (ValueError, OSError):
        return
    raise AssertionError("accepted incomplete recovery")


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    kernel = root / "proc/sys/kernel"
    platform = root / "sys/bus/platform"
    device = platform / "devices/gunyah-wdt"
    driver = platform / "drivers/gunyah-wdt"
    wd = root / "sys/class/watchdog/watchdog0"
    fd = root / "proc/1/fd"
    for directory in (kernel, device, driver, wd, fd):
        directory.mkdir(parents=True)
    (kernel / "panic").write_text("5")
    (kernel / "panic_on_oops").write_text("1")
    check_panic(root)
    reject(root)
    (wd / "device").symlink_to(device)
    (device / "driver").symlink_to(driver)
    (fd / "5").symlink_to("/dev/watchdog1")
    reject(root)
    (fd / "6").symlink_to("/dev/watchdog0")
    check(root)
    for key in ("panic", "panic_on_oops"):
        old = (kernel / key).read_text()
        (kernel / key).write_text("0")
        reject(root)
        (kernel / key).write_text(old)
    (device / "driver").unlink()
    reject(root)
    (device / "driver").symlink_to(driver)
    (wd / "device").unlink()
    (wd / "device").symlink_to(driver)
    reject(root)
print("PASS recovery metadata")
