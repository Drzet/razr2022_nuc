#!/usr/bin/env python3
"""Focused, read-only Motorola ABL fastboot/load trace. No firmware bytes exported.

The pinned research helper uses HTTP 206 to retrieve only the verified
bootloader.img member of the already inventoried public firmware archive.
RVA windows are selected from the existing 2026-10-15 Motorola evidence.
"""
import argparse
import hashlib
import importlib.util
import json
import struct
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
import pefile

EXPECTED_MEMBER = "bcb596054b276aa3e314412e32b274be8c33b4d93dde9550f55f9a7376496ab3"
EXPECTED_LOADER = "5e6db9577a35ec5a5e9c848e271e13048b9ba71a47311d64f0a29b78500eb3ca"
GUID = "file-9ab20751-6179-47f8-af85-796468678f92"

# ABL code RVAs, NOT device physical addresses. Extra regions are bounded
# context for source/branch selection and Motorola's real BootLinux route.
WINDOWS = {
    "FASTBOOT_BOOT_DISPATCH": (0x8ca8, 0x8e9c),
    "LOAD_AND_AUTH_DOWNLOADED_IMAGE": (0x53b00, 0x56100),
    "LOADER_INIT_PARTITION_SOURCE": (0x60000, 0x62300),
    "UPDATE_BOOT_PARAMS_VENDOR_RAMDISK": (0x64b00, 0x673d0),
    "DTB_IMAGE_AND_RAMDISK_SOURCE": (0x68c00, 0x6b100),
    "BOOTLINUX_DTBO_SOURCE": (0x86c00, 0x88fc0),
}
TARGETS = (0x53b50, 0x65708, 0x882c8, 0x6b320, 0x6b310, 0x55b00,
           0x55b28, 0x55b30, 0x55b40, 0x88294, 0x88f50,
           0x66c00, 0x673d0, 0x68c78)


# The following focused follow-up walks actual branch edges from the component
# provider and mode source. It does not mistake a static parser for an observed
# hardware execution, and it never exports PE sections or executable bytes.
COMPONENT_SEEDS = (0x4f0d8, 0x5bfe8, 0x55ad0)
MAX_TOTAL_INSTRUCTIONS = 120000
MAX_FUNCTIONS = 150
MAX_ONE_FUNCTION_INSTRUCTIONS = 11000

def _literal_target(inst):
    import re
    if inst.mnemonic in ("b", "bl") or inst.mnemonic.startswith("b.") or inst.mnemonic in ("cbz", "cbnz", "tbz", "tbnz"):
        last = inst.op_str.rsplit(",", 1)[-1].strip()
        if re.fullmatch(r"#(?:0x[0-9a-f]+|\d+)", last):
            return int(last[1:], 0)
    return None

def _discover_cfg(seed, instruction_map, hard_limit=MAX_ONE_FUNCTION_INSTRUCTIONS):
    """One function's forward reachable instructions, stopping at returns.

    Calls are recorded but not followed within the current function. A tail
    branch leaving the local 64 KiB envelope is separately exposed so a
    displaced compiler thunk cannot silently disappear.
    """
    todo = [seed]
    seen = set()
    calls, tail_external, indirect = set(), set(), set()
    while todo:
        at = todo.pop()
        if at in seen:
            continue
        if len(seen) >= hard_limit:
            raise RuntimeError(f"CFG budget exceeded for entry {seed:#x}; inspect before publication")
        i = instruction_map.get(at)
        if i is None:
            tail_external.add((at, "missing-executable-instruction"))
            continue
        if abs(at-seed) >= 0x10000:
            tail_external.add((at, "outside-64KiB-seed-envelope"))
            continue
        seen.add(at)
        name = i.mnemonic
        target = _literal_target(i)
        if name == "bl":
            if target is not None:
                calls.add(target)
            todo.append(at+4)
        elif name == "blr":
            indirect.add(at)
            todo.append(at+4)
        elif name in ("ret", "eret", "br", "drps"):
            if name == "br":
                indirect.add(at)
            continue
        elif name == "b":
            if target is None:
                indirect.add(at)
            else:
                todo.append(target)
        elif name.startswith("b.") or name in ("cbz", "cbnz", "tbz", "tbnz"):
            if target is not None:
                todo.append(target)
            todo.append(at+4)
        else:
            todo.append(at+4)
    return {"addresses": sorted(seen), "calls": sorted(calls),
            "indirect": sorted(indirect), "external": sorted(tail_external)}

