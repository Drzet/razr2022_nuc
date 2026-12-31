#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Decode a previously saved Cape CXPC window on a host. No acquisition."""
import json
import os
import stat
import struct
import sys

# MotorolaMobilityLLC/kernel-msm a509c5f71831 drivers/soc/qcom/sys_pm_vx.c
NAMES = ("TZ", "HYP", "HLOS", "L3", "SECPROC", "AUDIO", "SENSOR", "AOP",
         "DEBUG", "GPU", "DISPLAY", "COMPUTE_DSP", "TME_SW", "TME_HW",
         "MDM SW", "MDM HW", "WLAN RF", "WLAN BB", "DDR AUX", "ARC CPRF")
WINDOW = 1024
HEADER = struct.Struct("<II")
ROW = struct.Struct("<I20B")


def decode(data):
    if len(data) != WINDOW:
        raise ValueError("expected exactly 1024 bytes")
    mode, flags = HEADER.unpack_from(data)
    capacity = (mode >> 8) & 255
    duration = flags & 65535
    shift = (flags >> 16) & 255
    flush = flags >> 24
    if mode & 255 != 0xcc or mode >> 16:
        raise ValueError("unsupported mode or header extension")
    if not 1 <= capacity <= (WINDOW - HEADER.size) // ROW.size:
        raise ValueError("invalid record bound")
    if not duration or shift >= 32 or not 1 <= flush <= capacity:
        raise ValueError("unsupported CXPC flags")
    rows = []
    for i in range(capacity):
        timestamp, *values = ROW.unpack_from(data, HEADER.size + ROW.size * i)
        if not timestamp:
            break
        rows.append({"raw_timestamp": timestamp,
                     "nonzero": {k: v for k, v in zip(NAMES, values) if v}})
    if not rows:
        raise ValueError("no timestamped records")
    return {"mode": "CXPC", "capacity": capacity, "duration_ms": duration,
            "shift": shift, "flush": flush, "rows": rows}


def main():
    if len(sys.argv) != 2:
        raise ValueError("usage: python3 cape-vx.py SAVED_WINDOW")
    path = os.path.realpath(sys.argv[1])
    if path.startswith(("/sys/", "/proc/", "/dev/")) or not stat.S_ISREG(os.stat(path).st_mode):
        raise ValueError("use a retained local file only")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as src:
        info = os.fstat(src.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size != WINDOW:
            raise ValueError("expected a saved 1024-byte regular file")
        print(json.dumps(decode(src.read(WINDOW + 1)), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"Cannot decode Cape window — {exc}")
