#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline only. Extract in a temporary directory. No kernel tree is edited."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SUPPLY = Path("drivers/power/supply")
QCOM = Path("arch/arm64/boot/dts/qcom")
BOARD = "sm8475-motorola-oneli"
PATCHES = ["../0001-oneli-flip.patch", "../0002-oneli-flip-dt.patch",
           "../review/0003-oneli-control.patch", "../review/0004-oneli-thermal.patch",
           "0005-drivers.patch", "0006-arch.patch", "0007-deficit.patch"]


def run(cwd, *cmd):
    subprocess.run(cmd, cwd=cwd, check=True)


def check(work, source=None, objects=None, board=None):
    hashes = (HERE / "series.sha256").read_text().splitlines()
    expected = [hashlib.sha256((HERE / name).read_bytes()).hexdigest() + "  " + name
                for name in PATCHES]
    if expected != hashes:
        raise ValueError("patch digest mismatch")
    if source:
        (work / SUPPLY).mkdir(parents=True)
        for name in ("Makefile", "Kconfig"):
            path = SUPPLY / name
            (work / path).write_bytes((source / path).read_bytes())
        extra = []
    else:
        extra = ["--include=drivers/power/supply/oneli_*", "--include=arch/*"]
    for patch in PATCHES:
        run(work, "git", "apply", "--whitespace=error", *extra, HERE / patch)
    frag = work / QCOM / (BOARD + "-flip.dtsi")
    if 'status = "disabled";' not in frag.read_text():
        raise ValueError("review fragment must stay disabled")
    run(work, "cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2",
        "-I", work / SUPPLY, HERE / "test.c", "-o", "test")
    run(work, work / "test")
    if not source:
        print("Host check only. ARM64 and DT checks omitted.")
        return
    # Compile just one external object using a previously prepared output tree.
    module = work / "single"
    module.mkdir()
    for path in (work / SUPPLY).glob("oneli_*"):
        (module / path.name).write_bytes(path.read_bytes())
    (module / "Makefile").write_text("obj-m := oneli_flip.o\n")
    run(work, "make", "-s", "-C", objects, "ARCH=arm64", "M=" + str(module),
        "W=1", "KCFLAGS=-Werror", "oneli_flip.o")
    elf = (module / "oneli_flip.o").read_bytes()
    if elf[:6] != b"\x7fELF\x02\x01" or elf[18:20] != b"\xb7\x00":
        raise ValueError("object is not little-endian AArch64")
    # No DTS in the source tree is changed. Combine only for syntax and wiring checks.
    (work / "review.dts").write_text('#include "' + BOARD + '.dts"\n#include "' +
                                     frag.name + '"\n')
    run(work, "cpp", "-nostdinc", "-I", board, "-I", source / QCOM,
        "-I", source / "include", "-I", source / "scripts/dtc/include-prefixes",
        "-I", frag.parent, "-undef", "-D__DTS__", "-x", "assembler-with-cpp",
        "review.dts", "-o", "review.pp")
    dtc = objects / "scripts/dtc/dtc"
    run(work, dtc, "-q", "-I", "dts", "-O", "dtb", "-o", "review.dtb", "review.pp")
    run(work, dtc, "-q", "-I", "dtb", "-O", "dts", "-o", "roundtrip", "review.dtb")
    dt = (work / "roundtrip").read_text()
    if dt.count('compatible = "motorola,oneli-flip";') != 1 or 'status = "disabled";' not in dt.split("charger@6b {")[-1].split("};")[0]:
        raise ValueError("compiled fragment check failed")
    node = dt.split("charger@6b {")[-1].split("};")[0]
    if ("motorola,paired-power" in node or "flip-pack-thermal {" not in dt or
            "constant-charge-current-max-microamp = <0x493e0>;" not in node):
        raise ValueError("unexpected trial wiring or limit")
    print("PASS: patch application, ARM64 object and disabled DT fragment")


if __name__ == "__main__":
    try:
        args = [Path(arg).resolve(strict=True) for arg in sys.argv[1:]]
        if len(args) == 2:
            args.append(args[0] / QCOM)
        if len(args) not in (0, 3):
            raise ValueError("usage: python3 check.py [KERNEL_SOURCE PREPARED_OUTPUT [BOARD_DIRECTORY]]")
        with tempfile.TemporaryDirectory(prefix="oneli-58-") as tmp:
            check(Path(tmp), *args)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit("STOP: " + str(exc))
