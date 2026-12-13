#!/usr/bin/env python3
"""Round 23 offline only. No firmware download, device access or vendor output."""
import argparse
import json
from pathlib import Path
import platform
import stat
import struct
import subprocess
import sys
import tempfile
import zlib

import oneli_boot_v4_layout as layout
import oneli_v4_ramdisk as rd
from oneli_boot_v4_layout import PAGE, padded, sha
from oneli_v4_ramdisk import require
from package_oneli_usb2diag_v2 import AOSP_COMMIT, IMAGE, RELEASE

STOCK = "boot.img"
VENDOR = "vendor_boot.img"
TEST5 = "mainline-diag10.img"
PINS = {
    STOCK: "287b3b5e3c61dec6a40f2b9203942b57533df206b0ed2ef16ecdb6bbe01e305d",
    VENDOR: "1c27e22565f6f50919812bfcb5254cea2f3b629d98f5c26a7b54f5ece452036e",
    TEST5: "2f8c5ceeeff440c99303a5139356895043f959729d3b87a0194de7a4c0091009",
}
UNPACK = "a9d260978a63bd06a24b6347e7dee8a28ff96639793caea15dff6aa491316308"
OUTPUT = "oneli-v4.PRIVATE.UNSIGNED.img"


def read(path, limit=128 << 20):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= limit,
            f"{path}: expected bounded regular file, no symlinks")
    return path.read_bytes()


def header(stock, kernel, ramdisk):
    h = bytearray(stock[:layout.BOOT_HDR])
    struct.pack_into("<II", h, 8, len(kernel), len(ramdisk))
    struct.pack_into("<I", h, 1580, 0)
    return padded(bytes(h), PAGE)


def split(data):
    report = layout.inspect_boot(data)
    _, k, r, _ = report["sections"]
    kernel, ramdisk = [data[x["offset"]:x["offset"] + x["bytes"]] for x in (k, r)]
    raw = rd.decompress(ramdisk)
    report["generic"] = rd.describe(raw)
    report["reserved_hex"] = data[24:40].hex()
    return report, kernel, ramdisk, raw


def check_kernel(kernel):
    require(sha(kernel) == IMAGE, "wrong Image digest or appended data")
    require(b"Linux version " + RELEASE.encode() + b" " in kernel, "wrong kernel release")


def check_unsigned(data, stock, parts, *, kernel_check=None, release=None):
    report, kernel, ramdisk, raw = parts
    (kernel_check or check_kernel)(kernel)
    require(data[:PAGE] == header(stock, kernel, ramdisk), "changed header or signature")
    require(ramdisk.startswith(rd.MAGIC), "expected legacy LZ4")
    require(not report["trailing_partition_padding"], "unexpected trailer")
    for section in report["sections"]:
        end = section["offset"] + section["bytes"]
        require(not any(data[end:layout.align(end, PAGE)]), "nonzero section padding")
    rd.static_init(rd.parse(raw)[0]["init"].payload(raw))
    report["release"] = RELEASE if release is None else release


def audit(folder, stock_template=False):
    reports = {}
    stock = stock_raw = template = kernel = None
    for name, pin in PINS.items():
        path = folder / name
        try:
            data = read(path)
        except FileNotFoundError:
            reports[name] = {"status": "absent"}
            continue
        require(sha(data) == pin, f"{name}: SHA-256 mismatch, observed {sha(data)}")
        if name == VENDOR:
            report = layout.inspect_vendor(data)
            require([r["type"] for r in report["ramdisk_table"]] == [1], "vendor platform table")
        else:
            report, image, ramdisk, raw = parts = split(data)
            if name == STOCK:
                stock = data[:PAGE]
                stock_raw = raw
            else:
                check_unsigned(data, stock or data[:PAGE], parts)
                report["stock_header_compared"] = stock is not None
                kernel, template = image, raw
                if stock_raw is not None:
                    original, _ = rd.parse(stock_raw)
                    current, _ = rd.parse(raw)
                    # GNU cpio may list the root itself. It is not a new child path.
                    report["stock_path_delta"] = sorted((original.keys() ^ current.keys()) - {"."})
                    common = (original.keys() & current.keys()) - {"init"}
                    report["other_content_delta"] = sorted(
                        key for key in common
                        if original[key].payload(stock_raw) != current[key].payload(raw))
                    report["other_metadata_delta"] = sorted(
                        key for key in common
                        if stock_raw[original[key].start:original[key].body] !=
                        raw[current[key].start:current[key].body])
        reports[name] = dict(report, status="matched")
    if stock_template and stock is not None:
        template = stock_raw
    return reports, stock, kernel, template


