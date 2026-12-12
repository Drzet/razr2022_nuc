#!/usr/bin/env python3
"""Offline metadata test, not ABL emulation or permission to edit a DTB.
Run from a checkout with the existing check-oneli-dtb.py next to this file:
  python3 tests/scripts/test-oneli-dt-selection-compat.py PRODUCER.zip ROUND9.zip
The original archives are read only. Stock tuples are a projection of the
pinned VPU compact JSON and source report, not measurements of the handset.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import zipfile

PRODUCER = "b7e9e2ceb7f9ab827d8a3781302cd37294cf38c6043246f0a2bd29fd4526f7a1"
ROUND9 = "49b39e47379f84286075988c990dac0c6e280c85133464f7f95574b08dbdfd21"
DTB = "a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2"
PE = "5e6db9577a35ec5a5e9c848e271e13048b9ba71a47311d64f0a29b78500eb3ca"
STOCK_REF = "c0a2ae91156f14d9000c9a159cd3178fd31fbb0b"
STOCK_BLOB = "51a3ea64119a4f39de7be2197f1d706a97f5f939"
BASE_TUPLES = ((530, 65536), (540, 65536))
PVT_MSM = ((531, 65536), (540, 65536), (530, 65536))
OVERLAY_BOARDS = ((69, 45488), (69, 45728), (69, 41216), (69, 49152))
# Required external fixups established by the retained report for ALL overlays.
# Not an exhaustive target list; one missing target suffices to reject reuse.
REQUIRED_SYMBOLS = ("fsa4480", "reserved_memory")
SOC_BIT = 1 << 55
PMIC_BITS = sum(1 << n for n in range(20, 51, 2))
FULL_MASK = 0x00d5555555540000


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checked_zip(path, digest, manifest):
    assert sha(path.read_bytes()) == digest, "archive identity"
    z = zipfile.ZipFile(path)
    assert z.testzip() is None, "ZIP CRC"
    assert len(set(z.namelist())) == len(z.namelist()), "duplicate member"
    prefix = manifest.rpartition("/")[0]
    for line in z.read(manifest).decode().splitlines():
        h, name = line.split(maxsplit=1)
        name = name.removeprefix("./")
        assert sha(z.read(f"{prefix}/{name}" if prefix else name)) == h, name
    return z


def cells(*pairs):
    return b"".join(struct.pack(">II", *pair) for pair in pairs)


def soc_eligible(raw, soc):
    # 0x6e454/468/488: absent, empty or nonmultiple of 8 skips tuple loop.
    # 0x711e8..0x7120c: compare low 16 bits, set bit55.
    # 0x71450..0x71514: encoded subtype mismatch can clear that bit.
    # All source tuples here have zero encoded subtype (default allowed).
    # Only the ordinary source-backed subtype-zero case is modeled. Do not
    # claim rank, revision fit, other root checks, or multi-entry winner.
    if not raw or len(raw) % 8:
        return False
    pairs = list(struct.iter_unpack(">II", raw))
    if any(chip & 0xff0000 for chip, _ in pairs):
        return None  # nonzero subtype is outside this limited test
    if soc is None:
        return None
    return any((chip & 0xffff) == (soc & 0xffff) for chip, _ in pairs)


def exact_mask(mask):
    # 0x6ef94..0x6efa4: BICS required mask against achieved bits.
    return mask & FULL_MASK == FULL_MASK


def check_inputs(producer, evidence):
    with checked_zip(producer, PRODUCER, "release/SHA256SUMS") as z:
        raw = z.read("release/sm8475-motorola-oneli.dtb")
    assert sha(raw) == DTB and len(raw) == 108326
    with checked_zip(evidence, ROUND9, "SHA256SUMS") as z:
        idx = json.loads(z.read("abl-round9-targeted-index.json"))
        assert idx["pe_sha256"] == PE
        pc = {}
        for name in z.namelist():
            if name.endswith("disassembly.txt"):
                for line in z.read(name).decode().splitlines():
                    if len(line) > 10 and line[8:10] == "  " and all(c in "0123456789abcdef" for c in line[:8]):
                        pc[int(line[:8], 16)] = " ".join(line[10:].split())
    # Guard the specific predicates this host model uses, not the whole loader.
    for addr, insn in {
        0x6e454: "cbz x8, #0x6e5e8", 0x6e468: "b.lt #0x6e5e8",
        0x6e488: "cbnz w8, #0x6e5e8", 0x711f0: "ldrh w8, [x8]",
        0x711f4: "subs w8, w8, w0, uxth", 0x71208: "orr x8, x8, #0x80000000000000",
        0x713e0: "and w8, w0, #0xff0000", 0x7148c: "cbnz w8, #0x714a8",
        0x6ebec: "tbz w8, #0, #0x6ef3c", 0x6e814: "cbz x8, #0x6ea64",
        0x6e94c: "bl #0x71e20", 0x71fe8: "add w8, w8, #0x14",
        0x6ef94: "mov x8, #0x55540000", 0x6ef98: "movk x8, #0x5555, lsl #32",
        0x6ef9c: "movk x8, #0xd5, lsl #48", 0x6efa0: "bics x8, x8, x9",
        0x6e038: "bl #0x6ef88", 0x6e040: "cbz w8, #0x6e0ac",
        0x6e0a4: "strb w8, [x9, #0xcb8]",
    }.items():
        assert pc[addr] == insn, (hex(addr), pc.get(addr), insn)
    spec = importlib.util.spec_from_file_location("oneli_dtb", Path(__file__).with_name("check-oneli-dtb.py"))
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    return parser.parse_fdt(raw)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("producer", type=Path)
    ap.add_argument("evidence", type=Path)
    args = ap.parse_args()
    nodes = check_inputs(args.producer, args.evidence)
    root = nodes["/"].props
    original = root.get("qcom,msm-id")
    assert original is None and "qcom,board-id" not in root and "qcom,pmic-id" not in root
    assert "/__symbols__" not in nodes
    assert "/reserved-memory" in nodes
    assert "/soc/i2c@994000/fsa4480@42" not in nodes
    tests = []
    def expect(name, actual, expected):
        assert actual == expected, (name, actual, expected)
        tests.append({"case": name, "result": actual})
    expect("unchanged candidate rejected by ranked SOC gate", soc_eligible(original, 530), False)
    expect("missing ID", soc_eligible(None, 540), False)
    expect("empty ID", soc_eligible(b"", 530), False)
    expect("malformed four-byte ID", soc_eligible(struct.pack(">I", 530), 530), False)
    expect("malformed nine-byte ID", soc_eligible(cells(BASE_TUPLES[0])+b"\0", 530), False)
    for chip, rev in BASE_TUPLES:
        expect(f"stock base {chip} against hypothetical same SoC", soc_eligible(cells((chip, rev)), chip), True)
        other = 540 if chip == 530 else 530
        expect(f"stock base {chip} against hypothetical {other}", soc_eligible(cells((chip, rev)), other), False)
    for chip, rev in PVT_MSM:
        expect(f"PVT source tuple list contains hypothetical {chip}", soc_eligible(cells(*PVT_MSM), chip), True)
    expect("live numerical SoC ID unknown", soc_eligible(cells(*PVT_MSM), None), None)
    expect("nonzero encoded subtype not modeled", soc_eligible(cells((530 | 0x10000, 65536)), 530), None)
    expect("PVT revision matches reference overlay candidate only", [i for i,b in enumerate(OVERLAY_BOARDS) if b[1] == 0xc000], [3])
    expect("SOC bit alone not exact", exact_mask(SOC_BIT), False)
    expect("upper bound without root PMIC property not exact", exact_mask(FULL_MASK & ~PMIC_BITS), False)
    expect("synthetic complete bitmask exact (not a hardware tuple)", exact_mask(FULL_MASK), True)
    for bit in range(64):
        if FULL_MASK & (1 << bit):
            expect(f"exact-mask negative missing bit {bit}", exact_mask(FULL_MASK ^ (1 << bit)), False)
    symbols = nodes.get("/__symbols__")
    missing = [s for s in REQUIRED_SYMBOLS if symbols is None or s not in symbols.props]
    expect("known stock overlay external symbols missing", missing, list(REQUIRED_SYMBOLS))
    print(json.dumps({"scope": "metadata predicates only; no DTB writes or ABL execution",
                      "producer_sha256": PRODUCER, "round9_sha256": ROUND9, "dtb_sha256": DTB,
                      "stock_ref": STOCK_REF, "stock_blob": STOCK_BLOB,
                      "base_tuples": BASE_TUPLES, "pvt_msm": PVT_MSM, "pvt_board": OVERLAY_BOARDS[3],
                      "nodes": len(nodes), "full_mask": hex(FULL_MASK), "pmic_bits": hex(PMIC_BITS),
                      "tests_passed": len(tests), "tests": tests,
                      "live_full_match": None, "live_overlay_branch": None,
                      "known_overlay_target_compatibility": False}, indent=2))


if __name__ == "__main__":
    main()
