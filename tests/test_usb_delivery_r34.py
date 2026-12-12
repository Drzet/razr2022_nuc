#!/usr/bin/env python3
"""Round 34: immutable input graph comparison and dry-run constraints only."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import struct
import zipfile

dt = runpy.run_path(str(Path(__file__).parent / "scripts/check-oneli-dtb.py"))
cells, strings, one = dt["u32"], dt["strlist"], dt["onecell"]
dt["ARGS"].update({"interrupts-extended": "#interrupt-cells", "reset-gpios": "#gpio-cells"})
SOC = "/soc@0"
USB = SOC + "/usb@a600000"
GCC = SOC + "/clock-controller@100000"
RSC = SOC + "/rsc@17a00000"
STOCK_SHA = "1a07f09d9ce7c3c4c1bcd4317ef634b28197a93bffe464e1c63f737579063465"
ZIP_SHA = "b7e9e2ceb7f9ab827d8a3781302cd37294cf38c6043246f0a2bd29fd4526f7a1"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def index(pairs):
    out = {}
    for key, path in pairs:
        if key is not None:
            check(key not in out and key not in (0, 0xffffffff), "colliding phandle")
            out[key] = path
    return out


def resolve(table, ident):
    check(ident in table, "dangling reference")
    return table[ident]


def closure(nodes):
    """Follow typed OF references, bus ancestry and driver-implied cmd-db."""
    ids = index((one(n, "phandle"), p) for p, n in nodes.items())
    refs, errors = dt["phandle_report"](nodes)
    todo, graph, boundary = [USB], {}, []
    while todo:
        path = todo.pop()
        if path in graph or path in ("/", SOC, "/clocks", "/cpus", "/cpus/domain-idle-states",
                                     "/reserved-memory"):
            continue
        node = nodes[path]
        check(node.effective and node.status() in ("ok", "okay"), "inactive " + path)
        check(not any(e.startswith(path + " ") for e in errors), "broken reference " + path)
        edges = graph[path] = []

        def link(key, target, args=()):
            edges.append([key, target, list(args)])
            todo.append(target)

        link("parent", node.parent.path)
        for ref in refs:
            if ref["consumer"] != path:
                continue
            key, target = ref["property"], ref["provider"]
            # Keep all GCC inputs visible. Do not recruit unrelated PHYs
            # (including disabled providers) into the USB2 required walk.
            if path == GCC and key == "clocks" and target not in (
                    RSC + "/clock-controller", "/clocks/sleep-clk"):
                boundary.append([target, ref["args"], nodes[target].effective])
                continue
            link(key, target, ref["args"])
        for key in ("qcom,bcm-voters", "domain-idle-states", "wakeup-parent", "interrupt-parent"):
            for ident in cells(node.props.get(key, b"")):
                link(key, resolve(ids, ident))
        if "gpio-ranges" in node.props:
            gpio = cells(node.props["gpio-ranges"])
            check(len(gpio) == 4, "gpio ranges")
            link("gpio-ranges", resolve(ids, gpio[0]), gpio[1:])
        if "interrupts" in node.props:
            owner = node
            while "interrupt-parent" not in owner.props:
                owner = owner.parent
                check(owner is not None, "IRQ parent")
            provider = resolve(ids, one(owner, "interrupt-parent"))
            width = one(nodes[provider], "#interrupt-cells")
            irq = cells(node.props["interrupts"])
            check(width and len(irq) % width == 0, "IRQ width")
            for i in range(0, len(irq), width):
                link("interrupts", provider, irq[i:i+width])
        if path == RSC:
            cmd, = [p for p, n in nodes.items() if "qcom,cmd-db" in strings(n.props.get("compatible", b""))]
            link("cmd_db_ready", cmd)
    return graph, sorted(boundary), ids


class Export:
    def __init__(self, tree):
        self.nodes = {n["path"]: n for n in tree["node_index"]}
        self.ids = index((n.get("phandle"), p) for p, n in self.nodes.items())
        self.props = {n["path"]: n["properties"] for n in tree["nodes_with_requested_properties"]}

    def num(self, p, k):
        return self.props[p][k]["cells_be_u32"]

    def text(self, p, k):
        return strings(bytes.fromhex(self.props[p][k]["raw_hex"]))

    def symbol(self, name):
        p, = self.text("/__symbols__", name)
        check(p in self.nodes, "dangling symbol")
        return p

    def links(self, p, k, fixed=None):
        values = self.num(p, k)
        result = []
        while values:
            provider = resolve(self.ids, values[0])
            width = fixed
            if width is None:
                width, = self.num(provider, "#" + k.rstrip("s") + "-cells")
            check(len(values) > width, "short stock specifier")
            result.append([p, k, provider, values[1:width+1]])
            values = values[1+width:]
        return result


def compare_stock(base, overlay):
    edges = []

    def external(symbol, p, key):
        check(f"{p}:{key}:0" in overlay.text("/__fixups__", symbol), "missing external fixup")
        target = base.symbol(symbol)
        edges.append([p, key, target, []])
        return target

    for symbol, number in (("usb0", 23), ("usb0", 50), ("eusb2_phy0", 22),
                           ("qupv3_se5_i2c", 21), ("spmi_bus", 3), ("ufshc_mem", 19),
                           ("clock_gcc", 79)):
        external(symbol, f"/fragment@{number}", "target")
    rep = "/fragment@21/__overlay__/eusb2_repeater@4f"
    for name, key in (("S10B", "vdd18-supply"), ("L2B", "vdd3-supply"),
                      ("spmi_bus", "interrupt-parent")):
        external(name, rep, key)
    for p, prop, width in [(rep, "reset-gpio", 2), (rep, "pinctrl-0", 0),
                           ("/fragment@22/__overlay__", "dummy-supply", 0)]:
        check(overlay.num("/__local_fixups__" + p, prop) == [0], "local fixup")
        edges.extend(overlay.links(p, prop, width))
    usb, phy, i2c, gcc, ufs = map(base.symbol, ("usb0", "eusb2_phy0", "qupv3_se5_i2c",
                                              "clock_gcc", "ufshc_mem"))
    qup, dma = "/soc/qcom,qupv3_0_geni_se@9c0000", "/soc/qcom,gpi-dma@900000"
    child = usb + "/dwc3@a600000"
    # [INFERRED] Widths absent from the export are explicit Round 20 shape assumptions.
    for p in (usb, i2c, "/soc/qcom,qup_uart@99c000"):
        edges.extend(base.links(p, "clocks", 1))
    for p in (usb, phy):
        edges.extend(base.links(p, "resets", 1))
    for key in ("vdd-supply", "vdda12-supply"):
        edges.extend(base.links(phy, key, 0))
    for p in (child, qup, dma, ufs):
        edges.extend(base.links(p, "iommus"))
    for p in (usb, qup, ufs):
        edges.extend(base.links(p, "interconnects"))
    for provider in sorted({q for _, k, q, _ in edges if k == "interconnects"}):
        edges.extend(base.links(provider, "qcom,bcm-voters", 0))
    edges.extend(base.links("/soc/rsc@17a00000", "power-domains", 0))
    for p, widths in [(gcc, [1, 0]), (phy, [1, 1]), (ufs, [1]*9)]:
        data = base.num(p, "clocks")
        for width in widths:
            edges.append([p, "clocks", resolve(base.ids, data[0]), data[1:1+width]])
            data = data[width+1:]
        check(not data, "unexpected clock shape")
    for p in (usb, base.symbol("spmi_bus")):
        irq = base.num(p, "interrupts-extended")
        while irq:
            target = resolve(base.ids, irq[0])
            compat = base.nodes[target]["compatible"]
            check("arm,gic-v3" in compat or "qcom,pdc" in compat, "IRQ domain")
            width = 3 if "arm,gic-v3" in compat else 2
            check(len(irq) > width, "IRQ length")
            edges.append([p, "interrupts-extended", target, irq[1:1+width]])
            irq = irq[1+width:]
    check(overlay.nodes["/fragment@19/__overlay__"]["status"] == "ok", "PVT storage target")
    shared = {}
    for source, key, provider, args in edges:
        if source in (usb, child, phy, i2c, qup, dma):
            others = sorted({s for s, _, t, _ in edges if t == provider and
                             s in (ufs, "/soc/qcom,qup_uart@99c000")})
            if others:
                shared[provider] = others
    check(ufs in shared[gcc] and ufs in shared["/soc/apps-smmu@15000000"], "shared consumers")
    return edges, shared


def constraints(links, owners, protected, populated):
    # Abstract transaction only. Values represent resources, not DT bytes.
    check(not populated, "premature population")
    check(protected == ORIGINAL, "protected data changed")
    for provider, expected in links:
        check(provider == expected, "wrong supplier")
    check(sum(kind == "controller" for kind, _, _ in owners) == 1, "controller count")
    for i, (_, start, length) in enumerate(owners):
        check(length > 0, "zero resource")
        for _, other, size in owners[:i]:
            check(start + length <= other or other + size <= start, "overlapping owners")


ORIGINAL = dict(memory=(1, 2), reservations=(3, 4), chosen="sentinel", initrd=(5, 6), bootargs="x")


def provider_plan(rows, replacements, reviewed):
    # Replacing a shared supplier is unsafe until every retained external
    # consumer has an explicit disposition. The export only gives a lower bound.
    for p in replacements:
        for consumer in rows[p]["shared"]:
            check((p, consumer) in reviewed, "unreviewed shared consumer")


def controls(nodes, ids, base, graph, rows):
    gcc_id = one(nodes[GCC], "phandle")
    foreign = resolve(base.ids, gcc_id)
    check(foreign != GCC, "missing real collision")
    # Positive case: late-bound logical names, fresh IDs and single owners.
    fresh = max(base.ids) + 1
    relocated = {p: fresh+i for i, p in enumerate(sorted(set(graph) | {
        q for edges in graph.values() for _, q, _ in edges}))}
    table = index(list(base.ids.items()) + [(v, k) for k, v in relocated.items()])
    links = [(resolve(table, relocated[q]), q) for edges in graph.values() for _, q, _ in edges]
    owners = [("controller", 0xa600000, 0xfc100), ("gcc", 0x100000, 0x1f4200)]
    constraints(links, owners, ORIGINAL.copy(), False)
    passed = []

    def rejects(reason, action):
        try:
            action()
        except ValueError as exc:
            check(str(exc) == reason, str(exc))
            passed.append(reason)
        else:
            raise ValueError("missed " + reason)

    rejects("colliding phandle", lambda: index(list(base.ids.items()) + [(gcc_id, GCC)]))
    check(resolve(ids, gcc_id) == GCC, "wrong local GCC")
    original = nodes[USB].props["phys"]
    try:
        nodes[USB].props["phys"] = struct.pack(">I", max(ids)+1)
        rejects("broken reference " + USB, lambda: closure(nodes))
    finally:
        nodes[USB].props["phys"] = original
    rejects("unreviewed shared consumer", lambda: provider_plan(rows, [GCC], set()))
    provider_plan(rows, [GCC], {(GCC, p) for p in rows[GCC]["shared"]})
    rejects("wrong supplier", lambda: constraints([(foreign, GCC)], owners, ORIGINAL, False))
    rejects("controller count", lambda: constraints(links, owners + [owners[0]], ORIGINAL, False))
    rejects("overlapping owners", lambda: constraints(links, owners + [
        ("stock GCC", *base.num(base.symbol("clock_gcc"), "reg"))], ORIGINAL, False))
    rejects("premature population", lambda: constraints(links, owners, ORIGINAL, True))
    for key in ORIGINAL:
        rejects("protected data changed", lambda: constraints(links, owners, dict(ORIGINAL, **{key: None}), False))
    check(closure(nodes)[0] == graph, "mutated input graph")
    return dict(collision=[gcc_id, GCC, foreign], negative=passed, positive="fresh ID and single owners")


def inventory(graph, nodes, base, pvt, shared):
    """Correspondences by reviewed function/bus, never numeric handle."""
    stock_rsc = "/soc/rsc@17a00000"
    pmic = "/fragment@3/__overlay__/qcom,pm8350c@2"
    pairs = {
        USB: base.symbol("usb0"), GCC: base.symbol("clock_gcc"),
        SOC + "/phy@88e3000": base.symbol("eusb2_phy0"),
        SOC + "/geniqup@9c0000": "/soc/qcom,qupv3_0_geni_se@9c0000",
        SOC + "/geniqup@9c0000/i2c@994000": base.symbol("qupv3_se5_i2c"),
        SOC + "/geniqup@9c0000/i2c@994000/phy@4f": "/fragment@21/__overlay__/eusb2_repeater@4f",
        SOC + "/dma-controller@900000": "/soc/qcom,gpi-dma@900000",
        SOC + "/pinctrl@f100000": base.symbol("tlmm"),
        SOC + "/spmi@c400000": base.symbol("spmi_bus"),
        SOC + "/spmi@c400000/pmic@2": pmic,
        SOC + "/spmi@c400000/pmic@2/gpio@8800": pmic + "/pinctrl@8800",
        SOC + "/iommu@15000000": "/soc/apps-smmu@15000000",
        RSC + "/clock-controller": stock_rsc + "/qcom,rpmhclk",
        RSC + "/bcm-voter": stock_rsc + "/bcm_voter",
        "/clocks/xo-board": "/soc/clocks/xo_board", "/clocks/sleep-clk": "/soc/clocks/sleep_clk",
        "/psci": "/soc/psci", "/psci/power-domain-cpu-cluster0": "/soc/psci/cluster-pd",
        "/reserved-memory/memory@80860000": "/reserved-memory/aop_cmd_db_region@80860000",
        "/interconnect-0": "/soc/interconnect@0", "/interconnect-1": "/soc/interconnect@1",
    }
    for rail, supply in {"0/ldo2": "ldob2/regulator-pm8350-l2",
                         "0/ldo5": "ldob5/regulator-pm8350-l5",
                         "1/ldo10": "ldoc10/regulator-pm8350c-l10",
                         "1/bob": "bobc1/regulator-pm8350c-bob",
                         "1/smps1": "smpc1/regulator-pm8350c-s1",
                         **{f"0/smps{i}": f"smpb{i}/regulator-pm8350-s{i}" for i in (10, 11, 12)}}.items():
        pairs[RSC + "/regulators-" + rail] = stock_rsc + "/rpmh-regulator-" + supply
    rows = {}
    for p in sorted(graph):
        peer = pairs.get(p, p.replace(SOC, "/soc", 1))
        tree = pvt if peer.startswith("/fragment") else base
        node = tree.nodes.get(peer)
        comp = strings(nodes[p].props.get("compatible", b""))
        if node is None:
            action = "new group" if "/regulators-" in p else "unresolved"
        elif "/regulators-" in p:
            action = "replace rail model"
        elif set(comp) & set(node["compatible"]):
            action = "retain candidate, verify resources"
        elif not comp:
            action = "unresolved"
        else:
            action = "replace binding"
        rows[p] = dict(peer=peer if node else None, action=action, compatible=comp,
                       stock=node["compatible"] if node else None, shared=shared.get(peer, []))
        if node and (nodes[p].parent.path == SOC or p.endswith("/i2c@994000")) and (
                peer.count("/") == 2 and "reg" in nodes[p].props):
            data = cells(nodes[p].props["reg"])
            check(len(data) % 4 == 0 and not any(data[::2]), "non-32-bit MMIO")
            regs = data[1::2]
            old = tree.num(peer, "reg")
            rows[p].update(diagnostic_reg=regs, stock_reg=old, overlaps=[
                [max(a, b), min(a+x, b+y)] for a, x in zip(regs[::2], regs[1::2])
                for b, y in zip(old[::2], old[1::2]) if max(a, b) < min(a+x, b+y)])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("producer", type=Path)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    with args.producer.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    check(h.hexdigest() == ZIP_SHA, "producer SHA")
    with zipfile.ZipFile(args.producer) as z:
        blob = z.read("release/sm8475-motorola-oneli.dtb")
        config = z.read("release/kernel.config").splitlines()
        symbols = {line.split()[-1] for line in z.read("release/System.map").splitlines() if line}
        check({b"fdt_open_into", b"fdt_setprop_namelen", b"of_overlay_fdt_apply",
               b"of_resolve_phandles", b"__unflatten_device_tree"} <= symbols, "OF primitives")
    check(digest(blob) == "a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2", "DTB")
    for option in (b"OF_DYNAMIC", b"OF_OVERLAY", b"OF_RESOLVE", b"LIBFDT"):
        check(b"CONFIG_" + option + b"=y" in config, "missing " + option.decode())
    raw = args.metadata.read_bytes()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    check(digest(raw) == STOCK_SHA, "metadata SHA")
    trees = json.loads(raw)["per_fdt"]
    check(len(trees) == 6, "six trees")
    b, = [x for x in trees if x["provenance"].get("offset_in_dtb_region") == 0]
    o, = [x for x in trees if x["provenance"].get("table_entry") == 3]
    base, overlay = Export(b), Export(o)
    nodes = dt["parse_fdt"](blob)
    graph, boundary, ids = closure(nodes)
    edges, shared = compare_stock(base, overlay)
    rows = inventory(graph, nodes, base, overlay, shared)
    i2c = SOC + "/geniqup@9c0000/i2c@994000"
    pin, = [q for k, q, _ in graph[i2c] if k == "pinctrl-0"]
    check(strings(nodes[pin].props["pins"]) == ["gpio206", "gpio207"] and
          strings(nodes[pin].props["function"]) == ["qup5"], "SE5 pins")
    check(rows[i2c]["diagnostic_reg"] == rows[i2c]["stock_reg"] and
          nodes[i2c].parent.props["ranges"] == b"", "SE5 resource")
    check(strings(nodes[USB].props["dr_mode"]) == ["peripheral"] and
          strings(nodes[USB].props["maximum-speed"]) == ["high-speed"] and
          "usb-role-switch" not in nodes[USB].props, "USB role")
    check(len(rows) == 42 and len(boundary) == 7, "unexpected scope")
    check(all(rows[p]["overlaps"] for p in (USB, GCC, SOC + "/pinctrl@f100000",
                                              SOC + "/iommu@15000000")), "missing ownership conflict")
    check(base.num("/soc", "ranges") == [0, 0, 0, 0xffffffff], "stock bus translation")
    for k in ("#address-cells", "#size-cells"):
        check(one(nodes[SOC], k) == 2 and base.num("/soc", k) == [1], "bus layout")
    reg = cells(nodes[USB].props["reg"])
    check(reg == [0, 0xa600000, 0, 0xfc100], "controller range")
    # Compare resolved ICC providers, not positions, labels or cross-tree IDs.
    for key, target, argspec in graph[USB]:
        if key == "interconnects":
            peer = rows[target]["peer"]
            check(len(argspec) == 2 and base.num(peer, "#interconnect-cells") == [1] and
                  any(s == base.symbol("usb0") and k == key and t == peer
                      for s, k, t, _ in edges), "ICC ABI difference")
    check([a for k, t, a in graph[USB] if k == "clocks" and t == GCC] ==
          [[20], [169], [12], [174], [171], [175]], "integrated clocks")
    check([a for s, k, t, a in edges if s == base.symbol("usb0") and k == "clocks"
           and t == base.symbol("clock_gcc")] == [[169], [20], [12], [171], [174]],
          "stock clock reference shape")
    check(rows[GCC]["action"] == "replace binding" and
          any(k == "clocks" and t == GCC for k, t, _ in graph[USB]), "GCC boundary")
    # Disprove the USB-only proposal on actual resolved inputs. Retaining
    # GCC fails its binding. Adding a second one overlaps the original.
    # Replacing that owner crosses the shared-provider boundary.
    original = rows[GCC]
    check(original["stock_reg"] == original["diagnostic_reg"] and
          original["compatible"] == ["qcom,sm8475-gcc"] and
          original["stock"] == ["qcom,cape-gcc", "syscon"], "GCC owner")
    result = dict(verdict="NO-GO USB-only graft", providers_including_controller=len(rows),
                  edges=sum(map(len, graph.values())), stock_links=len(edges),
                  gcc_boundary=boundary, shared_witnesses=shared, controls=controls(nodes, ids, base, graph, rows),
                  unknown=["final FDT and other consumers", "clock/reset/IRQ widths where omitted",
                           "pinctrl ownership, voltage constraints, fixed clock rates, PDC ranges",
                           "PSCI idle state mapping, SMMU handoff, channel masks, probe order"])
    if args.full:
        result.update(diagnostic=graph, stock=edges, comparison=rows)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
