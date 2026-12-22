#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""Compare the SM8450/SM8475 C-PHY tables of a patched camss driver with the
table Motorola published for the same PHY, and show the rate entry a sensor
needs.

  phycmp.py cam_csiphy_2_1_3_hwreg.h camss-csiphy-3ph-1-0.c

First file: MotorolaMobilityLLC/vendor-qcom-opensource-camera-kernel f5623bb8,
drivers/cam_sensor_module/cam_csiphy/include. Second: Drzet/linux 6ae44419
plus royka1/diting-ubuntu patches 0057 and 0070 to 0073. Both are GPL-2.0.
"""
import re
import sys

v, d = (open(p).read() for p in sys.argv[1:3])
ent = lambda t: {int(a, 16): int(b, 16) for a, b in re.findall(r"\{\s*(0x[0-9A-Fa-f]+),\s*(0x[0-9A-Fa-f]+),", t)}
linux = lambda n: ent(re.search(n + r"\[\] = \{(.*?)\n\};", d, re.S)[1])
rates = {int(x.split(",")[0]): ent(x) for x in re.split(r"\.bandwidth = ", v)[1:]}
bad = 0
pairs = [("lanes", ent(re.search(r"csiphy_3ph_v2_1_3_reg\[.*?=\s*\{(.*?)\n\};", v, re.S)[1]), linux("lane_regs_sm8450_cphy"))]
have = sorted(int(x) for x in re.findall(r"lane_regs_sm8450_cphy_(\d+)\[\]", d))
pairs += [(f"rate {m}", rates[m * 10**6], linux(f"lane_regs_sm8450_cphy_{m}")) for m in have]
for name, a, b in pairs:
    bad |= a != b
    print(f"{name}: {len(a)} published, {len(b)} in Linux, {sum(a.get(k) == x for k, x in b.items())} equal")
print(f"published entries up to {max(rates) / 2.28e9:.1f} Gsym/s per trio, in Linux up to {max(have) / 2280:.1f}")
for name, pix in (("published OV50A mode", 1316.016e6), ("stock Oneli OV50A mode", 1915.2e6)):
    sym = pix * 10 / (3 * 16 / 7)       # 10 bit, three trios, 16 bits per 7 symbols
    need = next(r for r in sorted(rates) if r >= sym * 2.28)
    use = next((m for m in have if m * 1e6 >= sym * 2.28), None)
    print(f"{name}: {sym / 1e9:.2f} Gsym/s per trio, vendor entry {need // 10**6}, Linux entry {use or 'none'}")
sys.exit(bad)
