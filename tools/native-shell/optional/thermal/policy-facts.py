#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""Reduce stock thermal-engine configs to the facts the port needs.

  policy-facts.py CONF...

Prints one JSON object: per file its SHA-256 and, per section, the functional
fields (sensor names, weights, thresholds, targets). Comments, layout and
unknown keys are dropped (unknown key NAMES are listed). Nothing is copied.
"""
import hashlib
import json
import os
import sys

NUM = {"sampling", "thresholds", "thresholds_clr", "weights", "offsets", "math",
       "set_point", "set_point_clr", "time_constant", "device_max_limit", "device_perf_floor",
       "override_c", "override_b", "override"}
STR = {"algo_type", "sensor", "sensors", "trip_sensor", "trip_sensor_logic", "device",
       "actions", "action_info"}
FLAG = {"sys_temp", "less_than", "descending", "disable", "math"}


def parse(text):
    out, cur, unknown = {}, None, set()
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1]
            if name in out:
                raise ValueError(f"duplicate section {name}")
            cur = out[name] = {}
            continue
        if cur is None:
            unknown.add("(global) " + line.split()[0])
            continue
        key, *val = line.split()
        if key in NUM and val:
            cur[key] = [int(v) for v in val]
        elif key in STR and val:
            cur[key] = val
        elif key in FLAG and not val:
            cur[key] = True
        else:
            unknown.add(key)
    return out, sorted(unknown)


def main(paths):
    if not paths:
        sys.exit(__doc__)
    res = {}
    for p in paths:
        with open(p, "rb") as f:
            blob = f.read()
        sections, unknown = parse(blob.decode("utf-8", "replace"))
        res[os.path.basename(p)] = {"sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob),
                                    "sections": sections, "ignored_keys": unknown}
    json.dump(res, sys.stdout, indent=1, sort_keys=False)
    print()


if __name__ == "__main__":
    main(sys.argv[1:])
