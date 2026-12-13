# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a native host probe only. No target boot image or persistent DTB."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from test_usb_delivery_r34 import STOCK_SHA, ZIP_SHA, check, digest, dt
import gzip
import json

DTC = "2d10aa2afe35527728db30b35ec491ecb6959e5c"
DTB = "a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2"
RM = "/reserved-memory/"
ADSP = RM + "memory@85700000"
SPI = "/soc@0/pinctrl@f100000/qup-spi13-cs-state"
POOL = RM + "test-pool"
MIRROR = RM + "header@100600000"
NEW = "/memory@80000000"
OLD = "/memory@a0000000"
BLOCK = 2**21


def identity(path, template):
    raw = path.read_bytes()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    check(digest(raw) == STOCK_SHA, "six-tree export identity")
    trees = json.loads(raw)["per_fdt"]
    check(len(trees) == 6, "six trees")
    base, = [t for t in trees if t["provenance"].get("offset_in_dtb_region") == 0]
    stock, = [n for n in base["node_index"] if n.get("phandle") == 0x96]
    check(stock["path"] == RM+"adsp_region@85700000" and
          stock["reg_cells"] == [0, 0x85700000, 0, 0x2800000], "stock ADSP identity")
    check(dt["u32"](template[ADSP].props["reg"]) == stock["reg_cells"] and
          dt["onecell"](template[ADSP], "phandle") == 0xb4 and
          dt["onecell"](template[SPI], "phandle") == 0x96 and
          template[SPI].props["pins"] == b"gpio51\0", "ADSP/SPI collision")


