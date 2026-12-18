#!/usr/bin/env python3
"""Validate actual compiled opt-in DTB; reject GPU without its 3 providers."""
import argparse
import re
import subprocess
from pathlib import Path
import sys

NODES = ("gpu@3d00000", "gmu@3d6a000",
         "clock-controller@3d90000", "iommu@3da0000")
ZAP = 'firmware-name = "qcom/oneli/a730_zap.mdt";'

def check(dts):
    for name in NODES:
        m = re.search(r"(?ms)^\\s*" + re.escape(name) + r"\\s*\\{(.*?)^\\s*\\};", dts)
        if not m:
            raise ValueError("missing node " + name)
        if not re.search(r'(?m)^\\s*status = "okay";$', m.group(1)):
            raise ValueError("GPU provider not enabled: " + name)
    if ZAP not in dts:
        raise ValueError("missing exact signed ZAP firmware-name")
    return True

def selftest():
    example = "\\n".join(
        n + ' {\\n status = "okay";\\n};' for n in NODES
    ).replace("\\n", "\n") + "\n" + ZAP
    assert check(example)
    for name in NODES:
        broken = example.replace(name + ' {\n status = "okay";',
                                 name + ' {\n status = "disabled";')
        try:
            check(broken)
        except ValueError:
            continue
        raise AssertionError("accepted disabled node " + name)
    try:
        check(example.replace(ZAP, ""))
    except ValueError:
        pass
    else:
        raise AssertionError("accepted missing signed ZAP")
    print("GPU_DTB_CHECKER_SELFTEST_PASS")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--selftest", action="store_true")
    p.add_argument("dtb", nargs="?")
    args = p.parse_args()
    if args.selftest:
        selftest()
        return 0
    if not args.dtb or not Path(args.dtb).is_file():
        p.error("compiled DTB is required")
    result = subprocess.run(["dtc", "-I", "dtb", "-O", "dts", args.dtb],
                            capture_output=True, text=True, check=True)
    check(result.stdout)
    print("GPU_DTB_PROVIDER_GROUP_PASS", args.dtb)
    return 0

if __name__ == "__main__":
    sys.exit(main())
