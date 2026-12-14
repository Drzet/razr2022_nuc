#!/usr/bin/env python3
"""Immutable loader-fixup release binding, owner-local pack/verify only.

Reuse the N1 historical Test 5 and v4 checks. No downloads, device access,
arbitrary identity overrides, or executable publication. Three closed entries.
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

v, rd, require, r43 = n1.v, n1.rd, n1.require, n1.r43
RELEASE = "7.3.0-rc6-gf7de4e49f691"
KERNEL = "f7de4e49f6918286f511c3d980f74737b8cc349c"
PROJECT = "2a0c9fa54e7e004afda13a20a5483005043a4c57"
COORDINATOR = "e7050d215e0600706f4351900306d1435c36f3d0"
USERSPACE = "583b19c09e4e41c8f6cacc7a9f126fa72f9e7893"
PRODUCER_ID = 16805312634
PRODUCER = (84838987, "105c76155d0220c5beb76bf00110dec07ca91a205fcdebf29312a8930f35d2f5")
PRODUCER_MEMBERS = 57
MANIFEST = "60e899ef0d929f95d6cce3466cb506fce67dd61954a1b2a350acf77f2e4f10ff"
IMAGE = (37030400, "537d2c50839626882062e1511918f000a3ecda49709ab0b7ccbb701794a1e14a")
IMAGE_HEADER = (0, 37748736, 10)
CONFIG = "21b39f49d35e781a080e4a0377c6e0901ad861602a030c6ce6e28ad3f41363b6"
DTB = (108559, "4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065")
DTB_OFFSET = 26050560
ENTRIES = MappingProxyType({
    "diagnostic": ((712616, "d479b2193f22eca876bba19de4e8867d2ae0f34a31d87bd93c83483e23adb634"), None),
    "41": ((712632, "e70807474fdd5cd5d6a254dc7588f2c3148bc40a349152bfc75974c21301290d"), b"N1_CALIBRATION_41_SECONDS"),
    "379": ((712640, "cde825399fc3c5645150de50d484587065034578995b85c0e17a613e4b510acd"), b"N1_CALIBRATION_379_SECONDS"),
})
MARKERS = (b"N1_CALIBRATION_41_SECONDS", b"N1_CALIBRATION_379_SECONDS")


class LoaderFixup:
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
        n1.pinned_bytes(kernel, IMAGE, "loader-fixup Image")
        require(kernel[56:60] == b"ARM\x64" and
                struct.unpack_from("<QQQ", kernel, 8) == IMAGE_HEADER,
                "loader-fixup ARM64 Image header")
        require(b"Linux version " + RELEASE.encode() + b" " in kernel,
                "loader-fixup kernel release")
        dtb = kernel[DTB_OFFSET:DTB_OFFSET+DTB[0]]
        n1.pinned_bytes(dtb, DTB, "embedded DTB")
        require(kernel.count(dtb) == 1, "embedded DTB multiplicity")

    def check_init(self, init):
        pin, marker = ENTRIES[self.entry]
        n1.pinned_bytes(init, pin, "qualified Debian entry")
        rd.static_init(init)
        require(all(x in init for x in (RELEASE.encode()+b"\0",
                    b"oneli_fdt_status\0", b"oneli_fdt_reason\0")) and
                not any(x in init for x in (n1.RELEASE.encode(), b"N1_QEMU_CASE",
                    b"n1-qemu-mismatched-release", b"N1Q FIXTURE")),
                "entry markers/release")
        require(all(init.count(m+b"\0") == 1 and init.count(m) == 1
                    if m == marker else m not in init for m in MARKERS),
                "entry calibration marker mismatch")

    check_template = staticmethod(n1.N1.check_template)

    def identity(self):
        pin, marker = ENTRIES[self.entry]
        result = dict(kernel=KERNEL, project=PROJECT, coordinator=COORDINATOR,
                      kernel_artifact=PRODUCER_ID, kernel_zip_sha256=PRODUCER[1],
                      producer_manifest_sha256=MANIFEST, image_sha256=IMAGE[1],
                      config_sha256=CONFIG, dtb_sha256=DTB[1], release=RELEASE,
                      userspace=USERSPACE, entry=self.entry,
                      consumer="accepted-local-debian-arm64-loader-fixup-"+self.entry,
                      init_bytes=pin[0], init_sha256=pin[1],
                      compiler_specs_sha256=n1.COMPILER_SPECS,
                      stock_archive_sha256=n1.STOCK_ARCHIVE[1],
                      dtbo_sha256=n1.PRIVATE["dtbo.img"][1],
                      n1_wrapper_sha256=v.sha(Path(n1.__file__).read_bytes()))
        if marker is not None:
            result.update(calibration_seconds=int(self.entry), calibration_marker=marker.decode("ascii"))
        return result


def producer(path):
    n1.pinned_file(path, PRODUCER, "loader-fixup producer ZIP")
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
        LoaderFixup.check_kernel(kernel)
        require(kernel[DTB_OFFSET:DTB_OFFSET+DTB[0]] == dtb, "embedded DTB mismatch")
        return kernel


def process(command, entry, inputs, archive, kernel_zip, init, aosp, out):
    require(command in ("pack", "verify"), "invalid operation")
    require(entry in ENTRIES, "unknown entry selector")
    require(out.name == "oneli-loader-fixup-"+entry, "entry output name mismatch")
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
    native = LoaderFixup(entry, kernel, v.read(init, 16 << 20))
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
    cli.add_argument("--entry", required=True, choices=("diagnostic", "41", "379"))
    for name in ("inputs", "stock-archive", "producer", "init", "aosp", "out"):
        cli.add_argument("--"+name, required=True, type=Path)
    a = cli.parse_args()
    try:
        result = process(a.command, a.entry, a.inputs, a.stock_archive, a.producer, a.init, a.aosp, a.out)
    except Exception:
        print("HOLD: loader-fixup local identity/pack/readback gate failed; do not use any output.", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