def record_component_source_trace(instructions, loader, output):
    by_pc={i.address:i for i in instructions}
    for seed in COMPONENT_SEEDS:
        assert seed in by_pc, f"Missing focused entry RVA {seed:#x}"
    # Recurse into every direct callee of 0x4f0d8 and 0x5bfe8. A second
    # generation is included for acquisition-related ABL routines; exclude
    # generic low-address UEFI/stub helpers to control scope and expense.
    work=[(s,0,s) for s in COMPONENT_SEEDS]
    visited={}
    overflow=False
    while work:
        entry,depth,root=work.pop(0)
        if entry in visited:
            continue
        if len(visited)>=MAX_FUNCTIONS:
            overflow=True
            break
        if entry not in by_pc:
            visited[entry]={"missing": True, "depth":depth, "root":hex(root)}
            continue
        cfg=_discover_cfg(entry,by_pc)
        visited[entry]=dict(cfg,depth=depth,root=hex(root))
        if sum(len(q.get("addresses",())) for q in visited.values())>MAX_TOTAL_INSTRUCTIONS:
            overflow=True
            break
        if depth<1:
            # First-generation local/loader callees: exclude low-level logging,
            # arithmetic, and EFI stubs while retaining component I/O helpers.
            follow=[t for t in cfg["calls"] if 0x45000<=t<0x92000]
        elif depth==1:
            # Second generation only within provider's immediate code locality.
            follow=[t for t in cfg["calls"] if 0x4c000<=t<0x53000]
        else:
            follow=[]
        for target in follow:
            if target in by_pc and target not in visited:
                work.append((target,depth+1,root))
    if overflow:
        raise RuntimeError(f"COMPONENT_TRACE_BUDGET_EXCEEDED functions={len(visited)}; adjust bounded call graph explicitly, do not claim success")
    total=sum(len(q.get("addresses",())) for q in visited.values())
    if total<80:
        raise RuntimeError("Component-source trace underpopulated: no reliable instruction coverage")
    output=Path(output)
    lines=["# Motorola oneli exact component-source static AArch64 trace",
           "All addresses are PE RVAs, not RAM addresses; no firmware bytes retained",
           f"Pinned LinuxLoader SHA256 {hashlib.sha256(loader).hexdigest()}",
           f"Roots {', '.join(hex(x) for x in COMPONENT_SEEDS)}",
           f"Functions/roots walked {len(visited)}; total instruction instances {total}",
           "Conditional branches followed both ways; BL recorded separately; indirect BLR/BR marked",
           ""]
    report={}
    for entry,r in sorted(visited.items()):
        label=f"0x{entry:x}"
        if r.get("missing"):
            report[label]=r
            lines.append(f"## {label} missing target\n")
            continue
        addrs=r["addresses"]
        report[label]={
            "entry_rva":label,"seed_root":r["root"],"depth":r["depth"],
            "covered_instructions":len(addrs),
            "covered_start_rva":hex(addrs[0]),
            "covered_end_exclusive_rva":hex(addrs[-1]+4),
            "direct_callees":[hex(t) for t in r["calls"]],
            "indirect_branch_or_call_sites":[hex(t) for t in r["indirect"]],
            "external_unresolved_edges":[{"rva":hex(t),"reason":reason} for t,reason in r["external"]]
        }
        lines+= [f"## FUNCTION {label} root={r['root']} depth={r['depth']}"
                 f" covered={len(addrs)} start={hex(addrs[0])} end={hex(addrs[-1]+4)}",
                 f"CALLS {', '.join(hex(x) for x in r['calls'])}",
                 f"INDIRECT {', '.join(hex(x) for x in r['indirect'])}",
                 f"EXTERNAL {', '.join(hex(x[0])+':'+x[1] for x in r['external'])}", ""]
        lines += [f"{pc:08x}  {by_pc[pc].mnemonic:<10} {by_pc[pc].op_str}"
                  for pc in addrs]
        lines.append("")
    (output/"abl-component-source-reachable-disassembly.txt").write_text("\n".join(lines)+"\n")
    (output/"abl-component-source-callgraph.json").write_text(json.dumps({
        "firmware_pe_sha256":hashlib.sha256(loader).hexdigest(),
        "seeds":[hex(x) for x in COMPONENT_SEEDS],
        "bounded_branch_follow":True,
        "reported_function_instances":len(visited),
        "reported_instruction_instances":total,
        "functions":report,
        "source_bytes_retained":False,
        "hardware_execution":False,
        "static_semantics_not_runtime_validation":True
    },indent=2)+"\n")
    for seed in COMPONENT_SEEDS:
        item=report[f"0x{seed:x}"]
        assert item["covered_instructions"]>10, f"Incomplete seed {seed:x}"
    print(f"COMPONENT_SOURCE_TRACE_PASS functions={len(visited)} instructions={total} "
          f"roots={','.join(hex(s) for s in COMPONENT_SEEDS)}")
    for seed in COMPONENT_SEEDS:
        x=report[f"0x{seed:x}"]
        print(f"COVERAGE root={seed:#x} {x['covered_start_rva']}..{x['covered_end_exclusive_rva']} "
              f"count={x['covered_instructions']} calls={len(x['direct_callees'])} "
              f"indirect={len(x['indirect_branch_or_call_sites'])}")

