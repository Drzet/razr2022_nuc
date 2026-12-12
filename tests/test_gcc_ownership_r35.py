#!/usr/bin/env python3
"""Read-only Round 35 stock GCC reverse-edge and provider-table test."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import zipfile

from test_usb_delivery_r34 import (Export, GCC, STOCK_SHA, ZIP_SHA, cells, check,
                                   digest, dt, one, resolve, strings)

# Exact upstream git blob IDs. Accept checkouts or a flat directory of source files.
FILES = {
    "drivers/clk/qcom/gcc-sm8450.c": "250c140c789826c1dc2687561de8b7c036bcd5a5",
    "include/dt-bindings/clock/qcom,gcc-sm8450.h": "7320e63c3a2f170c7a45a1c6e1fe8c8174f5ded8",
    "Documentation/devicetree/bindings/clock/qcom,gcc-sm8450.yaml": "3169ac05e1d8ac704566d36943e9cf35b4674ebf",
    "Documentation/devicetree/bindings/clock/qcom,gcc.yaml": "513d6fd892494db889d3924b21775229304447df",
    "include/dt-bindings/clock/qcom,gcc-waipio.h": "02a5b36d73f119887ac5296c5be6a09a4adee955",
    "qcom/waipio-clock.dtsi": "8310ceea62fa04689c368d97995711c99fb6afe7",
    "qcom/cape.dtsi": "98d56f4ae0de610664cb3e39cd8fa511531ea879",
}
TYPES = {"clocks": "#clock-cells", "resets": "#reset-cells",
         "power-domains": "#power-domain-cells"}
OK = {"absent", "okay", "ok"}
UART = "/soc/qcom,qup_uart@99c000"
UFS = "/soc/ufshc@1d84000"


def sources(dirs):
    files = {}
    for path, want in FILES.items():
        name = Path(path).name
        for f in (d / part for d in dirs for part in (path, name)):
            if f.is_file():
                data = f.read_bytes()
                if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == want:
                    files[name] = data.decode()
                    break
        check(name in files, "missing or wrong pinned file " + path)
    return files


def defines(header):
    result = {k: {} for k in TYPES}
    key = "clocks"
    for line in header.splitlines():
        if line == "/* GCC resets */":
            key = "resets"
        if line == "/* GCC power domains */":
            key = "power-domains"
        m = re.fullmatch(r"#define\s+(\w+)\s+(\d+)", line)
        if m:
            number = int(m[2])
            check(number not in result[key], "duplicate define")
            result[key][number] = m[1]
    return result


def provider(src, nodes):
    driver = src["gcc-sm8450.c"]
    main = defines(src["qcom,gcc-sm8450.h"])
    downstream = defines(src["qcom,gcc-waipio.h"])
    available = {}
    for k, table in zip(TYPES, ("clocks", "resets", "gdscs")):
        body = driver.split("gcc_sm8450_" + table + "[] = {")[1].split("\n};")[0]
        names = set(re.findall(r"^\s*\[(\w+)\] = [&{]", body, re.M))
        if k == "clocks":
            names.update(re.findall(r"gcc_sm8450_desc.clks\[(\w+)\] = &", driver))
        available[k] = {i: s for i, s in main[k].items() if s in names}
        check(len(names) == len(available[k]), "unknown driver table entry")
        prop = TYPES[k]
        check(one(nodes[GCC], prop) == 1 and
              f"'{prop}':\n    const: 1" in src["qcom,gcc.yaml"], "diagnostic width")
    binding = src["qcom,gcc-sm8450.yaml"]
    check("qcom,sm8475-gcc" in binding and "qcom,sm8475-gcc" in driver and
          strings(nodes[GCC].props["compatible"]) == ["qcom,sm8475-gcc"], "provider match")
    names = re.findall(r"- const: (\w+)", binding)
    check(names == strings(nodes[GCC].props["clock-names"]) and
          binding.count("minItems: 2") == 2, "diagnostic parent contract")
    refs, errors = dt["phandle_report"](nodes)
    check(not any(e.startswith(GCC + " ") for e in errors), "diagnostic inputs")
    parents = [[r["provider"], r["args"]] for r in refs if
               r["consumer"] == GCC and r["property"] == "clocks"]
    check(len(parents) == len(names), "diagnostic parent count")
    incoming = [[r["consumer"], r["property"], r["args"]] for r in refs if r["provider"] == GCC]
    return available, downstream, dict(inputs=dict(zip(names, parents)), references=incoming)


def fixups(base, pvt):
    ext, local = {}, {}
    for symbol, record in pvt.props["/__fixups__"].items():
        for site in record["strings"]:
            p, k, off = site.rsplit(":", 2)
            if k not in TYPES and k != "target" and not k.endswith("-supply") and k != "qcom,critical-devices":
                continue
            check(int(off) % 4 == 0, "external alignment")
            key = (p, k, int(off)//4)
            check(key not in ext, "duplicate fixup")
            ext[key] = base.symbol(symbol)
    for p, props in pvt.props.items():
        if not p.startswith("/__local_fixups__/"):
            continue
        path = p.removeprefix("/__local_fixups__")
        for k, v in props.items():
            if k not in TYPES:
                continue
            for off in v["cells_be_u32"]:
                slot = (path, k, off//4)
                check(off % 4 == 0 and slot not in ext and slot not in local, "local fixup")
                local[slot] = resolve(pvt.ids, pvt.num(path, k)[off//4])
    targets = {p: q for (p, k, i), q in ext.items() if k == "target" and i == 0}
    check(len(targets) == 94 and all(pvt.num(p, "target") == [0xffffffff] for p in targets),
          "fragment targets")
    return ext, local, targets


def project(base, pvt, targets):
    # Project only status and property origin. Never construct a merged tree.
    status = {p: n["status"] for p, n in base.nodes.items()}
    origins = {(p, k): p for p, d in base.props.items() for k in d if k in TYPES}
    paths = {}
    for p, n in pvt.nodes.items():
        if not p.startswith("/fragment@") or "/__overlay__" not in p:
            continue
        f, suffix = p.split("/__overlay__", 1)
        check(f in targets, "unresolved fragment")
        paths[p] = (int(f.split("@")[1]), targets[f].rstrip("/") + suffix or "/")
    for p in sorted(paths, key=lambda x: paths[x]):
        _, dest = paths[p]
        nstatus = pvt.nodes[p]["status"]
        if nstatus != "absent":
            status[dest] = nstatus
        for k in TYPES.keys() & pvt.props.get(p, {}).keys():
            origins[dest, k] = p
    return status, origins, paths


def active(status, p):
    while p:
        if status.get(p, "absent") not in OK:
            return False
        p = p.rpartition("/")[0]
    return True


def walk(base, pvt, src):
    ext, local, targets = fixups(base, pvt)
    status, origins, paths = project(base, pvt, targets)
    gcc = base.symbol("clock_gcc")
    check(targets["/fragment@79"] == gcc and targets["/fragment@19"] == UFS, "PVT targets")
    dtsi = src["waipio-clock.dtsi"].split("clock_gcc: clock-controller@100000 {")[1].split("};")[0]
    check(all(f"{x} = <1>;" in dtsi for x in ("#clock-cells", "#reset-cells")) and
          '#include "waipio-clock.dtsi"' in src["cape.dtsi"] and
          'compatible = "qcom,cape-gcc", "syscon";' in src["cape.dtsi"], "stock source widths")
    # [INFERRED] source-informed tuple model for omitted provider widths.
    # Require exact tuple boundaries, names when present, and every overlay fixup.
    seen, edges, empty, widths = set(), [], [], {}
    for (p, k), origin in sorted(origins.items()):
        tree = pvt if origin in paths else base
        values = tree.num(origin, k)
        labels = tree.props[origin].get({"clocks": "clock-names", "resets": "reset-names",
                                        "power-domains": "power-domain-names"}[k], {}).get("strings")
        i = count = 0
        while i < len(values):
            slot = origin, k, i
            ident = values[i]
            if tree is pvt:
                check(slot in ext or slot in local, "missing overlay fixup")
                check((slot in ext) == (ident == 0xffffffff), "wrong fixup namespace")
                seen.add(slot)
                q = ext.get(slot, local.get(slot))
                supplier = pvt if slot in local else base
            elif ident == 0:
                empty.append([p, k, i])
                i += 1
                continue
            else:
                q = resolve(base.ids, ident)
                supplier = base
            comp = supplier.nodes[q]["compatible"]
            width = 0 if (k == "power-domains" and q.startswith("/soc/psci/") or
                          k == "clocks" and {"fixed-clock", "qcom,waipio-aoss-qmp"}.intersection(comp)) else 1
            prop = TYPES[k]
            if prop in supplier.props.get(q, {}):
                check(supplier.num(q, prop) == [width], "export width")
            check(i + width < len(values), "short specifier")
            widths[q, k] = width
            if q == gcc:
                check(width == 1, "GCC width")
                edges.append((p, k, count, values[i+1], labels[count] if labels else "",
                              active(status, p), origin))
            count += 1
            i += 1 + width
        check(labels is None or count == len(labels), "name count " + p)
    check(seen == {s for s in ext.keys() | local.keys() if s[1] in TYPES}, "unresolved sites")
    check(all(e[6] == "/fragment@77/__overlay__" for e in edges if e[0] == base.symbol("sde_dp")),
          "PVT overriding base")
    return edges, status, ext, paths, dict(widths=sorted([p, k, w] for (p, k), w in widths.items()),
                                          null_slots=empty, local=len(local), external=len(seen)-len(local))


def resources(base, pvt, nodes, status, ext, paths, src):
    gcc = base.symbol("clock_gcc")
    start, size = base.num(gcc, "reg")
    check(base.num("/soc", "ranges") == [0, 0, 0, 0xffffffff] and
          cells(nodes[GCC].props["reg"]) == [0, start, 0, size], "MMIO mismatch")
    regs = {p: n["reg_cells"] for p, n in base.nodes.items()
            if "reg_cells" in n and p.startswith("/soc/") and p.count("/") == 2}
    for p, (_, dest) in paths.items():
        if "reg_cells" in pvt.nodes[p] and dest.startswith("/soc/") and dest.count("/") == 2:
            regs[dest] = pvt.nodes[p]["reg_cells"]
    overlap = []
    for path, values in sorted(regs.items()):
        check(len(values) % 2 == 0, "odd SoC register tuple")
        for a, length in zip(values[::2], values[1::2]):
            if length and a < start + size and a + length > start:
                overlap.append([path, hex(a), hex(length), active(status, path)])
    # Match the four physical control registers to the driver's domain table.
    driver = src["gcc-sm8450.c"]
    domains = {}
    for symbol, variable in re.findall(r"\[(\w+_GDSC)\] = &(\w+),", driver):
        block = driver.split("struct gdsc " + variable + " = {")[1].split("};")[0]
        address = start + int(re.search(r"\.gdscr = (0x\w+)", block)[1], 16)
        peer, = [p for p, v in regs.items() if v == [address, 4]]
        domains[peer] = symbol
    check(len(domains) == 4, "domain MMIO")
    supplies = {}
    for p, d in base.props.items():
        for k in d:
            if k.endswith("-supply") and d[k].get("cells_be_u32"):
                q = base.ids.get(base.num(p, k)[0])
                if q in domains:
                    supplies[p, k] = q
    for (p, k, i), q in ext.items():
        if k.endswith("-supply") and q in domains:
            check(i == 0 and pvt.num(p, k) == [0xffffffff], "domain fixup")
            supplies[paths[p][1], k] = q
    check(domains[supplies[UFS, "vdd-hba-supply"]] == "UFS_PHY_GDSC", "UFS domain")
    check(ext["/fragment@79/__overlay__", "qcom,critical-devices", 0] ==
          base.symbol("qupv3_se19_i2c"), "critical device fixup")
    check(base.text(gcc, "clock-names") == ["bi_tcxo", "sleep_clk"] and
          base.num(gcc, "clocks")[1] == 0 and len(base.num(gcc, "clocks")) == 3,
          "stock parent names")
    return dict(mmio=overlap, domains=domains,
                supplies=sorted([p, k, q, active(status, p)] for (p, k), q in supplies.items()),
                cvp=base.num("/soc/qcom,cvp@ab00000", "qcom,gcc-reg"),
                gcc_parents=[resolve(base.ids, base.num(gcc, "clocks")[i]) for i in (0, 2)])


def controls(base, pvt, src, edges, tables, stock):
    # Real tuple mutation on scratch dictionaries, never edit an input file.
    passed = []

    def reject(why, func):
        try:
            func()
        except ValueError as exc:
            check(str(exc) == why, str(exc))
            passed.append(why)
        else:
            raise ValueError("missed " + why)

    start, size = base.num(base.symbol("clock_gcc"), "reg")

    def verify(plan, owners, before, after):
        check(before == after, "protected state changed")
        check(Counter(plan.keys()) == Counter(edges), "missing consumer")
        check(sum(a < start+size and start < a+s for a, s in owners) == 1, "duplicate GCC owners")
        for e, mapped in plan.items():
            p, k, pos, num, *_ = e
            if mapped:
                check(num in tables[k] and stock[k].get(num) == tables[k][num], "bad mapping")

    def snapshot():
        return digest(json.dumps([t for export in (base, pvt)
                                  for t in (export.nodes, export.props)], sort_keys=True).encode())

    before = snapshot()
    # Positive ledger exercises coverage only. False means explicitly held.
    plan = {e: e[3] in tables[e[1]] and tables[e[1]][e[3]] == stock[e[1]].get(e[3])
            for e in edges}
    owners = [(start, size)]
    verify(plan, owners, before, snapshot())
    reject("missing consumer", lambda: verify({e: v for e, v in plan.items() if e[0] != UART},
                                             owners, before, before))
    reject("duplicate GCC owners", lambda: verify(plan, owners+[(start, size)], before, before))
    reject("bad mapping", lambda: verify(dict.fromkeys(plan, True), owners, before, before))
    for mutation, why in [([0xfffffffe, 100], "dangling reference"),
                          ([base.nodes[base.symbol("clock_gcc")]["phandle"]], "short specifier")]:
        values = base.num(UART, "clocks")
        previous = values[:]
        try:
            values[:] = mutation
            reject(why, lambda: walk(base, pvt, src))
        finally:
            values[:] = previous
    previous = base.nodes["/chosen"]["status"]
    try:
        base.nodes["/chosen"]["status"] = "disabled"
        reject("protected state changed", lambda: verify(plan, owners, before, snapshot()))
    finally:
        base.nodes["/chosen"]["status"] = previous
    props = base.props[base.symbol("clock_gcc")]
    check("#clock-cells" not in props, "reassess exported width")
    try:
        props["#clock-cells"] = {"cells_be_u32": [2]}
        reject("export width", lambda: walk(base, pvt, src))
    finally:
        del props["#clock-cells"]
    check(snapshot() == before and walk(base, pvt, src)[0] == edges, "input changed")
    return dict(rejected=passed, covered=len(plan), held=sum(not v for v in plan.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("producer", type=Path)
    parser.add_argument("stock", type=Path)
    parser.add_argument("sources", type=Path, nargs="+")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    src = sources(args.sources)
    h = hashlib.sha256()
    with args.producer.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    check(h.hexdigest() == ZIP_SHA, "producer SHA")
    with zipfile.ZipFile(args.producer) as z:
        nodes = dt["parse_fdt"](z.read("release/sm8475-motorola-oneli.dtb"))
    raw = args.stock.read_bytes()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    check(digest(raw) == STOCK_SHA, "stock SHA")
    trees = json.loads(raw)["per_fdt"]
    b, = [x for x in trees if x["provenance"].get("offset_in_dtb_region") == 0]
    o, = [x for x in trees if x["provenance"].get("table_entry") == 3]
    base, pvt = Export(b), Export(o)
    tables, stock, diag = provider(src, nodes)
    check(len(trees) == 6 and o["memreserve"] == b["memreserve"] == [], "reference trees")
    before = digest(json.dumps([b, o], sort_keys=True).encode())
    edges, status, ext, paths, widths = walk(base, pvt, src)
    owners = resources(base, pvt, nodes, status, ext, paths, src)
    tests = controls(base, pvt, src, edges, tables, stock)
    check(before == digest(json.dumps([b, o], sort_keys=True).encode()), "changed base/PVT")
    check(len(edges) == 251 and len(set(e[0] for e in edges)) == 87, "consumer coverage")
    unsupported = [e for e in edges if e[3] not in tables[e[1]] or
                   stock[e[1]].get(e[3]) != tables[e[1]][e[3]]]
    check({e[3] for e in unsupported if e[0] == "/soc/ufsphy_mem@1d80000" and e[5]} == {4, 5, 6},
          "UFS PHY witness")
    for path, number in ((UART, 3), ("/soc/qcom,qup_uart@894000", 3), (UFS, 9)):
        check(sum(e[0] == path for e in edges) == number and
              not any(e[0] == path for e in unsupported), "UART or UFS host mismatch")
    check([target for name, (target, _) in diag["inputs"].items() if name.startswith("ufs_")] ==
          ["/soc@0/phy@1d80000"] * 3, "diagnostic UFS parents")
    missing = {p: sorted(set(keys) - tree.props[p].keys()) for tree, p, keys in (
        (base, base.symbol("clock_gcc"), TYPES.values()),
        (base, base.symbol("clock_debugcc"), ["qcom,gcc"]),
        (pvt, "/fragment@79/__overlay__", ["qcom,critical-devices"]))}
    result = dict(verdict="NO-GO unchanged GCC consumer contract", controls=tests,
                  counts={k: dict(available=sum(e[1] == k and e[5] for e in edges),
                                  unavailable=sum(e[1] == k and not e[5] for e in edges)) for k in TYPES},
                  consumers=len({e[0] for e in edges}), missing_from_export=missing,
                  unsupported_ids=dict(Counter(e[3] for e in unsupported)),
                  unsupported_available=sum(e[5] for e in unsupported),
                  diagnostic_holes=[r for r in diag["references"] if
                                    r[2][0] not in tables[r[1].replace("assigned-", "")]],
                  driver_slots={k: len(v) for k, v in tables.items()},
                  fixups=[widths["local"], widths["external"]], owners=owners)
    if args.full:
        result.update(diagnostic=diag, conditional_widths=widths, incoming=[
            dict(path=p, property=k, index=i, id=num, label=label, available=ok, origin=origin,
                 stock_comparator=stock[k].get(num), mainline_export=tables[k].get(num))
            for p, k, i, num, label, ok, origin in edges])
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
