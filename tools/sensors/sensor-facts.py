#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""Wiring facts from a stock vendor tree's sensor configuration. Read only.

  sensor-facts.py VENDOR_DIR > facts.json
  sensor-facts.py --all FILE.json ...      every value of a few small files

VENDOR_DIR is the root of the stock vendor partition, mounted read-only.
Prints file names, hashes, the boards each file is for, and only the fields
that say how a chip is wired and mounted. No stock file is copied.
"""
import hashlib, json, re, sys
from pathlib import Path

KEEP = re.compile(r"^(bus_\w+|m(in|ax)_bus_speed\w*|slave_\w+|reg_addr_type|\w*irq\w*|interrupt\w*|"
                  r"num_rail|\w*rail\w*|\w*gpio\w*|rigid_body_type|hw_id|res_idx|is_dri|sync_stream|"
                  r"[xyz]|placement|orient\w*|i3c_address|device_mode|num_state|state\w*|type|vendor|name)$")


def leaves(node, path=(), every=False):
    if not isinstance(node, dict):
        return
    if "data" in node and not isinstance(node["data"], dict):
        if path and (every or KEEP.match(path[-1])):
            yield "/".join(path), node["data"]
        return
    for k, v in node.items():
        if k != "config" or path:
            yield from leaves(v, path + (k.lstrip("."),), every)


def main(root):
    out = {"files": {}, "configs": {}, "unreadable": {}}
    etc = root / "etc/sensors"
    for f in sorted(p for p in etc.rglob("*") if p.is_file()):
        b = f.read_bytes()
        rel = str(f.relative_to(root))
        out["files"][rel] = {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
        if f.suffix != ".json":
            continue
        try:
            j = json.loads(b.decode("utf-8", "replace"))
        except ValueError as e:
            out["unreadable"][f.name] = str(e)
            continue
        d = dict(leaves(j))
        out["configs"][f.name] = {"for": j.get("config", {}), "fields": d}
    for k in ("sns_reg_config", "hals.conf"):
        for f in etc.rglob(k):
            out[k] = [l for l in f.read_text(errors="replace").splitlines() if l and not l.startswith("#")]
    json.dump(out, sys.stdout, indent=1)
    print()


if len(sys.argv) > 2 and sys.argv[1] == "--all":
    for f in sys.argv[2:]:
        print("--", f)
        for n, (k, v) in enumerate(leaves(json.loads(Path(f).read_text(errors="replace")), every=True)):
            if n < 120:
                print(f"{k} = {v}")
    sys.exit()
if len(sys.argv) != 2:
    sys.exit(__doc__)
main(Path(sys.argv[1]))
