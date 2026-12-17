#!/usr/bin/env python3
"""Check the *compiled* DP-only graph and reject deliberately broken copies."""
import copy
import struct
import sys
from pathlib import Path


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse_dtb(data):
    magic, size, off_struct, off_strings, _, version, _, _, strings_len, struct_len = struct.unpack_from(">10I", data)
    check(magic == 0xd00dfeed and version >= 17 and size <= len(data), "invalid DTB header")
    check(off_struct + struct_len <= size and off_strings + strings_len <= size, "invalid DTB bounds")
    strings = data[off_strings:off_strings + strings_len]
    pos, end, stack, nodes = off_struct, off_struct + struct_len, [], {}
    while pos < end:
        token, = struct.unpack_from(">I", data, pos)
        pos += 4
        if token == 1:
            nul = data.index(b"\0", pos, end)
            name = data[pos:nul].decode()
            stack.append(name)
            path = "/" + "/".join(stack[1:])
            check(path not in nodes, "duplicate node: " + path)
            nodes[path] = {}
            pos = (nul + 4) & ~3
        elif token == 2:
            stack.pop()
        elif token == 3:
            length, offset = struct.unpack_from(">II", data, pos)
            pos += 8
            name = strings[offset:strings.index(b"\0", offset)].decode()
            check(bool(stack) and pos + length <= end, "invalid property")
            nodes["/" + "/".join(stack[1:])][name] = data[pos:pos + length]
            pos = (pos + length + 3) & ~3
        elif token == 4:
            continue
        elif token == 9:
            check(not stack, "unclosed nodes")
            return nodes
        else:
            raise ValueError(f"unknown DT token {token}")
    raise ValueError("DTB missing end token")


