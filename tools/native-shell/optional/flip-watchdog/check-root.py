#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""cat5 only. Prepare a private RAM image, never boot or flash it.
python3 tools/native-shell/optional/flip-watchdog/check-root.py ROOT_UUID
After a separate coordinator release and backup: one RAM boot on direct
cat5 USB only (lab root shell). Read /run/oneli-up.log in the RAM shell.
Wait for CHECK_EXIT or STOP. Normal reboot returns to unchanged boot_a.
"""
import hashlib
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import uuid

BASE = Path(__file__).resolve().parents[2]
SHELL = Path.home() / "oneli/margay3/home/oneli/shell"
RELEASE = "a5dfb305410b99fccdce9a49e08c8d7ffbf3d0cb1cdbf0cd05b0987b2140ea89"

CHECK = r"""#!/bin/sh
export LC_ALL=C
stop() { echo "STOP: $1"; exit 1; }
[ "$(uname -r)" = 7.3.0-rc6-margay3 ] || stop kernel
modprobe phy-qcom-qmp-ufs && modprobe ufs_qcom || stop UFS
dev=/dev/sde31
i=0
while [ ! -b "$dev" ]; do
    [ "$i" -lt 100 ] || stop "missing root partition"
    sleep 0.2
    i=$((i+1))
done
grep -Eq '^PARTNAME=(linux|userdata)$' /sys/class/block/sde31/uevent || stop label

probe() { /check/ld-linux-aarch64.so.1 --library-path /check /check/blkid -p -s "$1" -o value "$dev"; }
kind=$(probe TYPE) && [ "$kind" = ext4 ] || stop type
id=$(probe UUID) && [ "$id" = @UUID@ ] || stop identity
num=$(cat /sys/class/block/sde31/dev) && [ -n "$num" ] || stop device
awk -v n="$num" '$3==n {bad=1} END {exit (!NR || bad)}' /proc/self/mountinfo || stop "mounted or unknown"
echo "Checking unmounted sde31 read-only"
/check/ld-linux-aarch64.so.1 --library-path /check /check/e2fsck -fn "$dev"
echo "CHECK_EXIT=$?"
"""


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def overlay(files):
    # Second newc archive. Existing ramdisk files are never shadowed.
    out = bytearray()
    for i, (name, data) in enumerate([("check", b"")] +
            [("check/" + k, v) for k, v in files.items()] + [("TRAILER!!!", b"")]):
        mode = 0o40700 if not i else 0o100700
        fields = (i+1, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name)+1, 0)
        out.extend(("070701" + "".join("%08x" % x for x in fields) + name + "\0").encode())
        out.extend(bytes(-len(out) % 4))
        out.extend(data)
        out.extend(bytes(-len(out) % 4))
    return bytes(out) + bytes(-len(out) % 512)


def replace_start(raw, original, check):
    require(raw.count(original) == 1 and len(check) < len(original), "unexpected oneli-up")
    # Preserve the original newc size. Only 070701 (no CRC) is accepted.
    index = raw.index(original)
    name = b"bin/oneli-up\0"
    start = index - ((110 + len(name) + 3) & ~3)
    require(raw[start:start+6] == b"070701" and
            raw[start+110:start+110+len(name)] == name and
            int(raw[start+54:start+62], 16) == len(original), "unexpected archive entry")
    return raw.replace(original, check.ljust(len(original), b"\n"))


def tools():
    files = {}
    for exe in ("/usr/sbin/e2fsck", "/usr/sbin/blkid"):
        deps = sp.check_output(["ldd", exe], text=True)
        require("not found" not in deps, "missing library")
        for path in [exe] + re.findall(r"(/\S+) \(0x", deps):
            p = Path(path)
            data = p.read_bytes()
            require(data[:6] == b"\x7fELF\x02\x01" and data[18:20] == b"\xb7\0", "not ARM64")
            require(files.setdefault(p.name, data) == data, "conflicting libraries")
    require("ld-linux-aarch64.so.1" in files, "missing loader")
    return files


def main():
    require(len(sys.argv) == 2, "provide the root filesystem UUID")
    check = CHECK.replace("@UUID@", str(uuid.UUID(sys.argv[1]))).encode()
    require(os.uname().machine == "aarch64" and os.getuid() != 0, "use cat5 as normal user")
    os.umask(0o077)
    parent = Path.home() / "oneli/private"
    parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        work = Path(tmp)
        pack = [sys.executable, BASE/"pack-v4.py", SHELL/"Image"]
        rd = SHELL/"ramdisk.lz4"
        sp.run(pack + [rd, work/"base.img"], check=True, stdout=sp.DEVNULL)
        require(hashlib.sha256((work/"base.img").read_bytes()).hexdigest() == RELEASE,
                "base image differs from released margay3")
        raw = sp.check_output(["lz4", "-dc", rd])
        require((BASE/"rc.local").read_bytes() in raw and b"etc/oneli-release\0" not in raw,
                "unexpected rescue startup")
        raw = replace_start(raw, (BASE/"oneli-up").read_bytes(), check)
        files = tools()
        for name, data in files.items():
            (work/name).write_bytes(data)
            (work/name).chmod(0o700)
        for exe in ("e2fsck", "blkid"):
            sp.run([work/"ld-linux-aarch64.so.1", "--library-path", work, work/exe, "-V"], check=True)
        data = raw + overlay(files)
        new = work/"check.lz4"
        sp.run(["lz4", "-l", "-9", "-q", "-", new], input=data, check=True)
        require(sp.check_output(["lz4", "-dc", new]) == data, "compression mismatch")
        sp.run(pack + [new, work/"check.img", "oneli.shell"], check=True)
        os.link(work/"check.img", parent/"check-root-58.img")
        print("Prepared ~/oneli/private/check-root-58.img only. Wait for RAM boot release.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sp.CalledProcessError) as error:
        sys.exit(f"STOP: {error}")
