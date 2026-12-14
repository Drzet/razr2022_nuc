#!/usr/bin/env python3
"""N1 immutable identity binding; private offline pack/verify only.

Reuse R43's Test 5 gate and the existing v4 builder. No downloads, device
operations, calibration, pin overrides or production payload publication.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import struct
import sys
import zipfile

import package_oneli_native_r43 as r43

v = r43.v
rd = v.rd
require = rd.require
RELEASE = "7.3.0-rc6-g991ea663ec98"
KERNEL = "991ea663ec98b8660f43aa2fa790b635dd4b6d2d"
PROJECT = "0a766d154c7b5decedb015c36d6bcb2770397031"
COORDINATOR = "0a01ee9bbc250f46617d51e28bfe0ad90bdcfe87"
PRODUCER = (84913066, "e7cff0fca1242e4b09e3ce9a1c34ef84d1085be66d1573d3033d933a2b6d5ed8")
MANIFEST = "8402eed3877ac9236aecb9fb0774d0c462f29ceb2d0dd0509e8b9aaedb6bfe57"
IMAGE = (37030400, "d7e1baaf4d700f3bde8a800831715713b0dd6a988562eb84130f48be6c36fd3f")
IMAGE_HEADER = (0, 37748736, 10)
DTB = (108559, "4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065")
DTB_OFFSET = 26050560
INIT = (712616, "246f64500d1a10dcdbf527b2bd9e956635d18cf1ddb66ff7e302535edd03d8dd")
USERSPACE = "4d91f0b53259e737e63c89cc44a09580c79a3c3e"
COMPILER_SPECS = "590b57fd3355d2e718617aeb11b1b9b7702fb507d23b8d2843ad214ab13c5220"
STOCK_ARCHIVE = (4353164507, "620117217b2474411ce8f86c9a0e08d9b9fd82f42098c3ab65b1fcd6d976903c")
PRIVATE = {
    "boot.img": (100663296, "287b3b5e3c61dec6a40f2b9203942b57533df206b0ed2ef16ecdb6bbe01e305d"),
    "vendor_boot.img": (100663296, "1c27e22565f6f50919812bfcb5254cea2f3b629d98f5c26a7b54f5ece452036e"),
    "dtbo.img": (24117248, "daf02eb24af55cf4c20569db51b5bca70f0550d035846672ef3054f0c0484bd0"),
    "mainline-diag10.img": (36810752, "2f8c5ceeeff440c99303a5139356895043f959729d3b87a0194de7a4c0091009"),
}


def pinned_file(path, pin, label):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_size == pin[0], label + " file type/size")
    require(r43.hashfile(path) == pin[1], label + " digest")


def pinned_bytes(data, pin, label):
    require((len(data), v.sha(data)) == pin, label + " identity")


class N1:
    release = RELEASE

    def __init__(self, kernel, init):
        self.kernel = kernel
        self.check_kernel(kernel)
        self.check_init(init)
        self.tool_sha = v.sha(Path(__file__).read_bytes())
        self.tool_name = Path(__file__).name

    @staticmethod
    def check_kernel(kernel):
        pinned_bytes(kernel, IMAGE, "N1 Image")
        require(kernel[56:60] == b"ARM\x64" and
                struct.unpack_from("<QQQ", kernel, 8) == IMAGE_HEADER,
                "N1 ARM64 Image header")
        require(b"Linux version " + RELEASE.encode() + b" " in kernel,
                "N1 kernel release")
        pinned_bytes(kernel[DTB_OFFSET:DTB_OFFSET + DTB[0]], DTB, "embedded DTB")

    @staticmethod
    def check_init(init):
        pinned_bytes(init, INIT, "accepted Debian init")
        rd.static_init(init)
        require(all(x in init for x in (RELEASE.encode() + b"\0",
                    b"oneli_fdt_status\0", b"oneli_fdt_reason\0")) and
                not any(x in init for x in (b"N1_QEMU_CASE", b"n1-qemu-mismatched-release",
                                           b"N1Q FIXTURE")), "N1 init markers/release")

    @staticmethod
    def check_template(report):
        # Exact historical template, not the historical replacement producer.
        r43.Native.check_template(report)

    @staticmethod
    def identity():
        return dict(kernel=KERNEL, project=PROJECT, coordinator=COORDINATOR,
                    kernel_artifact=16752336016, kernel_zip_sha256=PRODUCER[1],
                    image_sha256=IMAGE[1], release=RELEASE, userspace=USERSPACE,
                    consumer="accepted-local-debian-arm64", init_sha256=INIT[1],
                    compiler_specs_sha256=COMPILER_SPECS,
                    stock_archive_sha256=STOCK_ARCHIVE[1], dtbo_sha256=PRIVATE["dtbo.img"][1])


def producer(path):
    pinned_file(path, PRODUCER, "N1 producer ZIP")
    with r43.check_archive(path, PRODUCER[1], 80) as z:
        manifest = r43.manifest(z, "release/SHA256SUMS", "release/", 11)
        require(v.sha(manifest) == MANIFEST, "N1 manifest identity")
        source = (f"project={PROJECT}\nkernel={KERNEL}\ncoordinator={COORDINATOR}\n").encode()
        require(z.read("release/source-identity.txt") == source and
                z.read("evidence/kernel-sha.txt") == (KERNEL + "\n").encode() and
                z.read("evidence/project-sha.txt") == (PROJECT + "\n").encode(),
                "N1 producer source identity")
        require(z.read("release/kernel.release") == (RELEASE + "\n").encode(),
                "N1 producer release")
        dtb = z.read("release/sm8475-motorola-oneli.dtb")
        pinned_bytes(dtb, DTB, "producer DTB")
        kernel = z.read("release/Image")
        N1.check_kernel(kernel)
        require(kernel[DTB_OFFSET:DTB_OFFSET + DTB[0]] == dtb, "embedded DTB mismatch")
        return kernel


def check_private(inputs, archive):
    pinned_file(archive, STOCK_ARCHIVE, "stock archive")
    for name, pin in PRIVATE.items():
        pinned_file(inputs / name, pin, name)
    require({name: PRIVATE[name][1] for name in v.PINS} == v.PINS,
            "historical builder pins disagree")
    with (inputs / v.STOCK).open("rb") as f:
        h = f.read(v.PAGE)
    require(len(h) == v.PAGE and not any(h[1584:]), "stock header padding")
    with (inputs / v.TEST5).open("rb") as f:
        t = f.read(v.PAGE)
    require(h[44:1580] == t[44:1580], "stock/Test 5 command line")


def process(command, inputs, archive, kernel_zip, init, aosp, out):
    require(command in ("pack", "verify"), "invalid operation")
    require(stat.S_ISDIR(out.parent.lstat().st_mode) and
            not (out.parent.stat().st_mode & 0o077), "output parent must be private")
    if command == "pack":
        require(not out.exists() and not out.is_symlink(), "output must be fresh")
    else:
        require(stat.S_ISDIR(out.lstat().st_mode) and not (out.stat().st_mode & 0o077) and
                {p.name for p in out.iterdir()} == {v.OUTPUT, "manifest.json"},
                "private output directory contents")
    check_private(inputs, archive)
    kernel = producer(kernel_zip)
    pinned_file(init, INIT, "accepted Debian init")
    native = N1(kernel, v.read(init, 16 << 20))
    require(v.sha(v.read(aosp / "unpack_bootimg.py")) == v.UNPACK, "AOSP unpacker identity")
    args = argparse.Namespace(command=command, inputs=inputs, image=None, init=init,
                              init_sha256=INIT[1], aosp=aosp, out=out, candidate=out / v.OUTPUT)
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
    # Only a sanitized result is returned to the CLI; detailed manifest stays private.
    report = first["output"]
    return dict(status="PASS", private_unsigned=True, runtime_validated=False,
                accepted_inputs=native.identity(), bytes=report["bytes"], sha256=report["sha256"],
                sections=report["sections"], independent_unpack=first["independent_unpack"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("pack", "verify"))
    for name in ("inputs", "stock-archive", "producer", "init", "aosp", "out"):
        cli.add_argument("--" + name, required=True, type=Path)
    a = cli.parse_args()
    try:
        result = process(a.command, a.inputs, a.stock_archive, a.producer, a.init, a.aosp, a.out)
    except Exception:
        # Shared readers may include private paths or values in errors. Never echo them.
        print("HOLD: N1 local identity/pack/readback gate failed; do not use any output.", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
