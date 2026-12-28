# SPDX-License-Identifier: GPL-2.0-only
"""Single-use system service. Only packaged by the released cat5 helper."""
import fcntl
import hashlib
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import time

MARK = Path("/var/lib/oneli-wdt-split-58")
MODULE = Path(__file__).with_name("oneli_wdt.ko")
DEVICE = "/dev/watchdog0"
PERMIT = "/sys/module/oneli_wdt/parameters/permit_open"
OWNED = "/sys/module/oneli_wdt/parameters/trial_owned"
FIRST = Path("/var/lib/oneli-wdt-restart-58")
RELEASE = "7.3.0-rc6-margay3"
# Linux ARM64 _IOR('W', 4, int), WDIOS_DISABLECARD.
SETOPTIONS = 0x80045704


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def mount_state():
    rows = [line.split() for line in Path("/proc/self/mountinfo").read_text().splitlines()]
    root, = [row for row in rows if row[4] == "/"]
    sep = root.index("-")
    require(root[sep + 1] == "ext4", "unexpected root")
    return root[sep + 3].split(","), bool(os.statvfs("/").f_flag & os.ST_RDONLY)


def preflight(build_id, checksum):
    require(not MARK.exists(), "attempt already used")
    require(os.uname().release == RELEASE, "wrong release")
    require(b"motorola,oneli" in Path("/sys/firmware/devicetree/base/compatible").read_bytes().split(b"\0"),
            "wrong board")
    require(re.fullmatch("[0-9a-f]{40}", build_id) and
            bytes.fromhex(build_id) in Path("/sys/kernel/notes").read_bytes(), "wrong build ID")
    require(hashlib.sha256(MODULE.read_bytes()).hexdigest() == checksum, "wrong module checksum")
    require(Path("/sys/module/qcom_scm/parameters/download_mode").read_text().strip() == "off",
            "download mode is not off")
    require(not any(Path("/sys/class/watchdog").iterdir()) and
            not any(Path("/dev").glob("watchdog*")) and not Path("/sys/module/oneli_wdt").exists(),
            "watchdog already present")
    # Empty environment excludes WRITE, TEST_DEV and slot overrides. Read only the current row.
    slot = subprocess.check_output(["/usr/bin/python3", "-IB", "/usr/local/sbin/ab-mark-successful"],
                                   env={}, text=True, timeout=5)
    require(re.search(r" entry [0-9]+ boot_a\n  now 0x[0-9A-F]+ \(prio [0-3], active 1, retry [0-7], successful 1, unbootable 0\)", slot),
            "slot a is not active and successful")
    options, readonly = mount_state()
    require("rw" in options and not readonly and MARK.parent.stat().st_dev == os.stat("/").st_dev,
            "attempt marker needs persistent writable root")
    require(FIRST.read_text().strip(), "first attempt marker missing")
    for tool in ("/usr/bin/systemctl", "/usr/sbin/insmod", "/usr/sbin/rmmod"):
        require(os.access(tool, os.X_OK), f"{tool} unavailable")
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def reserve(boot):
    with MARK.open("x") as out:
        out.write(boot + "\n")
        out.flush()
        os.fsync(out.fileno())
    os.sync()


def device_ready():
    nodes = list(Path("/sys/class/watchdog").iterdir())
    require(len(nodes) == 1 and nodes[0].name == "watchdog0", "wrong watchdog registration")
    dev = Path(DEVICE).stat()
    require(stat.S_ISCHR(dev.st_mode) and
            (nodes[0] / "dev").read_text().strip() == f"{os.major(dev.st_rdev)}:{os.minor(dev.st_rdev)}"
            and os.access(PERMIT, os.W_OK) and Path(OWNED).read_text().strip() == "0", "watchdog or permit missing")


def write_once(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_NOFOLLOW)
    try:
        require(os.write(fd, data) == len(data), "short control write")
    finally:
        os.close(fd)


def expire():
    # Permit and open must be issued by this exact thread. No shell or fork between them.
    write_once(PERMIT, b"1")
    fd = os.open(DEVICE, os.O_WRONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        print("Watchdog start verified. Waiting without feeding.", flush=True)
        time.sleep(30)  # no writes, keepalives or close
    finally:
        # A successful disable includes the driver's STATUS == off readback.
        require(fcntl.ioctl(fd, SETOPTIONS, bytearray(struct.pack("i", 1)), True) == 0, "stop unconfirmed")
        os.close(fd)
    raise RuntimeError("still running after 30 seconds, verified off")


def trial(build_id, checksum):
    boot = preflight(build_id, checksum)
    reserve(boot)
    subprocess.run(["/usr/sbin/insmod", str(MODULE)], check=True)
    try:
        device_ready()
        os.sync()
    except Exception:
        subprocess.run(["/usr/sbin/rmmod", "oneli_wdt"], check=True)
        raise
    try:
        expire()
    except Exception as error:
        # A failed open can mean the driver has already disabled and
        # verified off. Never reboot for a refused permit or foreign timer.
        print(f"Trial stopped: {error}", file=sys.stderr, flush=True)
        state = Path(OWNED).read_text().strip()
        if state == "0":
            subprocess.run(["/usr/sbin/rmmod", "oneli_wdt"], check=True)
            raise RuntimeError("no trial timer owned, module removed, no reboot") from error
        require(state == "1", "unknown ownership, reset possible")
        print("Disarm unconfirmed, requesting recovery reboot", file=sys.stderr, flush=True)
        subprocess.run(["/usr/bin/systemctl", "--no-block", "--no-wall", "reboot"],
                       check=True, timeout=5)
        raise RuntimeError("recovery reboot requested, expiry unproven") from error


if __name__ == "__main__":
    try:
        trial(*sys.argv[1:])
    except Exception as error:
        sys.exit(f"STOP: {error}. Report and do not repeat.")
