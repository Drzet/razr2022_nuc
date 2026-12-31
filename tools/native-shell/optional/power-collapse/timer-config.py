#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Read the retained cat5 margay5 image. No build or device access."""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zlib

RECIPE = "46eccaf7ed0ee76dbd21c02932f74d0cc20ed2a417a08d034e5e464329757a87"
RELEASE = "7.3.0-rc6-margay5"
KEYS = """HZ HZ_PERIODIC HIGH_RES_TIMERS NO_HZ_COMMON NO_HZ_IDLE NO_HZ_FULL
GENERIC_CLOCKEVENTS_BROADCAST TICK_ONESHOT ARM_ARCH_TIMER CPU_IDLE
CPU_IDLE_GOV_MENU CPU_IDLE_GOV_TEO ARM_PSCI_CPUIDLE PM_GENERIC_DOMAINS
PROC_FS DEBUG_FS KALLSYMS KPROBES FTRACE TRACING EVENT_TRACING
TRACEPOINTS PERF_EVENTS BPF_EVENTS TIMERFD POSIX_TIMERS""".split()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def report(root):
    def record(ext):
        return (root / ("margay5." + ext)).read_text().strip()

    need(record("recipe") == RECIPE, "unexpected recipe")
    name = Path(record("image")).name
    need(re.fullmatch(r"oneli-shell-[0-9a-f]{8}\.img", name), "unexpected image name")
    image = root / name
    need(image.is_file() and 4096 < image.stat().st_size <= 100663296, "invalid image")
    data = image.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    need(name == f"oneli-shell-{digest[:8]}.img" and
         record("sha256").splitlines()[0] == f"{digest}  {name}", "image digest mismatch")
    entry = json.loads(Path(record("set")).read_text())
    need(isinstance(entry, dict) and entry.get("release") == RELEASE and
         entry.get("image_sha256") == digest, "build set mismatch")
    need(data[:8] == b"ANDROID!" and struct.unpack_from("<I", data, 40)[0] == 4,
         "not a v4 image")
    size, ram = struct.unpack_from("<II", data, 8)
    need(len(data) == 4096 * (1 + (size + 4095)//4096 + (ram + 4095)//4096),
         "image length mismatch")
    kernel = data[4096:4096 + size]
    need(kernel[56:60] == b"ARMd", "missing raw arm64 kernel")
    banner = re.findall(rb"Linux version " + re.escape(RELEASE.encode()) +
                        rb" [^\x00\n]{0,1024}? #([0-9]+)\b", kernel)
    need(len(banner) == 1, "cannot identify kernel build")
    marker = b"IKCFG_ST\x1f\x8b\x08"
    need(kernel.count(marker) == 1, "missing or ambiguous embedded config")
    unzip = zlib.decompressobj(31)
    raw = unzip.decompress(kernel[kernel.index(marker) + 8:], 2**20)
    need(unzip.eof and unzip.unused_data.startswith(b"IKCFG_ED"), "invalid config stream")
    cfg = dict(re.findall(r"^CONFIG_(\w+)=(.*)$", raw.decode(), re.M))
    need(cfg.get("LOCALVERSION") == '"-margay5"' and cfg.get("HZ", "").isdigit(),
         "unexpected config")
    return {"image_sha256": digest, "release": RELEASE, "build": int(banner[0]),
            "config": {key: cfg.get(key, "unset") for key in KEYS}}


if __name__ == "__main__":
    try:
        print(json.dumps(report(Path.home() / "oneli/margay5/home/oneli/shell"), indent=2))
    except (ValueError, OSError, zlib.error, IndexError) as exc:
        sys.exit("Cannot verify retained margay5 image. " + (getattr(exc, "strerror", None) or str(exc)))