def intervals(blob):
    words = struct.unpack(">" + "QQ" * (len(blob)//16), blob)
    return [(x, x+n) for x, n in zip(words[::2], words[1::2])]


def verify(raw, template, variant):
    # Independent byte-level walk and interval oracle. No libfdt calls.
    t = dt["parse_fdt"](raw)
    check(len(raw) == struct.unpack_from(">I", raw, 4)[0], "packed size")
    rsv = struct.unpack_from(">I", raw, 16)[0]
    a, n, z, end = struct.unpack_from(">QQQQ", raw, rsv)
    check((a, n, z, end) == (0x100600000, BLOCK, 0, 0), "reservation header")
    additions = {NEW, POOL, MIRROR, RM+"secure@a1200000", RM+"fixed@a1400000"}
    check(set(t)-set(template) == additions and set(template)-set(t) == {OLD}, "topology change")
    for p, original in template.items():
        if p not in (OLD, "/chosen"):
            check(t[p].props == original.props, "changed diagnostic property " + p)
    for p in ("/soc@0/ufshc@1d84000", "/soc@0/phy@1d80000", "/soc@0/mmc@8804000"):
        check(t[p].status() == "disabled", "storage enabled")
    check(t["/soc@0/usb@a600000"].effective and "/aliases" in t, "diagnostic identity")
    refs, errors = dt["phandle_report"](t)
    check(not errors and any(r["consumer"] == "/soc@0/remoteproc@3000000" and
                             r["provider"] == ADSP for r in refs), "diagnostic references")
    chosen = t["/chosen"].props
    usable = [(0x80000000, 0xef000000), (0x100000000, 0x108000000)]
    banks = [(0x80000000, 0xf0000000), (0x100000000, 0x110000000)]
    check(t[NEW].props["device_type"] == b"memory\0" and
          intervals(t[NEW].props["reg"]) == banks and
          intervals(chosen["linux,usable-memory-range"]) == usable, "banks/usable")
    start, stop = 0x100200000, 0x100400000
    expected = dict(template["/chosen"].props)
    expected.update({"bootargs": b"console=tty0 test=" + variant + b"\0",
                     "linux,initrd-start": struct.pack(">Q", start),
                     "linux,initrd-end": struct.pack(">Q", stop),
                     "linux,usable-memory-range": chosen["linux,usable-memory-range"],
                     "test,adsp-region": t[ADSP].props["phandle"], "kaslr-seed": bytes(8)})
    check(chosen == expected, "chosen integrity")
    check(t[MIRROR].props == {"reg": struct.pack(">QQ", a, n)} and
          t[RM+"secure@a1200000"].props == {"reg": struct.pack(">QQ", 0xa1200000, BLOCK),
                                            "no-map": b""} and
          t[RM+"fixed@a1400000"].props == {"reg": struct.pack(">QQ", 0xa1400000, BLOCK//2)},
          "static import")
    occupied = [(start, stop)]
    for p, node in t.items():
        if p.startswith(RM) and p != POOL:
            span, = intervals(node.props["reg"])
            occupied.append(span)
    occupied.sort()
    check(all(any(lo <= x < y <= hi for lo, hi in usable) for x, y in occupied)
          and all(y <= z for (_, y), (z, _) in zip(occupied, occupied[1:])), "static conflicts")
    pool = t[POOL].props
    check(pool == {"size": struct.pack(">Q", BLOCK), "alignment": struct.pack(">Q", BLOCK),
                   "alloc-ranges": struct.pack(">QQ", 0x100000000, 4*BLOCK)}, "dynamic request")
    lo, hi = intervals(pool["alloc-ranges"])[0]
    # Exhaust all aligned slots independently of the C top-down search.
    slots = [x for x in range(lo, hi, BLOCK)
             if all(y <= x or z >= x+BLOCK for z, y in occupied)]
    check(slots == [0x100000000, 0x100400000] and max(slots)+BLOCK == a, "dynamic placement")
    print(f"oracle nodes={len(t)} static={len(occupied)-1} slots={len(slots)} "
          f"post-consumption-sha256={digest(raw)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtc", type=Path)
    parser.add_argument("producer", type=Path)
    parser.add_argument("stock", type=Path)
    parser.add_argument("--sanitize", action="store_true")
    args = parser.parse_args()
    lib = args.dtc.resolve() / "libfdt"
    git = ["git", "-C", str(lib.parent)]
    check(sp.check_output(git+["rev-parse", "HEAD"]).decode().strip() == DTC and
          not sp.check_output(git+["status", "--porcelain", "--", "libfdt"]), "libfdt checkout")
    h = hashlib.sha256()
    with args.producer.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    check(h.hexdigest() == ZIP_SHA, "producer identity")
    with zipfile.ZipFile(args.producer) as z:
        data = z.read("release/sm8475-motorola-oneli.dtb")
    check(digest(data) == DTB, "diagnostic identity")
    template = dt["parse_fdt"](data)
    identity(args.stock, template)
    sources = "fdt fdt_ro fdt_rw fdt_wip fdt_addresses fdt_empty_tree fdt_sw fdt_check".split()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root/"template").write_bytes(data)
        flags = ["-std=gnu11", "-Wall", "-Wextra", "-Werror", "-O1", "-fstack-usage", "-no-pie"]
        if args.sanitize:
            flags += ["-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                      "-fno-omit-frame-pointer"]
        sp.run(["gcc", *flags, "-I", lib, HERE/"probe.c", *(lib/(s+".c") for s in sources),
                "-o", "probe"], cwd=root, check=True)
        if not args.sanitize:
            symbols = sp.check_output(["nm", "-u", "probe"], cwd=root).decode()
            check(not re.search(r"\b(malloc|calloc|realloc|free|aligned_alloc)\b", symbols), "heap import")
            for line in (root/"probe-probe.su").read_text().splitlines():
                if "adapter.h" in line or ":run\t" in line:
                    print("host frame", line.split(":")[-1], file=sys.stderr)
        env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
                   UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
        sp.run(["./probe", "template", "one", "two"], cwd=root, check=True, env=env)
        for label in ("one", "two"):
            verify((root/label).read_bytes(), template, label.encode())
    print("PASS single-tree host proof")


if __name__ == "__main__":
    main()