def cells(value):
    check(len(value) % 4 == 0, "unaligned cells")
    return list(struct.unpack(">" + "I" * (len(value) // 4), value))


def words(*values):
    return struct.pack(">" + "I" * len(values), *values)


def validate(n):
    def unique(name):
        hits = [p for p in n if p.rsplit("/", 1)[-1] == name]
        check(len(hits) == 1, f"missing/duplicate {name}: {hits}")
        return hits[0]

    def prop(p, name):
        check(p in n and name in n[p], f"missing {p}:{name}")
        return n[p][name]

    def ph(p):
        return cells(prop(p, "phandle"))[0]

    def node_by_ph(value):
        hits = [p for p, props in n.items() if props.get("phandle") == words(value)]
        check(len(hits) == 1, f"invalid phandle {value}")
        return hits[0]

    def is_enabled(p):
        return n[p].get("status", b"okay\0") in (b"okay\0", b"ok\0")

    def eq(p, key, value):
        check(prop(p, key) == value, f"unexpected {p}:{key}")

    def pair(a, b):
        eq(a, "remote-endpoint", words(ph(b)))
        eq(b, "remote-endpoint", words(ph(a)))

    qmp = unique("phy@88e8000")
    dispcc = unique("clock-controller@af00000")
    mdss = unique("display-subsystem@ae00000")
    dpu = mdss + "/display-controller@ae01000"
    dp = mdss + "/displayport-controller@ae90000"
    smmu = unique("iommu@15000000")
    gcc = unique("clock-controller@100000")
    usb = unique("usb@a600000")
    hs = unique("phy@88e3000")
    connector = "/pmic-glink/connector@0"
    ps = unique("retimer@30")
    aux = unique("sbu-mux")
    for p in (qmp, dispcc, mdss, dpu, dp, smmu, gcc, usb, hs, ps, aux, "/pmic-glink"):
        check(is_enabled(p), "required device disabled: " + p)
    for p in ("dsi@ae94000", "dsi@ae96000", "phy@ae94400", "phy@ae96400",
              "gpu@3d00000", "gmu@3d6a000", "iommu@3da0000", "clock-controller@3d90000"):
        check(not is_enabled(unique(p)), "parked component enabled: " + p)

    eq(qmp, "compatible", b"qcom,sm8475-qmp-usb3-dp-phy\0")
    eq(dispcc, "compatible", b"qcom,sm8475-dispcc\0")
    eq(mdss, "iommus", words(ph(smmu), 0x2800, 0x402))

    rail = node_by_ph(cells(prop(qmp, "vdda-phy-supply"))[0])
    pll = node_by_ph(cells(prop(qmp, "vdda-pll-supply"))[0])
    check(rail.endswith("/regulators-0/ldo1"), "wrong QMP PHY supply")
    check(pll.endswith("/regulators-1/ldo10"), "wrong QMP PLL supply")
    for r, uv in ((rail, 912000), (pll, 1200000)):
        eq(r, "regulator-min-microvolt", words(uv))
        eq(r, "regulator-max-microvolt", words(uv))
        check("regulator-always-on" not in n[r], "unexpected always-on rail")
    parent = rail.rsplit("/", 1)[0]
    s11 = parent + "/smps11"
    eq(parent, "vdd-l1-l4-supply", words(ph(s11)))
    check(cells(prop(s11, "regulator-min-microvolt"))[0] >= 966000, "S11B floor changed")

    clocks = cells(prop(dispcc, "clocks"))
    specs = []
    while clocks:
        value = clocks.pop(0)
        if value == 0:
            specs.append((None, []))
            continue
        provider = node_by_ph(value)
        count = cells(prop(provider, "#clock-cells"))[0]
        check(count <= len(clocks), "truncated dispcc clock list")
        specs.append((provider, clocks[:count]))
        del clocks[:count]
    check(len(specs) == 16, "wrong dispcc clock index layout")
    check(all(specs[x][0] is None for x in (*range(4, 8), *range(10, 16))),
          "unused DSI/DP parents must be null")
    check(specs[8] == (qmp, [1]) and specs[9] == (qmp, [2]),
          "DP clock parents not distinct QMP exports")
    check(all(specs[x][0] is not None for x in range(4)), "missing root display clock")
    assigned = cells(prop(dp, "assigned-clock-parents"))
    check(assigned == [ph(qmp), *specs[8][1], ph(qmp), *specs[9][1], ph(qmp), *specs[9][1]],
          "DP assigned clock parents broken")
    eq(dp, "phys", words(ph(qmp), 1))
    eq(dp, "phy-names", b"dp\0")

    port = lambda p, i: f"{p}/ports/port@{i}/endpoint"
    pair(port(dpu, 2), port(dp, 0))
    pair(port(dp, 1), port(qmp, 2))
    pair(port(qmp, 0), port(ps, 1))
    pair(port(ps, 0), port(connector, 1))
    pair(port(aux, 0).replace("/ports/port@0", "/port"), port(connector, 2))
    pair(port(usb, 0), port(connector, 0))
    eq(port(dp, 1), "data-lanes", words(0, 1))
    check("remote-endpoint" not in n.get(port(qmp, 1), {}), "unexpected USB3 link")
    eq(usb, "maximum-speed", b"high-speed\0")
    eq(usb, "phy-names", b"usb2-phy\0")
    eq(usb, "phys", words(ph(hs)))
    eq(usb, "qcom,select-utmi-as-pipe-clk", b"")
    eq(usb, "usb-role-switch", b"")
    check("dr_mode" not in n[usb], "unexpected fixed role")
    check("mode-switch" in n[qmp] and "orientation-switch" in n[qmp], "QMP Type-C switching absent")

    return {"qmp": qmp, "dispcc": dispcc, "mdss": mdss, "dp": dp,
            "rail": rail, "usb": usb, "gpu": unique("gpu@3d00000")}


def main():
    n = parse_dtb(Path(sys.argv[1]).read_bytes())
    keys = validate(n)
    changes = [
        (keys["qmp"], "vdda-phy-supply", words(0)),
        (keys["rail"], "regulator-min-microvolt", words(880000)),
        (keys["dispcc"], "clocks", words(0)),
        (keys["mdss"], "iommus", words(0, 0x2800, 0x402)),
        (keys["dp"] + "/ports/port@1/endpoint", "data-lanes", words(0, 1, 2, 3)),
        (keys["dp"] + "/ports/port@1/endpoint", "remote-endpoint", words(0)),
        (keys["gpu"], "status", b"okay\0"),
        (keys["usb"], "maximum-speed", b"super-speed\0"),
    ]
    for path, key, value in changes:
        bad = copy.deepcopy(n)
        bad[path][key] = value
        try:
            validate(bad)
        except ValueError as e:
            print("EXPECTED REJECT:", e)
        else:
            raise RuntimeError(f"accepted invalid fixture {path}:{key}")
    print(f"DISPLAY_DTB_PASS 1 positive, {len(changes)} negative fixtures")


if __name__ == "__main__":
    main()