# Round 8: separate bounded evidence, never change the historical outputs.
DT_ROOTS = (0x67ef0, 0x73820)
DT_MAX_FUNCTIONS = 72
DT_MAX_INSTRUCTIONS = 24000
DT_MAX_SPAN = 0x3000


def require_dt_identity(loader):
    if hashlib.sha256(loader).hexdigest() != EXPECTED_LOADER:
        raise ValueError("DT trace requires exact pinned PE identity")


def dt_literal_refs(addresses, by_pc, read_string):
    import re
    refs = []
    for pc in addresses:
        i = by_pc[pc]
        a = re.fullmatch(r"(x\d+), #(0x[0-9a-f]+|\d+)", i.op_str)
        if not a or i.mnemonic not in ("adr", "adrp"):
            continue
        rva = int(a[2], 0)
        end = pc
        if i.mnemonic == "adrp":
            j = by_pc.get(pc+4)
            if j is None or pc+4 not in addresses or j.mnemonic != "add":
                continue
            b = re.fullmatch(r"x\d+, " + a[1] + r", #(0x[0-9a-f]+|\d+)", j.op_str)
            if not b:
                continue
            rva += int(b[1], 0)
            end += 4
        s = read_string(rva)
        if not s or not re.search(r"dtb|dtbo|device.?tree|fdt|memory|ram partition|ram map|board.id|msm.id|pmic.id|address.cells|size.cells|^reg$|^/chosen$", s, re.I):
            continue
        # Attribute the literal, not the meaning of the callee. A nearby direct
        # call is a bounded candidate helper, only for property/path literals.
        call = None
        if s.startswith("/") or s in ("reg", "#address-cells", "#size-cells", "qcom,msm-id", "qcom,board-id", "qcom,pmic-id"):
            for k in range(end+4, end+32, 4):
                q = by_pc.get(k)
                if q is None or k not in addresses:
                    break
                if q.mnemonic == "bl":
                    call = _literal_target(q)
                    break
                if q.mnemonic.startswith("b") or q.mnemonic in ("ret", "cbz", "cbnz", "tbz", "tbnz"):
                    break
        refs.append(dict(pc=hex(pc), rva=hex(rva), text=s, nearby_call=hex(call) if call is not None else None))
    return refs


