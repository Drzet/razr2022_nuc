#!/usr/bin/env python3
"""Immutable CHOSEN reporting release binding, owner-local pack/verify only.

Reuse the N1 historical Test 5 and v4 checks. No downloads, device access,
arbitrary identity overrides, or executable publication. Two closed entries.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import struct
import sys
from types import MappingProxyType

import package_oneli_n1 as n1
import package_oneli_loader_fixup as old_loader
import package_oneli_status_profile as old_status

v, rd, require, r43 = n1.v, n1.rd, n1.require, n1.r43
RELEASE = "7.3.0-rc6-g931a386b0fe0"
KERNEL = "931a386b0fe03a7cf4120053cd7203ba1095709d"
PROJECT = "c9d6bb9096fc29484169dc2d57b8882b03ebb4d2"
COORDINATOR = "4f1b296a8b67c85d022d235cab5dca5bdc64379a"
USERSPACE = "f9015aac954ee1fbc63bbcffc342f5250960561a"
PRODUCER_ID = 16819558627
PRODUCER = (84858867, "4a143be15a20531bb9b97e6952573ac09ebbd16fbfe6f9b2ba8c2fcdcbaff4a5")
PRODUCER_MEMBERS = 69
MANIFEST = "103cef4cec00d9a0a8ca09c95f53ea77b185c7abb031355d3d82c861b3cf1cea"
IMAGE = (37030400, "c8da9ff220c97377133c84eac29f360550d6596c48b087c9f50e7af119650112")
IMAGE_HEADER = (0, 37748736, 10)
CONFIG = "21b39f49d35e781a080e4a0377c6e0901ad861602a030c6ce6e28ad3f41363b6"
DTB = (108559, "4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065")
DTB_OFFSET = 26050560
ENTRIES = MappingProxyType({
    "profile": ((712832, "e19a6813776502d29b54f02202d6a37478374416975b43e661bc961f97d4b5a5"), b"N1_CHOSEN_SITE_PROFILE_V1"),
    "41": ((712832, "0fe497a7b30c6cd74e0f706904958892bf1a6fd55e43dac9de5442226d46e23a"), b"N1_CHOSEN_CONTROL_41_SECONDS_V1"),
})
MARKERS = tuple(x[1] for x in ENTRIES.values())


class ChosenSite:
    release = RELEASE

    def __init__(self, entry, kernel, init):
        require(entry in ENTRIES, "unknown entry selector")
        self.entry = entry
        self.kernel = kernel
        self.check_kernel(kernel)
        self.check_init(init)
        self.tool_name = Path(__file__).name
        self.tool_sha = v.sha(Path(__file__).read_bytes())

    @staticmethod
    def check_kernel(kernel):
        n1.pinned_bytes(kernel, IMAGE, "chosen-site Image")
        require(kernel[56:60] == b"ARM\x64" and
                struct.unpack_from("<QQQ", kernel, 8) == IMAGE_HEADER,
                "chosen-site ARM64 Image header")
        require(b"Linux version " + RELEASE.encode() + b" " in kernel,
                "chosen-site kernel release")
        dtb = kernel[DTB_OFFSET:DTB_OFFSET+DTB[0]]
        n1.pinned_bytes(dtb, DTB, "embedded DTB")
        require(kernel.count(dtb) == 1, "embedded DTB multiplicity")

    def check_init(self, init):
        pin, marker = ENTRIES[self.entry]
        n1.pinned_bytes(init, pin, "qualified Debian entry")
        rd.static_init(init)
        require(all(x in init for x in (RELEASE.encode()+b"\0",
                    b"oneli_fdt_status\0", b"oneli_fdt_reason\0", b"oneli_fdt_site\0")) and
                not any(x in init for x in (n1.RELEASE.encode(), old_loader.RELEASE.encode(),
                    old_status.MARKER, *old_loader.MARKERS, b"N1_QEMU_CASE",
                    b"n1-qemu-mismatched-release", b"N1Q FIXTURE")),
                "entry markers/release")
        require(all(init.count(m+b"\0") == 1 and init.count(m) == 1
                    if m == marker else m not in init for m in MARKERS),
                "entry profile marker mismatch")

    check_template = staticmethod(n1.N1.check_template)

    def identity(self):
        pin, marker = ENTRIES[self.entry]
        result = dict(kernel=KERNEL, project=PROJECT, coordinator=COORDINATOR,
                      kernel_artifact=PRODUCER_ID, kernel_zip_sha256=PRODUCER[1],
                      producer_manifest_sha256=MANIFEST, image_sha256=IMAGE[1],
                      config_sha256=CONFIG, dtb_sha256=DTB[1], release=RELEASE,
                      userspace=USERSPACE, entry=self.entry,
                      consumer="accepted-local-debian-arm64-chosen-site-"+self.entry,
                      init_bytes=pin[0], init_sha256=pin[1],
                      compiler_specs_sha256=n1.COMPILER_SPECS,
                      stock_archive_sha256=n1.STOCK_ARCHIVE[1],
                      dtbo_sha256=n1.PRIVATE["dtbo.img"][1],
                      n1_wrapper_sha256=v.sha(Path(n1.__file__).read_bytes()))
        result["profile_marker"] = marker.decode("ascii")
        if self.entry == "41":
            result.update(calibration_seconds=41, calibration_marker=marker.decode("ascii"))
        return result


def producer(path):
    n1.pinned_file(path, PRODUCER, "chosen-site producer ZIP")
    with r43.check_archive(path, PRODUCER[1], PRODUCER_MEMBERS) as z:
        manifest = r43.manifest(z, "release/SHA256SUMS", "release/", 11)
        require(v.sha(manifest) == MANIFEST, "producer manifest identity")
        source = (f"project={PROJECT}\nkernel={KERNEL}\ncoordinator={COORDINATOR}\n").encode()
        require(z.read("release/source-identity.txt") == source and
                z.read("evidence/kernel-sha.txt") == (KERNEL+"\n").encode() and
                z.read("evidence/project-sha.txt") == (PROJECT+"\n").encode(),
                "producer source identity")
        require(z.read("release/kernel.release") == (RELEASE+"\n").encode(),
                "producer release")
        require(v.sha(z.read("release/kernel.config")) == CONFIG, "producer config identity")
        dtb = z.read("release/sm8475-motorola-oneli.dtb")
        n1.pinned_bytes(dtb, DTB, "producer DTB")
        kernel = z.read("release/Image")
        ChosenSite.check_kernel(kernel)
        require(kernel[DTB_OFFSET:DTB_OFFSET+DTB[0]] == dtb, "embedded DTB mismatch")
        return kernel


def process(command, entry, inputs, archive, kernel_zip, init, aosp, out):
    require(command in ("pack", "verify"), "invalid operation")
    require(entry in ENTRIES, "unknown entry selector")
    require(out.name == "oneli-chosen-site-"+entry, "entry output name mismatch")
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
    kernel = producer(kernel_zip)
    pin, _ = ENTRIES[entry]
    n1.pinned_file(init, pin, "qualified Debian entry")
    native = ChosenSite(entry, kernel, v.read(init, 16 << 20))
    require(v.sha(v.read(aosp/"unpack_bootimg.py")) == v.UNPACK, "AOSP unpacker identity")
    args = argparse.Namespace(command=command, inputs=inputs, image=None, init=init,
                              init_sha256=pin[1], aosp=aosp, out=out, candidate=out/v.OUTPUT)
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
    cli.add_argument("--entry", required=True, choices=("profile", "41"))
    for name in ("inputs", "stock-archive", "producer", "init", "aosp", "out"):
        cli.add_argument("--"+name, required=True, type=Path)
    a = cli.parse_args()
    try:
        result = process(a.command, a.entry, a.inputs, a.stock_archive, a.producer, a.init, a.aosp, a.out)
    except Exception:
        print("HOLD: chosen-site local identity/pack/readback gate failed; do not use any output.", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
