# SPDX-License-Identifier: GPL-2.0-or-later
"""Check the exact linked ARM64 layout without emitting a boot image."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess as sp

from run import DTB, check

BANKS = {
    ".init.oneli_fdt": ("template", 108326, "PROGBITS", "A", 8),
    ".init.oneli_fdt_scratch": ("scratch", 114688, "NOBITS", "WA", 4096),
    ".data.oneli_fdt": ("output", 114688, "PROGBITS", "WA", 4096),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vmlinux", type=Path)
    parser.add_argument("--template", type=Path, help="isolated emulator template; default retains native identity")
    parser.add_argument("--capacity", type=int, default=114688, help="linked scratch/output capacity")
    args = parser.parse_args()
    cross = os.environ.get("CROSS_COMPILE", "aarch64-linux-gnu-")
    template_data = args.template.read_bytes() if args.template else None
    template_hash = hashlib.sha256(template_data).hexdigest() if template_data is not None else DTB

    def tool(name, *options):
        return sp.check_output([cross + name, *options, args.vmlinux], text=True)

    check(not tool("nm", "-u"), "unresolved symbols")
    check("AArch64" in tool("readelf", "-h"), "ELF architecture")
    symbols = {name: int(address, 16) for address, _, name in
               re.findall(r"^([0-9a-f]+) (\w) (\S+)$", tool("nm", "-n"), re.M)}
    sections = {name: (typ, int(address, 16), int(offset, 16), int(size, 16), flags, int(align))
                for name, typ, address, offset, size, flags, align in
                re.findall(r"^\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+(\w+)\s+(\w+)"
                           r"\s+(\w+)\s+\w+\s+(\w+)\s+\d+\s+\d+\s+(\d+)",
                           tool("readelf", "-SW"), re.M)}
    image = symbols["_text"]
    intervals = {}
    for section, (name, amount, kind, perms, alignment) in BANKS.items():
        if name == "template" and template_data is not None:
            amount = len(template_data)
        elif name != "template":
            amount = args.capacity
        typ, address, offset, size, flags, align = sections[section]
        stop = address + size
        symbol = "__pi_oneli_fdt_" + name
        check((size, typ, flags, align) == (amount, kind, perms, alignment) and
              address % align == 0 and symbols[symbol] == address and
              symbols[symbol + "_end"] == stop, section)
        intervals[name] = (address, stop)
        if typ == "PROGBITS":
            with args.vmlinux.open("rb") as elf:
                elf.seek(offset)
                data = elf.read(size)
            check(hashlib.sha256(data).hexdigest() == template_hash if name == "template"
                  else data == bytes(size), "section contents")
        print(f"{name} [{address-image:#x}, {stop-image:#x}) {typ} {flags}")
    template, scratch, output = (intervals[key] for key in ("template", "scratch", "output"))
    check(symbols["__initdata_begin"] <= template[0] < template[1] <= scratch[0] and
          scratch[1] <= symbols["__init_end"] <= output[0] < output[1] <= symbols["__bss_start"],
          "mapped backing lifetime and BSS")
    check(symbols["early_init_stack"] - symbols["__pi_init_pg_end"] == 4096, "early stack")
    code = tool("objdump", "-d", "--disassemble=__pi_early_map_kernel")
    order = [code.index(f"<{name}>") for name in
             ("__pi_oneli_fdt_test_select", "__pi_fdt_path_offset", "__pi_init_feature_override",
              "__pi_kaslr_early_init", "__pi_set_ttbr0_for_lpa2")]
    check(order == sorted(order), "first consumers")
    switch = tool("objdump", "-d", "--disassemble=__primary_switch")
    check(re.search(r"<__pi_early_map_kernel>\s*\n[^\n]*\bmov\s+x21, x0", switch),
          "return into x21")
    later = tool("objdump", "-d", "--disassemble=__primary_switched")
    saved = re.search(r"\badrp\s+(x\d+), ([0-9a-f]+)[^\n]*\n"
                      r"[^\n]*\bstr\s+x21, \[\1, #(\d+)\]", later)
    check(saved and int(saved[2], 16) + int(saved[3]) == symbols["__fdt_pointer"],
          "saved FDT pointer")
    print(f"image footprint {symbols['_end']-image} bytes; early stack 4096 bytes")
    print("PASS linked backing, pointer order, and AArch64 symbol resolution")


if __name__ == "__main__":
    main()
