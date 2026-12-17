#!/usr/bin/env python3
"""Cross-producer invariants in the actual compiled external DP DTB."""
import copy
import sys
from pathlib import Path
from check_display import check, parse_dtb, words, cells, validate


def validate_transport(n):
    def unique(name):
        matches = [p for p in n if p.rsplit("/", 1)[-1] == name]
        check(len(matches) == 1, f"missing/duplicate {name}: {matches}")
        return matches[0]

    def ph(path):
        return cells(n[path]["phandle"])[0]

    def eq(path, key, expect):
        check(n[path].get(key) == expect, f"unexpected {path}:{key}")

    tl = unique("pinctrl@f100000")
    pmic = "/soc@0/spmi@c400000/pmic@2/gpio@8800"
    ps, ptn, aux = unique("retimer@30"), unique("phy@4f"), unique("sbu-mux")
    reg0 = unique("regulators-0")
    reg1 = unique("regulators-1")
    glink = "/pmic-glink"
    usb = unique("usb@a600000")
    l2b, s10b, l8c = reg0 + "/ldo2", reg0 + "/smps10", reg1 + "/ldo8"
    eq(tl, "gpio-reserved-ranges", words(28, 4, 36, 4))
    eq(glink, "orientation-gpios", words(ph(tl), 91, 0))
    eq(ps, "enable-gpios", words(ph(tl), 19, 0))
    eq(aux, "enable-gpios", words(ph(tl), 2, 1))
    eq(aux, "select-gpios", words(ph(tl), 71, 0))
    eq(ptn, "reset-gpios", words(ph(pmic), 7, 1))
    eq(aux, "vcc-supply", words(ph(l2b)))
    eq(ptn, "vdd3v3-supply", words(ph(l2b)))
    eq(ptn, "vdd1v8-supply", words(ph(s10b)))
    eq(ps, "vcc-supply", words(ph(s10b)))
    eq(ps, "vio-supply", words(ph(l8c)))
    eq(l8c, "regulator-min-microvolt", words(1800000))
    eq(l8c, "regulator-max-microvolt", words(1800000))
    eq(aux, "mode-switch", b"")
    eq(aux, "orientation-switch", b"")
    eq(usb, "role-switch-default-mode", b"peripheral\0")
    check("vbus-supply" not in n[usb], "unexpected forced VBUS supply")
    check(not any(p.startswith(ps + "/ports/port@2") for p in n), "PS5169 AUX endpoint present")
    return tl, ps, ptn, aux, l8c, usb


def main():
    n = parse_dtb(Path(sys.argv[1]).read_bytes())
    validate(n)
    tl, ps, ptn, aux, l8c, usb = validate_transport(n)
    changes = [
        (aux, "enable-gpios", words(cells(n[tl]["phandle"])[0], 2, 0)),
        (aux, "vcc-supply", words(0)),
        (ptn, "reset-gpios", n[ps]["enable-gpios"]),
        (tl, "gpio-reserved-ranges", words(28, 4)),
        (l8c, "regulator-min-microvolt", words(1900000)),
        (usb, "role-switch-default-mode", b"host\0"),
    ]
    for path, key, value in changes:
        bad = copy.deepcopy(n)
        bad[path][key] = value
        try:
            validate_transport(bad)
        except ValueError as exc:
            print("EXPECTED REJECT:", exc)
        else:
            raise ValueError("accepted invalid fixture " + path + ":" + key)
    print(f"INTEGRATED_TRANSPORT_PASS 1 positive, {len(changes)} negative fixtures")


if __name__ == "__main__":
    main()