def dt_bounded_trace(by_pc, read_string, roots=DT_ROOTS, max_functions=DT_MAX_FUNCTIONS,
                     max_instructions=DT_MAX_INSTRUCTIONS, span=DT_MAX_SPAN):
    import bisect
    if not roots or any(r not in by_pc for r in roots) or span < 4:
        raise ValueError("missing DT root or invalid span")
    entries = sorted(set(roots) | {t for i in by_pc.values() if i.mnemonic == "bl"
                                   for t in [_literal_target(i)] if t in by_pc})
    pending = [(r, 0) for r in roots]
    visited = {}
    def local(t):
        return 0x6b100 <= t < 0x7c000 or 0x87690 <= t < 0x882a8 or t == 0x200b8
    while pending:
        entry, depth = pending.pop(0)
        if entry in visited:
            continue
        if len(visited) >= max_functions:
            raise ValueError("DT function budget exhausted")
        if entry not in by_pc:
            raise ValueError("DT selected helper missing")
        idx = bisect.bisect_right(entries, entry)
        limit = min(entry+span, entries[idx] if idx < len(entries) else entry+span)
        # Use the existing CFG traversal, but confine it to a conservative
        # next-direct-call-target boundary and a fixed span. Tail edges remain explicit.
        subset = {pc: by_pc[pc] for pc in range(entry, limit, 4) if pc in by_pc}
        cfg = _discover_cfg(entry, subset, hard_limit=span//4+1)
        addresses = cfg['addresses']
        if not addresses or sum(len(v['addresses']) for v in visited.values())+len(addresses) > max_instructions:
            raise ValueError("DT instruction budget exhausted")
        refs = dt_literal_refs(set(addresses), by_pc, read_string)
        refs.sort(key=lambda r: int(r['pc'],16))
        property_calls = {int(r['nearby_call'],16) for r in refs if r['nearby_call'] is not None}
        external = {t for t, _ in cfg['external'] if t in by_pc and t != limit}
        candidates = set(cfg['calls']) | external
        selected = sorted(t for t in candidates if t in by_pc and t not in visited and
                          ((depth < 2 and local(t)) or (depth < 3 and t in property_calls)))
        visited[entry] = dict(cfg, depth=depth, limit=limit, literals=refs, selected=selected,
                              not_followed=sorted(candidates-set(selected)))
        pending.extend((t,depth+1) for t in selected)
    return visited


def record_dt_trace(instructions, loader, pe, output):
    require_dt_identity(loader)
    def read_string(rva):
        for sec in pe.sections:
            # Only bounded printable NUL-terminated strings from mapped data.
            off = rva-sec.VirtualAddress
            if sec.Characteristics & 0x20000000 or not 0 <= off < sec.SizeOfRawData:
                continue
            raw = sec.get_data()[off:off+256]
            end = raw.find(b'\0')
            if end <= 0 or any(c not in range(32,127) and c not in (9,10,13) for c in raw[:end]):
                return None
            return raw[:end].decode('ascii')
        return None
    by_pc = {i.address:i for i in instructions}
    for caller, target in ((0x66128,DT_ROOTS[0]),(0x692a4,DT_ROOTS[1])):
        if caller not in by_pc or by_pc[caller].mnemonic != 'bl' or _literal_target(by_pc[caller]) != target:
            raise ValueError("DT caller identity differs")
    records = dt_bounded_trace(by_pc,read_string)
    lines = ["# Bounded Motorola DT selection and RAM update trace", "PE RVAs; static evidence only; no executable bytes", "PE SHA256 " + EXPECTED_LOADER]
    report = {}
    for entry, r in sorted(records.items()):
        key = hex(entry)
        lines += ["", "## ENTRY " + key]
        lines += [f"{pc:08x}  {by_pc[pc].mnemonic:<10} {by_pc[pc].op_str}" for pc in r['addresses']]
        report[key] = dict(depth=r['depth'], end_exclusive=hex(r['limit']), count=len(r['addresses']),
                           direct_calls=[hex(x) for x in r['calls']], indirect=[hex(x) for x in r['indirect']],
                           external=[dict(rva=hex(x),reason=y) for x,y in r['external']],
                           selected_helpers=[hex(x) for x in r['selected']],
                           not_followed=[hex(x) for x in r['not_followed']], literals=r['literals'],
                           return_sites=[hex(pc) for pc in r['addresses'] if by_pc[pc].mnemonic=='ret'])
    for r in DT_ROOTS:
        if report[hex(r)]['count'] <= 10 or not report[hex(r)]['return_sites']:
            raise ValueError("DT root coverage incomplete: " + hex(r))
    output = Path(output)
    (output/'abl-dt-selection-ram-disassembly.txt').write_text('\n'.join(lines)+'\n')
    (output/'abl-dt-selection-ram-index.json').write_text(json.dumps(dict(
        pe_sha256=EXPECTED_LOADER, roots=[hex(r) for r in DT_ROOTS],
        caller_sites={'0x66128':'0x67ef0','0x692a4':'0x73820'},
        max_functions=DT_MAX_FUNCTIONS,max_instructions=DT_MAX_INSTRUCTIONS,max_span=DT_MAX_SPAN,
        instruction_instances=sum(r['count'] for r in report.values()), functions=report,
        boundary_policy='next known direct call target or fixed span; unresolved edges explicit',
        source_bytes_retained=False, hardware_execution=False),indent=2)+'\n')
    print('DT_SELECTION_RAM_TRACE_PASS',len(report),sum(r['count'] for r in report.values()))


# Round 9: fixed missing helpers and mapped, bounded data references.
R9_REQUIRED = (0x5390c, 0x431b0, 0x8c6f8, 0x77e00, 0x62388, 0x72bd8,
               0x710b0, 0x715a0, 0x71e20, 0xb52a0, 0xb56d0, 0x1b148)
R9_RETAINED = (0x8ca8, 0x53b50, 0x5bfe8, 0x55ad0, 0x668f0, 0x87690,
               0x6e2d0, 0x73820, 0x77788)
R9_LITERALS = (0xdfddc, 0xdacfe, 0xce85a, 0xdb300, 0xd1794, 0xce081,
               0xcd109, 0xcdf71, 0xcdfe8, 0xcdfdb, 0xdf914, 0xdf9c6)
R9_LIMIT = 16000
R9_FUNCTION_LIMIT = 48
R9_SPAN = 0x3000


def r9_mapped(pe, rva, length, partial=False):
    if not isinstance(rva, int) or not 0 <= rva < 2**32 or not 1 <= length <= 256:
        return None
    for sec in pe.sections:
        raw = sec.get_data()
        off = rva - sec.VirtualAddress
        extent = min(len(raw), sec.SizeOfRawData, sec.Misc_VirtualSize or sec.SizeOfRawData)
        if 0 <= off < extent:
            if not partial and off + length > extent:
                return None
            return raw[off:min(off+length, extent)]
    return None


def r9_string(pe, rva):
    # PE sections may contain both instructions and data; do not exclude an
    # executable-marked section. Only bounded NUL-terminated ASCII is emitted.
    raw = r9_mapped(pe, rva, 192, partial=True)
    if raw is None:
        return None
    end = raw.find(b'\0')
    if end <= 0 or any(c not in range(32, 127) and c not in (9,10,13) for c in raw[:end]):
        return None
    return raw[:end].decode('ascii')


def r9_refs(insns, writes, read_string, is_code=lambda r:False):
    import re
    ordered = sorted(insns, key=lambda i:i.address)
    targets = {_literal_target(i) for i in ordered if i.mnemonic != 'bl'}
    regs, refs, previous = {}, [], None
    def norm(s):
        return 'x'+s[1:] if re.fullmatch(r'w\d+', s) else s
    for i in ordered:
        pc, op = i.address, i.op_str
        if previous is None or pc != previous+4 or pc in targets:
            regs.clear()
        previous = pc
        regs = {r:v for r,v in regs.items() if pc-v[1] <= 32}
        m = re.fullmatch(r'(x\d+), #(0x[0-9a-f]+|\d+)', op)
        a = re.fullmatch(r'(x\d+), (x\d+), #(0x[0-9a-f]+|\d+)(?:, lsl #(12))?', op)
        result = None
        if m and i.mnemonic in ('adr','adrp'):
            result = (m[1], int(m[2],0), pc, i.mnemonic == 'adr')
        elif a and i.mnemonic == 'add' and a[2] in regs:
            base, start = regs[a[2]]
            result = (a[1], base + (int(a[3],0) << (12 if a[4] else 0)), start, True)
        for r in writes(i):
            regs.pop(norm(r), None)
        if result:
            reg, addr, start, complete = result
            regs[reg] = (addr, start)
            if complete:
                s = read_string(addr)
                if s and re.search(r'dtbo|dtb|device.?tree|fdt|memory|ram partition|ram map|board.id|msm.id|pmic.id|address.cells|size.cells|^reg$|^boot$|^recovery$|^vendor_boot$|^/
    parser = argparse.ArgumentParser()
    parser.add_argument("--inspector", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("pinned_motorola_member", args.inspector)
    src = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(src)
    blob, source_meta = src.member_download()
    assert source_meta["sha256"] == EXPECTED_MEMBER, "Unexpected public bootloader.img!"
    pieces, _ = src.submembers(blob)
    original_abl = next(data for name, _, data in pieces if name == "abl.elf")
    with tempfile.TemporaryDirectory(prefix="oneli-pinned-abl-") as folder:
        root = Path(folder)
        at = original_abl.find(b"_FVH") - 40
        assert at >= 0, "Expected public Motorola EFI firmware volume missing"
        fv_size = struct.unpack_from("<Q", original_abl, at + 32)[0]
        fv_file = root / "abl.fv"
        fv_file.write_bytes(original_abl[at:at + fv_size])
        dest = root / "extracted"
        dest.mkdir()
        run = subprocess.run(
            ["uefi-firmware-parser", "-b", "-e", "-o", str(dest), str(fv_file)],
            capture_output=True, text=True, timeout=140)
        assert run.returncode == 0, run.stderr[-1500:]
        found = [f for f in dest.rglob("section1.pe") if GUID in str(f)]
        assert len(found) == 1, f"Expected one pinned LinuxLoader PE: {len(found)}"
        loader = found[0].read_bytes()
    assert hashlib.sha256(loader).hexdigest() == EXPECTED_LOADER, "Unpinned ABL PE"
    pe = pefile.PE(data=loader, fast_load=True)
    assert pe.FILE_HEADER.Machine == 0xaa64
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = False
    instructions = []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        instructions += list(md.disasm(section.get_data(), section.VirtualAddress))
    calls = defaultdict(list)
    for inst in instructions:
        if inst.mnemonic == "bl" and inst.op_str.startswith("#"):
            try:
                calls[int(inst.op_str[1:], 16)].append(inst.address)
            except ValueError:
                pass
    args.output.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Focused Motorola ABL source-backed fastboot and vendor composition trace",
        "Source firmware component: publicly distributed oneli bootloader.img",
        "Scope: static PE disassembly; branches/callers listed, not runtime outcomes",
        "All instruction addresses below are ABL PE RVAs, NOT RAM addresses.",
        "NO proprietary executable/blob is uploaded.",
        f"bootloader.img sha256: {source_meta['sha256']}",
        f"LinuxLoader PE sha256: {hashlib.sha256(loader).hexdigest()}",
        ""
    ]
    for label, (lo, hi) in WINDOWS.items():
        selected = [i for i in instructions if lo <= i.address < hi]
        lines.extend([
            f"## {label} [0x{lo:x},0x{hi:x})",
            f"Instructions: {len(selected)}",
            "",
        ])
        lines.extend(f"{i.address:08x}  {i.mnemonic:<10} {i.op_str}" for i in selected)
        lines.append("")
    (args.output / "abl-focused-fastboot-load-disassembly.txt").write_text(
        "\n".join(lines) + "\n")
    caller_map = {}
    for target in TARGETS:
        sites = calls.get(target, [])
        caller_map[f"0x{target:x}"] = {
            "bl_call_sites": [f"0x{x:x}" for x in sites],
            "caller_count": len(sites),
            "near_target": [
                f"{i.address:08x} {i.mnemonic} {i.op_str}"
                for i in instructions if target - 40 <= i.address < target + 100
            ]
        }
    report = {
        "stock_bootloader_img_sha256": source_meta["sha256"],
        "abl_linuxloader_pe_sha256": hashlib.sha256(loader).hexdigest(),
        "analysis": "static AArch64 instruction trace; zero binary output",
        "windows": {name: {"start_rva": hex(a), "end_rva": hex(b)}
                    for name, (a, b) in WINDOWS.items()},
        "callers": caller_map,
        "imported_research_inspector": str(args.inspector),
        "no_full_archive_download": True,
        "no_proprietary_executable_export": True,
        "no_kernel_or_image_build": True,
        "no_hardware_execution": True,
    }
    (args.output / "abl-focused-fastboot-call-index.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print("FOCUSED_ABL_STATIC_TRACE_PASS")
    print(f"bootloader.img={source_meta['sha256']} LinuxLoader={report['abl_linuxloader_pe_sha256']}")
    for name, (lo, hi) in WINDOWS.items():
        print(f"{name}: 0x{lo:x}..0x{hi:x}")
    record_component_source_trace(instructions, loader, args.output)
    record_dt_trace(instructions, loader, pe, args.output)
    record_round9(instructions, loader, pe, args.output)
    print("No executable firmware bytes exported.")

if __name__ == "__main__":
    main()
, s, re.I):
                    refs.append(dict(pc=hex(pc), start=hex(start), rva=hex(addr), text=s, kind='literal'))
                elif is_code(addr):
                    refs.append(dict(pc=hex(pc), start=hex(start), rva=hex(addr), text=None, kind='code-address'))
        if i.mnemonic.startswith('b') or i.mnemonic in ('cbz','cbnz','tbz','tbnz','ret','eret'):
            regs.clear()
    return refs


def record_round9(instructions, loader, pe, output):
    import bisect
    require_dt_identity(loader)
    by_pc = {i.address:i for i in instructions}
    entries = sorted(set(R9_REQUIRED+R9_RETAINED) | {t for i in instructions if i.mnemonic=='bl'
                     for t in [_literal_target(i)] if t in by_pc})
    md9 = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md9.detail = True
    def writes(i):
        data = r9_mapped(pe, i.address, 4)
        decoded = next(md9.disasm(data or b'', i.address), None)
        if decoded is None:
            # Never carry a guessed value across an undecodable instruction.
            return ['x'+str(n) for n in range(31)]
        try:
            return [decoded.reg_name(r) for r in decoded.regs_access()[1]]
        except Exception:
            return ['x'+str(n) for n in range(31)]
    def read_string(rva):
        return r9_string(pe,rva)
    pending = list(R9_REQUIRED+R9_RETAINED)
    report, lines, total = {}, ['# Round 9 fixed-helper trace; static PE RVAs only'], 0
    missing, budget_skipped = [], []
    # Expand only named memory/source helpers and one further local path/write
    # layer. Code-address references are not treated as proven calls.
    expand = {0x5390c,0x431b0,0x8c6f8,0x77e00,0x62388,0x72bd8}
    def relevant(t):
        return (0x42000<=t<0x45000 or 0x53000<=t<0x53b50 or 0x62000<=t<0x65000 or
                0x72400<=t<0x73820 or 0x77e00<=t<0x78530 or
                0x8b000<=t<0x8dfa0 or 0xb4000<=t<0xba000 or
                0x1b000<=t<0x1c000)
    depth = {r:0 for r in pending}
    for entry in pending:
        key = hex(entry)
        if key in report:
            continue
        if entry not in by_pc:
            missing.append(key)
            continue
        if len(report)>=R9_FUNCTION_LIMIT:
            budget_skipped.append(key)
            continue
        idx = bisect.bisect_right(entries,entry)
        limit = min(entry+R9_SPAN,entries[idx] if idx<len(entries) else entry+R9_SPAN)
        subset = {pc:by_pc[pc] for pc in range(entry,limit,4) if pc in by_pc}
        cfg = _discover_cfg(entry,subset,hard_limit=R9_SPAN//4+1)
        pcs = cfg['addresses']
        if total+len(pcs)>R9_LIMIT:
            budget_skipped.append(key)
            continue
        total += len(pcs)
        refs = r9_refs([by_pc[pc] for pc in pcs],writes,read_string,
                       lambda t: entry in expand and t in by_pc and relevant(t))
        report[key] = dict(count=len(pcs),end_exclusive=hex(limit),direct_calls=[hex(t) for t in cfg['calls']],
                           external=[dict(rva=hex(t),reason=s) for t,s in cfg['external']],
                           indirect=[hex(t) for t in cfg['indirect']],references=refs,
                           return_sites=[hex(pc) for pc in pcs if by_pc[pc].mnemonic=='ret'])
        # Retained functions already have instruction text in historical files;
        # export their targeted references/index but not another duplicate body.
        if entry not in R9_RETAINED:
            lines += ['', '## ENTRY '+key]
            lines += [f'{pc:08x}  {by_pc[pc].mnemonic:<10} {by_pc[pc].op_str}' for pc in pcs]
        if entry in expand or (depth[entry]==1 and (0x8b000<=entry<0x8dfa0 or 0x72400<=entry<0x73820)):
            candidates = set(cfg['calls']) | {t for t,_ in cfg['external'] if t in by_pc and t!=limit}
            candidates |= {int(r['rva'],16) for r in refs if r['kind']=='code-address'}
            for t in sorted(candidates):
                if relevant(t) and t not in pending:
                    depth[t]=depth[entry]+1
                    pending.append(t)
    literals = {hex(r):read_string(r) for r in R9_LITERALS}
    table = []
    for idx in range(5):
        at = 0xdb378+8*idx
        data = r9_mapped(pe,at,8)
        if data is None:
            table.append(dict(index=idx,entry_rva=hex(at),status='unmapped'))
            continue
        ptr = struct.unpack('<Q',data)[0]
        candidates = [ptr]
        if ptr>=pe.OPTIONAL_HEADER.ImageBase:
            candidates.append(ptr-pe.OPTIONAL_HEADER.ImageBase)
        valid = [(r,read_string(r)) for r in dict.fromkeys(candidates) if read_string(r)]
        table.append(dict(index=idx,entry_rva=hex(at),pointer=hex(ptr),
                          mapped_names=[dict(rva=hex(r),text=s) for r,s in valid]))
    coverage = sum(r['kind']=='literal' for v in report.values() for r in v['references'])
    incomplete = [hex(r) for r in R9_REQUIRED if hex(r) not in report or
                  not report[hex(r)]['return_sites'] or report[hex(r)]['count']<2]
    result = dict(pe_sha256=EXPECTED_LOADER,required=[hex(r) for r in R9_REQUIRED],
                  retained=[hex(r) for r in R9_RETAINED],functions=report,
                  missing_targets=missing,budget_skipped=budget_skipped,incomplete_required=incomplete,
                  instruction_instances=total,reference_count=coverage,zero_reference_coverage=coverage==0,
                  literal_addresses=literals,partition_name_table=table,
                  hardware_execution=False,source_bytes_retained=False)
    (output/'abl-round9-targeted-disassembly.txt').write_text('\n'.join(lines)+'\n')
    (output/'abl-round9-targeted-index.json').write_text(json.dumps(result,indent=2)+'\n')
    print('ROUND9_TARGETED_COVERAGE',len(report),total,coverage,'missing',missing,'incomplete',incomplete,'budget',budget_skipped)
    if incomplete or missing or budget_skipped or not coverage or any(s is None for s in literals.values()):
        print('ROUND9_PARTIAL_COVERAGE: inspect recorded gaps; no automatic semantic claim')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inspector", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("pinned_motorola_member", args.inspector)
    src = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(src)
    blob, source_meta = src.member_download()
    assert source_meta["sha256"] == EXPECTED_MEMBER, "Unexpected public bootloader.img!"
    pieces, _ = src.submembers(blob)
    original_abl = next(data for name, _, data in pieces if name == "abl.elf")
    with tempfile.TemporaryDirectory(prefix="oneli-pinned-abl-") as folder:
        root = Path(folder)
        at = original_abl.find(b"_FVH") - 40
        assert at >= 0, "Expected public Motorola EFI firmware volume missing"
        fv_size = struct.unpack_from("<Q", original_abl, at + 32)[0]
        fv_file = root / "abl.fv"
        fv_file.write_bytes(original_abl[at:at + fv_size])
        dest = root / "extracted"
        dest.mkdir()
        run = subprocess.run(
            ["uefi-firmware-parser", "-b", "-e", "-o", str(dest), str(fv_file)],
            capture_output=True, text=True, timeout=140)
        assert run.returncode == 0, run.stderr[-1500:]
        found = [f for f in dest.rglob("section1.pe") if GUID in str(f)]
        assert len(found) == 1, f"Expected one pinned LinuxLoader PE: {len(found)}"
        loader = found[0].read_bytes()
    assert hashlib.sha256(loader).hexdigest() == EXPECTED_LOADER, "Unpinned ABL PE"
    pe = pefile.PE(data=loader, fast_load=True)
    assert pe.FILE_HEADER.Machine == 0xaa64
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = False
    instructions = []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        instructions += list(md.disasm(section.get_data(), section.VirtualAddress))
    calls = defaultdict(list)
    for inst in instructions:
        if inst.mnemonic == "bl" and inst.op_str.startswith("#"):
            try:
                calls[int(inst.op_str[1:], 16)].append(inst.address)
            except ValueError:
                pass
    args.output.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Focused Motorola ABL source-backed fastboot and vendor composition trace",
        "Source firmware component: publicly distributed oneli bootloader.img",
        "Scope: static PE disassembly; branches/callers listed, not runtime outcomes",
        "All instruction addresses below are ABL PE RVAs, NOT RAM addresses.",
        "NO proprietary executable/blob is uploaded.",
        f"bootloader.img sha256: {source_meta['sha256']}",
        f"LinuxLoader PE sha256: {hashlib.sha256(loader).hexdigest()}",
        ""
    ]
    for label, (lo, hi) in WINDOWS.items():
        selected = [i for i in instructions if lo <= i.address < hi]
        lines.extend([
            f"## {label} [0x{lo:x},0x{hi:x})",
            f"Instructions: {len(selected)}",
            "",
        ])
        lines.extend(f"{i.address:08x}  {i.mnemonic:<10} {i.op_str}" for i in selected)
        lines.append("")
    (args.output / "abl-focused-fastboot-load-disassembly.txt").write_text(
        "\n".join(lines) + "\n")
    caller_map = {}
    for target in TARGETS:
        sites = calls.get(target, [])
        caller_map[f"0x{target:x}"] = {
            "bl_call_sites": [f"0x{x:x}" for x in sites],
            "caller_count": len(sites),
            "near_target": [
                f"{i.address:08x} {i.mnemonic} {i.op_str}"
                for i in instructions if target - 40 <= i.address < target + 100
            ]
        }
    report = {
        "stock_bootloader_img_sha256": source_meta["sha256"],
        "abl_linuxloader_pe_sha256": hashlib.sha256(loader).hexdigest(),
        "analysis": "static AArch64 instruction trace; zero binary output",
        "windows": {name: {"start_rva": hex(a), "end_rva": hex(b)}
                    for name, (a, b) in WINDOWS.items()},
        "callers": caller_map,
        "imported_research_inspector": str(args.inspector),
        "no_full_archive_download": True,
        "no_proprietary_executable_export": True,
        "no_kernel_or_image_build": True,
        "no_hardware_execution": True,
    }
    (args.output / "abl-focused-fastboot-call-index.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print("FOCUSED_ABL_STATIC_TRACE_PASS")
    print(f"bootloader.img={source_meta['sha256']} LinuxLoader={report['abl_linuxloader_pe_sha256']}")
    for name, (lo, hi) in WINDOWS.items():
        print(f"{name}: 0x{lo:x}..0x{hi:x}")
    record_component_source_trace(instructions, loader, args.output)
    record_dt_trace(instructions, loader, pe, args.output)
    print("No executable firmware bytes exported.")

if __name__ == "__main__":
    main()
