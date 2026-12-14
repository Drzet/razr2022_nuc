#!/usr/bin/env python3
"""Closed N1 calibration identity binding; private offline pack/verify only.

Reuse the immutable diagnostic producer/private-input checks and v4 builder.
No changes to the diagnostic wrapper or historical manifests. No device access.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import sys
from types import MappingProxyType

import package_oneli_n1 as n1

v, rd, require = n1.v, n1.rd, n1.require
USERSPACE = "75cd3438406c1c58b2c0541bc6585f6a9b96eaa9"
CONTROLS = MappingProxyType({
    "41": ((712632, "c61c6be2d6f735d061c9732bf107f9472f06e128ba08896d7b2a5c6c312849f2"),
           b"N1_CALIBRATION_41_SECONDS"),
    "379": ((712640, "f01646feb1d0301982fb0d9c6006f5f22f1b4a35d4b543574b416f71a5844c12"),
            b"N1_CALIBRATION_379_SECONDS"),
})


class Calibration(n1.N1):
    def __init__(self, control, kernel, init):
        require(control in ("41", "379"), "unknown calibration selector")
        self.control = control
        self.kernel = kernel
        self.check_kernel(kernel)
        self.check_init(init)
        self.tool_name = Path(__file__).name
        self.tool_sha = v.sha(Path(__file__).read_bytes())

    def check_init(self, init):
        pin, marker = CONTROLS[self.control]
        other = CONTROLS["379" if self.control == "41" else "41"][1]
        n1.pinned_bytes(init, pin, "accepted Debian calibration init")
        rd.static_init(init)
        require(all(x in init for x in (n1.RELEASE.encode() + b"\0",
                    b"oneli_fdt_status\0", b"oneli_fdt_reason\0")) and
                not any(x in init for x in (b"N1_QEMU_CASE", b"n1-qemu-mismatched-release",
                                           b"N1Q FIXTURE")), "calibration init markers/release")
        require(init.count(marker + b"\0") == 1 and other not in init,
                "calibration marker mismatch")

    def identity(self):
        pin, marker = CONTROLS[self.control]
        return dict(n1.N1.identity(), userspace=USERSPACE,
                    consumer="accepted-local-debian-arm64-calibration-" + self.control,
                    calibration_seconds=int(self.control), calibration_marker=marker.decode("ascii"),
                    init_bytes=pin[0], init_sha256=pin[1],
                    diagnostic_wrapper_sha256=v.sha(Path(n1.__file__).read_bytes()))


def process(command, control, inputs, archive, kernel_zip, init, aosp, out):
    require(command in ("pack", "verify"), "invalid operation")
    require(control in ("41", "379"), "unknown calibration selector")
    require(out.name == "n1-calibration-" + control, "calibration output name mismatch")
    require(stat.S_ISDIR(out.parent.lstat().st_mode) and
            not (out.parent.stat().st_mode & 0o077), "output parent must be private")
    if command == "pack":
        require(not out.exists() and not out.is_symlink(), "output must be fresh")
    else:
        require(stat.S_ISDIR(out.lstat().st_mode) and not (out.stat().st_mode & 0o077) and
                {p.name for p in out.iterdir()} == {v.OUTPUT, "manifest.json"},
                "private output directory contents")
    # Same producer, private and historical template checks as diagnostic mode.
    n1.check_private(inputs, archive)
    kernel = n1.producer(kernel_zip)
    pin, _ = CONTROLS[control]
    n1.pinned_file(init, pin, "accepted Debian calibration init")
    native = Calibration(control, kernel, v.read(init, 16 << 20))
    require(v.sha(v.read(aosp / "unpack_bootimg.py")) == v.UNPACK, "AOSP unpacker identity")
    args = argparse.Namespace(command=command, inputs=inputs, image=None, init=init,
                              init_sha256=pin[1], aosp=aosp, out=out, candidate=out / v.OUTPUT)
    previous = os.umask(0o077)
    try:
        first = v.process(args, native=native)
        if command == "pack":
            args.command = "verify"
            require(v.process(args, native=native) == first, "saved image verification mismatch")
        require(json.loads(v.read(out / "manifest.json", 16 << 20)) == first,
                "saved manifest verification mismatch")
    finally:
        os.umask(previous)
    report = first["output"]
    return dict(status="PASS", private_unsigned=True, runtime_validated=False,
                accepted_inputs=native.identity(), bytes=report["bytes"], sha256=report["sha256"],
                sections=report["sections"], independent_unpack=first["independent_unpack"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("pack", "verify"))
    cli.add_argument("--control", choices=("41", "379"), required=True)
    for name in ("inputs", "stock-archive", "producer", "init", "aosp", "out"):
        cli.add_argument("--" + name, required=True, type=Path)
    a = cli.parse_args()
    try:
        result = process(a.command, a.control, a.inputs, a.stock_archive, a.producer, a.init, a.aosp, a.out)
    except Exception:
        print("HOLD: N1 calibration local identity/pack/readback gate failed; do not use any output.", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
