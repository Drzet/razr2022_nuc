#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Read-only checks for an owner build or boot. Never load a module or open video."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tarfile

IRIS = "kernel/drivers/media/platform/qcom/iris/qcom-iris.ko"
CLOCK = "kernel/drivers/clk/qcom/videocc-sm8450.ko"
COMPAT = b"qcom,sm8450-iris"
FW = "vpu20_4v.mbn"


def require(ok, message):
    if not ok:
        raise SystemExit("STOP: " + message)


def release_check(rel, features=None):
    """Up to in3 the name says it, from margay1 on oneli-features in the module folder."""
    if features is not None:
        lines = features.splitlines()
        require(lines[:1] == ["release " + rel] and "has decoder" in lines, "this kernel does not say that it has the decoder")
        return
    require(re.search(r"-dpdiag-iris\d+-", rel) and "6ae444199945" in rel,
            "expected a separate iris release built from 6ae444199945")


def check_ko(data, rel, iris):
    require(data[:4] == b"\x7fELF" and data[18:20] == b"\xb7\x00", "expected AArch64 ELF")
    require(b"vermagic=" + rel.encode() + b" " in data, "module release mismatch")
    tag = COMPAT if iris else b"qcom,sm8475-videocc"
    require(b"C" + tag + b"\0" in data, "OF match missing for " + tag.decode())


def archive(path):
    require(path.name.startswith("modules-") and path.suffix == ".tar", "use modules-RELEASE.tar")
    rel = path.stem[len("modules-"):]
    prefix = "lib/modules/" + rel + "/"
    hashes = {}
    deps = {}
    features = None
    with tarfile.open(path, "r:") as tar:
        for member in tar:
            if not member.isfile():
                continue
            require(member.name.startswith(prefix), "unexpected archive path " + member.name)
            name = member.name[len(prefix):]
            if name == "oneli-features":
                features = tar.extractfile(member).read().decode()
            if name == "modules.dep":
                for line in tar.extractfile(member).read().decode().splitlines():
                    key, values = line.split(":", 1)
                    deps[key] = values.split()
            if ".ko" not in name.rsplit("/", 1)[-1]:
                continue
            require(name not in hashes, "duplicate module " + name)
            data = tar.extractfile(member).read()
            if name in (IRIS, CLOCK):
                check_ko(data, rel, name == IRIS)
            hashes[name] = hashlib.md5(data).hexdigest()
    release_check(rel, features)
    for name in (IRIS, CLOCK):
        require(name in hashes and name in deps, "missing module or dependency entry " + name)
        for dep in deps[name]:
            require(dep in hashes, "missing dependency " + dep)
    # The stamp is an md5 over the md5 list of all modules, in the order `sort`
    # gave on the build host. That order depends on the language setting there,
    # so accept the same list in any installed language's order, nothing else.
    side = [path.with_suffix(".id"), path.parent / "oneli-modules.md5"]
    want = {f.read_text().strip() for f in side}
    require(len(want) == 1, "the two stamp files differ")
    stamp, order = want.pop(), None
    names = "".join(f"./{n}\n" for n in hashes)
    langs = ["C"] + subprocess.run(["locale", "-a"], capture_output=True, text=True).stdout.split()
    for lang in langs:
        out = subprocess.run(["sort"], input=names, capture_output=True, text=True,
                             env={**os.environ, "LC_ALL": lang}).stdout.split()
        lines = "".join(f"{hashes[n[2:]]}  {n}\n" for n in out)
        if hashlib.md5(lines.encode()).hexdigest() == stamp:
            order = lang
            break
    require(order, "build stamp does not match the archive in any sort order")
    with path.open("rb") as stream:
        hasher = hashlib.sha256()
        for block in iter(lambda: stream.read(1048576), b""):
            hasher.update(block)
        digest = hasher.hexdigest()
    print(f"PASS {rel} {len(hashes)} modules, stamp {stamp} ({order} order), tar SHA256 {digest}")


def checked_firmware(search, fwdir):
    # Wi-Fi Profile B points the loader at a directory of stock symlinks.
    candidate = Path(search) / FW
    require(candidate.is_absolute() and candidate.is_file() and
            candidate.samefile(fwdir / FW), "VPU firmware path does not resolve to the stock file")
    return candidate


def live():
    rel = os.uname().release
    base = Path("/lib/modules") / rel
    mine = base / "oneli-features"
    release_check(rel, mine.read_text() if mine.exists() else None)
    for name in (IRIS, CLOCK):
        check_ko((base / name).read_bytes(), rel, name == IRIS)
    node = Path("/sys/firmware/devicetree/base/soc@0/video-codec@aa00000")
    for key, expected in (("compatible", COMPAT), ("firmware-name", FW.encode()), ("status", b"okay")):
        require((node / key).read_bytes().rstrip(b"\0") == expected, "DT mismatch " + key)
    fwdir = Path("/mnt/fw/image")
    search = Path("/sys/module/firmware_class/parameters/path").read_text().strip()
    blob = checked_firmware(search, fwdir).read_bytes()
    require(blob[:4] == b"\x7fELF", "missing ELF firmware header")
    print("Local firmware SHA256", hashlib.sha256(blob).hexdigest())
    names = {p.parent.name: p.read_text().strip() for p in
             Path("/sys/class/video4linux").glob("video*/name")}
    require("qcom-iris-encoder" not in names.values(), "unexpected Iris encoder")
    dec = [d for d, name in names.items() if name == "qcom-iris-decoder"]
    require(len(dec) == 1 and (Path("/dev") / dec[0]).is_char_device(),
            "expected one Iris decoder, check full modules and probe logs")
    print("PASS decoder registered at /dev/" + dec[0] + ". Firmware startup and frames still untested.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--archive", type=Path)
    mode.add_argument("--live", action="store_true")
    args = parser.parse_args()
    try:
        archive(args.archive) if args.archive else live()
    except (OSError, tarfile.TarError, ValueError) as exc:
        raise SystemExit(f"STOP: {exc}") from exc
