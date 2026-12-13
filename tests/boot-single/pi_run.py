# SPDX-License-Identifier: GPL-2.0-or-later
"""Test the kernel PI transaction in a host harness using in-tree libfdt."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess as sp
import tempfile
import zipfile

from run import HERE, ZIP_SHA, DTB, DTC, check, digest, dt, identity, verify

BASE = "8358090d0078139dcb5ac47d66a441232abd3822"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel", type=Path)
    parser.add_argument("dtc", type=Path)
    parser.add_argument("producer", type=Path)
    parser.add_argument("stock", type=Path)
    parser.add_argument("--sanitize", action="store_true")
    parser.add_argument("--qemu", type=Path, help="enabled ARM64 Kbuild output directory")
    args = parser.parse_args()
    kernel, dtc = args.kernel.resolve(), args.dtc.resolve()
    check(sp.check_output(["git", "-C", kernel, "rev-parse", "HEAD"]).decode().strip() == BASE or
          sp.check_output(["git", "-C", kernel, "rev-parse", "HEAD^"]).decode().strip() == BASE,
          "kernel parent")
    check(sp.check_output(["git", "-C", dtc, "rev-parse", "HEAD"]).decode().strip() == DTC and
          not sp.check_output(["git", "-C", dtc, "status", "--porcelain", "--", "libfdt"]),
          "pinned independent validator")
    lib = kernel / "scripts/dtc/libfdt"
    check(not sp.check_output(["git", "-C", kernel, "status", "--porcelain",
                               "--", "scripts/dtc/libfdt"]), "in-tree libfdt")
    with args.producer.open("rb") as source:
        check(hashlib.file_digest(source, "sha256").hexdigest() == ZIP_SHA, "producer SHA")
    with zipfile.ZipFile(args.producer) as archive:
        data = archive.read("release/sm8475-motorola-oneli.dtb")
    check(digest(data) == DTB, "template SHA")
    template = dt["parse_fdt"](data)
    identity(args.stock, template)
    flags = ["-O1", "-Wall", "-Wextra", "-Werror", "-no-pie"]
    if args.sanitize:
        flags += ["-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-fno-sanitize-recover=all"]
    sources = "fdt fdt_ro fdt_rw fdt_wip fdt_addresses fdt_empty_tree fdt_sw".split()
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        (root / "template").write_bytes(data)
        sp.run(["gcc", *flags, "-I", lib, "-I", kernel / "arch/arm64/kernel/pi",
                HERE / "pi_probe.c", *(lib / (s + ".c") for s in sources),
                dtc / "libfdt/fdt_check.c", "-o", "probe"], cwd=root, check=True)
        env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
                   UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
        probe = ["./probe", "template", "one", "two"]
        if args.qemu:
            probe += ["firmware"]
        sp.run(probe, cwd=root, env=env, check=True)
        for label in ("one", "two"):
            verify((root / label).read_bytes(), template, label.encode())

        if args.qemu:
            emulate(root, args.qemu.resolve())


def emulate(root, build):
    cross = os.environ.get("CROSS_COMPILE", "aarch64-linux-gnu-")
    subdir = build / "arch/arm64/kernel/pi"
    pi = ["oneli-fdt-test", "lib-fdt", "lib-fdt_ro", "lib-fdt_rw", "lib-fdt_addresses", "lib-fdt_wip"]
    string = ["memcpy", "memset", "memcmp", "memchr", "strlen", "strnlen", "strcmp", "strrchr"]
    sp.run([cross + "as", HERE / "pi_qemu.S", "-o", "entry.o"], cwd=root, check=True)
    sp.run([cross + "ld", "-T", HERE / "pi_qemu.lds", "-o", "abi-test", "entry.o",
            *(subdir / (name + ".pi.o") for name in pi), subdir / "oneli-fdt-template.o",
            *(build / "arch/arm64/lib" / (name + ".o") for name in string)],
           cwd=root, check=True)
    sp.run(["qemu-aarch64", "./abi-test"], cwd=root, check=True, timeout=30)
    print("AArch64 PI objects under QEMU user mode: 2 fallbacks, 1 publication")


if __name__ == "__main__":
    main()