def independent(aosp, data, kernel, ramdisk):
    # Execute only a private copy of the exact reviewed standalone unpacker.
    source = read(aosp / "unpack_bootimg.py")
    require(sha(source) == UNPACK, "AOSP unpacker SHA-256 mismatch")
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        script = root / "unpack_bootimg.py"
        script.write_bytes(source)
        boot = root / "verify.img"
        boot.write_bytes(data)
        out = root / "parts"
        subprocess.run([sys.executable, "-I", str(script), "--boot_img", str(boot),
                        "--out", str(out)], check=True, stdout=subprocess.DEVNULL, timeout=60)
        require({p.name for p in out.iterdir()} == {"kernel", "ramdisk"} and
                read(out / "kernel") == kernel and read(out / "ramdisk") == ramdisk,
                "AOSP independent extraction mismatch")


def verify(data, stock, kernel, expected_raw, aosp, *, kernel_check=None, release=None):
    report, actual, ramdisk, raw = parts = split(data)
    check_unsigned(data, stock, parts, kernel_check=kernel_check, release=release)
    require(actual == kernel and raw == expected_raw, "kernel or newc content changed")
    require(ramdisk == rd.compress(expected_raw), "noncanonical compression")
    independent(aosp, data, kernel, ramdisk)
    return report


def process(args, *, native=None):
    # Round 43 caller provides an independently pinned replacement, never
    # mutates the historical Image/release constants or selects stock recipe.
    require(native is None or (args.command in ("pack","verify") and not args.image),
            "native replacement requires the exact Test 5 archive")
    reports, stock, kernel, template = audit(args.inputs, bool(getattr(args, "image", None)))
    missing = [k for k, v in reports.items() if v["status"] == "absent"]
    if args.command == "audit":
        return reports
    if args.image:
        kernel = read(args.image)
        check_kernel(kernel)
        if TEST5 in missing:
            missing.remove(TEST5)
    require(not missing, "missing baseline: " + ", ".join(missing))
    if not args.image:
        require(not reports[TEST5]["stock_path_delta"] and not reports[TEST5]["other_content_delta"],
                "stock/Test 5 archive paths or non-init payloads differ, review audit")
    if native is not None:
        native.check_template(reports[TEST5])
        kernel = native.kernel
        native.check_kernel(kernel)
    init = read(args.init, 16 << 20)
    require(sha(init) == args.init_sha256, "replacement init SHA-256 mismatch")
    require(sha(init) != reports.get(TEST5, {}).get("generic", {}).get("init_sha256"),
            "refusing unchanged Test 5 init")
    if native is not None:
        native.check_init(init)
    raw = rd.replace(template, init)
    if args.command == "pack":
        ramdisk = rd.compress(raw)
        data = header(stock, kernel, ramdisk) + padded(kernel, PAGE) + padded(ramdisk, PAGE)
    else:
        data = read(args.candidate)
    report = verify(data, stock, kernel, raw, args.aosp,
                    kernel_check=native.check_kernel if native else None,
                    release=native.release if native else None)
    manifest = dict(inputs=reports, init_sha256=sha(init), output=report,
                    template=STOCK if args.image else TEST5, independent_unpack="pass",
                    tools=dict(python=platform.python_version(), implementation=platform.python_implementation(),
                               liblz4=rd.lz.LZ4_versionString().decode(), block_bytes=rd.BLOCK,
                               codec="LZ4_compress_default", zlib=zlib.ZLIB_RUNTIME_VERSION,
                               aosp_commit=AOSP_COMMIT, unpack_sha256=UNPACK,
                               scripts={p.name: sha(p.read_bytes()) for p in
                                        [Path(__file__), Path(layout.__file__), Path(rd.__file__),
                                         Path(__file__).with_name("package_oneli_usb2diag_v2.py")]}))
    if native is not None:
        # Keep hashes and structural metadata but omit raw command lines.
        for item in [*reports.values(), report]:
            item.pop("cmdline", None)
        manifest["accepted_inputs"] = native.identity()
        manifest["template_release"] = RELEASE
        manifest["template_image_sha256"] = IMAGE
        manifest["private_unsigned"] = True
        manifest["runtime_validated"] = False
        manifest["tools"]["scripts"][Path(native.__class__.__module__.replace(".", "/")).name + ".py"] = native.tool_sha
    if args.command == "pack":
        args.out.mkdir(mode=0o700, exist_ok=False)
        with (args.out / OUTPUT).open("xb") as f:
            f.write(data)
        with (args.out / "manifest.json").open("x") as f:
            f.write(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("audit", "pack", "verify"):
        command = sub.add_parser(name)
        command.add_argument("--inputs", type=Path, required=True, help="stock pair and Test 5 directory")
        if name != "audit":
            command.add_argument("--image", type=Path, help="stock archive reconstruction with pinned standalone Image instead of Test 5 template")
            command.add_argument("--init", type=Path, required=True)
            command.add_argument("--init-sha256", required=True)
            command.add_argument("--aosp", type=Path, required=True)
            command.add_argument("--out" if name == "pack" else "--candidate", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = process(args)
    except (ValueError, OSError, subprocess.SubprocessError, zlib.error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))
    if args.command == "audit" and any(v["status"] == "absent" for v in result.values()):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
