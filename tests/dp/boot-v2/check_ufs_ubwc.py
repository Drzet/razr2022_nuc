#!/usr/bin/env python3
"""Independent DTB graph checks; storage is not opened or mounted."""
import copy
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "boot"))
from check_display import check, parse_dtb, words

HOST = "/soc@0/ufshc@1d84000"
PHY = "/soc@0/phy@1d80000"
TLMM = "/soc@0/pinctrl@f100000"
SMMU = "/soc@0/iommu@15000000"
RAILS = "/soc@0/rsc@17a00000/"
L5, L7, L9, L10 = (RAILS + x for x in ("regulators-0/ldo5", "regulators-0/ldo7", "regulators-0/ldo9", "regulators-1/ldo10"))

def validate(n):
    def eq(path, key, expected):
        check(n.get(path, {}).get(key) == expected, f"{path}:{key}")
    def ph(path):
        return n[path]["phandle"]
    def enabled(path):
        check(path in n and n[path].get("status", b"okay\0") in (b"okay\0", b"ok\0"), f"disabled/missing {path}")
    for path in (HOST, PHY, TLMM, SMMU, L5, L7, L9, L10):
        enabled(path)
    check(b"qcom,sm8475" in n["/"]["compatible"].split(b"\0"), "SM8475 machine matching")
    eq(PHY, "compatible", b"qcom,sm8475-qmp-ufs-phy\0")
    eq(HOST, "phys", ph(PHY))
    eq(HOST, "phy-names", b"ufsphy\0")
    eq(HOST, "lanes-per-direction", words(2))
    eq(HOST, "iommus", ph(SMMU) + words(224, 0))
    eq(HOST, "reset-gpios", ph(TLMM) + words(210, 1))
    for path, key, rail in ((HOST,"vcc-supply",L7),(HOST,"vccq-supply",L9),(HOST,"vdd-hba-supply",L9),(PHY,"vdda-phy-supply",L5),(PHY,"vdda-pll-supply",L10)):
        eq(path, key, ph(rail))
    eq(HOST, "vcc-max-microamp", words(1100000))
    eq(HOST, "vccq-max-microamp", words(1200000))
    for rail, uv in ((L5,880000),(L7,2504000),(L9,1200000),(L10,1200000)):
        for limit in ("min","max"):
            eq(rail, f"regulator-{limit}-microvolt", words(uv))

def negatives(n):
    mutations = [(HOST,"status",b"disabled\0"),(PHY,"status",b"disabled\0"),(HOST,"vcc-supply",n[L9]["phandle"]),(HOST,"reset-gpios",n[TLMM]["phandle"]+words(210,0)),(L7,"regulator-max-microvolt",words(3544000)),("/","compatible",b"motorola,oneli\0")]
    for path, prop, value in mutations:
        broken=copy.deepcopy(n)
        broken[path][prop]=value
        try:
            validate(broken)
        except ValueError:
            continue
        raise AssertionError(f"accepted broken {path}:{prop}")
    print(f"UFS_GRAPH_PASS 1 positive, {len(mutations)} negatives")

if __name__ == "__main__":
    nodes=parse_dtb(Path(sys.argv[1]).read_bytes())
    validate(nodes)
    negatives(nodes)
