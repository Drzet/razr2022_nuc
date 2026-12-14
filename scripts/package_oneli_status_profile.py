#!/usr/bin/env python3
"""Single immutable loader status-profile identity, owner-local pack/verify only.

Reuse the exact loader-fixup producer, N1 private inputs and v4 Test 5 builder.
No changes to legacy bindings, no runtime selection or identity overrides.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import sys

import package_oneli_loader_fixup as prior

n1, v, rd, require = prior.n1, prior.v, prior.rd, prior.require
INIT = (712632, "bee78b7b342edd803b083d1be7880e60f6da18728a70e6beb900afe0f53740cd")
MARKER = b"N1_LOADER_STATUS_PROFILE_V1"
USERSPACE = "5be20e0474854f7adae3b966ca8c0f335f1932a3"
OUTPUT_DIR = "oneli-loader-fixup-status-profile"


class StatusProfile(prior.LoaderFixup):
    def __init__(self, kernel, init):
        self.kernel = kernel
        self.check_kernel(kernel)
        self.check_init(init)
        self.tool_name = Path(__file__).name
        self.tool_sha = v.sha(Path(__file__).read_bytes())

    @staticmethod
    def check_init(init):
        n1.pinned_bytes(init, INIT, "qualified Debian status profile")
        rd.static_init(init)
        require(all(x in init for x in (prior.RELEASE.encode()+b"\0",
                    b"oneli_fdt_status\0", b"oneli_fdt_reason\0")) and
                not any(x in init for x in (n1.RELEASE.encode(), b"N1_QEMU_CASE",
                    b"n1-qemu-mismatched-release", b"N1Q FIXTURE")),
                "profile markers/release")
        require(init.count(MARKER+b"\0")==1 and init.count(MARKER)==1 and
                not any(m in init for m in prior.MARKERS),
                "status profile marker mismatch")

    def identity(self):
        return dict(kernel=prior.KERNEL, project=prior.PROJECT, coordinator=prior.COORDINATOR,
                    kernel_artifact=prior.PRODUCER_ID, kernel_zip_sha256=prior.PRODUCER[1],
                    producer_manifest_sha256=prior.MANIFEST, image_sha256=prior.IMAGE[1],
                    config_sha256=prior.CONFIG, dtb_sha256=prior.DTB[1], release=prior.RELEASE,
                    userspace=USERSPACE, entry="status-profile",
                    consumer="accepted-local-debian-arm64-loader-fixup-status-profile",
                    profile_marker=MARKER.decode("ascii"), init_bytes=INIT[0], init_sha256=INIT[1],
                    compiler_specs_sha256=n1.COMPILER_SPECS,
                    stock_archive_sha256=n1.STOCK_ARCHIVE[1], dtbo_sha256=n1.PRIVATE["dtbo.img"][1],
                    n1_wrapper_sha256=v.sha(Path(n1.__file__).read_bytes()),
                    loader_fixup_wrapper_sha256=v.sha(Path(prior.__file__).read_bytes()))


def process(command, inputs, archive, kernel_zip, init, aosp, out):
    require(command in ("pack", "verify"), "invalid operation")
    require(out.name == OUTPUT_DIR, "profile output name mismatch")
    require(stat.S_ISDIR(out.parent.lstat().st_mode) and
            not (out.parent.stat().st_mode & 0o077), "output parent must be private")
    if command == "pack":
        require(not out.exists() and not out.is_symlink(), "output must be fresh")
    else:
        require(stat.S_ISDIR(out.lstat().st_mode) and not (out.stat().st_mode & 0o077) and
                {p.name for p in out.iterdir()} == {v.OUTPUT, "manifest.json"},
                "private output directory contents")
        require(all(stat.S_ISREG(p.lstat().st_mode) and not (p.lstat().st_mode & 0o077)
                    for p in out.iterdir()), "private saved file type/mode")
    n1.check_private(inputs, archive)
    kernel = prior.producer(kernel_zip)
    n1.pinned_file(init, INIT, "qualified Debian status profile")
    native = StatusProfile(kernel, v.read(init, 16 << 20))
    require(v.sha(v.read(aosp/"unpack_bootimg.py")) == v.UNPACK, "AOSP unpacker identity")
    args = argparse.Namespace(command=command, inputs=inputs, image=None, init=init,
                              init_sha256=INIT[1], aosp=aosp, out=out, candidate=out/v.OUTPUT)
    previous = os.umask(0o077)
    try:
        first = v.process(args, native=native)
        if command == "pack":
            args.command = "verify"
            require(v.process(args, native=native) == first, "saved image verification mismatch")
        require(json.loads(v.read(out/"manifest.json", 16 << 20)) == first,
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
    for name in ("inputs", "stock-archive", "producer", "init", "aosp", "out"):
        cli.add_argument("--"+name, required=True, type=Path)
    a = cli.parse_args()
    try:
        result = process(a.command, a.inputs, a.stock_archive, a.producer, a.init, a.aosp, a.out)
    except Exception:
        print("HOLD: status profile local identity/pack/readback gate failed; do not use any output.", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
