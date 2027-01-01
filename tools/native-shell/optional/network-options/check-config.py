#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Prepare/check #151 from the retained installed margay5 configuration.
Never build Image/modules; never install or talk to a phone.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

D = Path(__file__).resolve().parent
FLOOR = {"n": 0, "m": 1, "y": 2}
BOOT_LIMIT = 100663296
# These are pre-existing prerequisites, not silently added by a networking
# fragment. A missing one requires review of the exact baseline and scope.
BASE_REQUIRED = """
NET INET IPV6 NETFILTER USB MODULES UNIX PACKET
NAMESPACES NET_NS PID_NS IPC_NS UTS_NS
CGROUPS CGROUP_SCHED CPUSETS BLK_CGROUP
MEMCG CGROUP_PIDS CGROUP_BPF BPF_SYSCALL KEYS POSIX_MQUEUE SECCOMP SECCOMP_FILTER
VETH BRIDGE BRIDGE_NETFILTER OVERLAY_FS
NF_TABLES NF_NAT NF_CONNTRACK NFT_CT NETFILTER_XT_MATCH_ADDRTYPE NETFILTER_XT_MATCH_CONNTRACK
ARM64_ONELI_FDT_TEST
""".split()
# The hidden, defaulted and selected dependencies to verify as well. Some are
# tristates, and may be built in because of other consumers.
CLOSURE = dict.fromkeys("""
NF_TABLES_IPV4 NF_TABLES_IPV6 XFRM XFRM_ALGO XFRM_ESP
CRYPTO_AES CRYPTO_AUTHENC CRYPTO_CBC CRYPTO_ECHAINIV CRYPTO_GCM CRYPTO_HMAC
CRYPTO_SEQIV CRYPTO_SHA256 CRYPTO_CCM CRYPTO_LIB_AES_CBC_MACS CRYPTO_LIB_ARC4
CRYPTO_LIB_MD5 CRYPTO_LIB_SHA256 CRYPTO_LIB_SHA512 NLS NLS_UCS2_UTILS
KEYS DNS_RESOLVER ASN1 OID_REGISTRY NETFS_SUPPORT
NF_DEFRAG_IPV4 NF_DEFRAG_IPV6 NETFILTER_NETLINK NET_CRC32C
NF_NAT_MASQUERADE NF_NAT_REDIRECT NFT_REJECT_IPV4 NFT_REJECT_IPV6
NFT_REJECT_INET NF_REJECT_IPV4 NF_REJECT_IPV6 NFT_FIB
NF_LOG_IPV6 MII NET_SCH_FIFO
""".split(), "m")
for k in ("NF_TABLES_IPV4", "NF_TABLES_IPV6", "XFRM"):
    CLOSURE[k] = "y"

def fail(msg):
    raise ValueError(msg)

def read(p):
    data = Path(p).read_bytes()
    if data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(data)
    return data

def digest(data):
    return hashlib.sha256(data).hexdigest()

def parse(data):
    values = {}
    for line in data.decode().splitlines():
        m = re.fullmatch(r"CONFIG_(\w+)=(.*)", line)
        n = re.fullmatch(r"# CONFIG_(\w+) is not set", line)
        if m or n:
            k, v = (m[1], m[2]) if m else (n[1], "n")
            if k in values:
                fail("duplicate config key: " + k)
            values[k] = v
    return values

def check_floor(values, needs, label):
    missing = [f"{k}: need {v}, have {values.get(k, 'absent')}"
               for k, v in needs.items()
               if FLOOR.get(values.get(k, "n"), -1) < FLOOR[v]]
    if missing:
        fail(label + ":\n" + "\n".join(missing))

def base(path, expected):
    data = read(path)
    if not re.fullmatch(r"[0-9a-f]{64}", expected) or digest(data) != expected:
        fail("baseline decompressed SHA256 mismatch")
    c = parse(data)
    if (c.get("LOCALVERSION") != '"-margay5"' or c.get("ARM64") != "y"
            or b"Linux/arm64 7.3.0-rc6 Kernel Configuration" not in data
            or len(c) < 1000):
        fail("not a complete installed margay5 arm64 configuration")
    if c.get("NF_CONNTRACK_MARK", "n") != "n":
        fail("baseline does not reproduce issue #151")
    if c.get("BOOT_CONFIG", "n") != "n":
        fail("baseline violates Oneli FDT contract")
    check_floor(c, dict.fromkeys(BASE_REQUIRED, "m"), "baseline prerequisite missing; coordinator review")
    return data, c

def delta(old, new):
    keys = sorted(old.keys() | new.keys())
    return {k: [old.get(k, "n"), new.get(k, "n")] for k in keys
            if old.get(k, "n") != new.get(k, "n")}

def validate(old, new, localversion=None):
    desired = parse(read(D / "network.config"))
    check_floor(new, {**CLOSURE, **{k:v for k,v in desired.items() if v != "n"}}, "olddefconfig dropped requested/selected feature")
    check_floor(new, dict.fromkeys(BASE_REQUIRED, "m"), "lost baseline prerequisite")
    if new.get("CIFS_ALLOW_INSECURE_LEGACY", "n") != "n":
        fail("newly enabled CIFS must not enable legacy SMB by default")
    changes = delta(old, new)
    expected_release = old.get("LOCALVERSION") if localversion is None else '"' + localversion + '"'
    if new.get("BOOT_CONFIG", "n") != "n" or new.get("LOCALVERSION") != expected_release:
        fail("FDT contract or release name changed in config-only check")
    # No silent removals, demotions, or unrelated scalar/choice changes.
    # Additions and promotions can be Kconfig selections: report all for review.
    unexpected = {k: v for k, v in changes.items()
                  if k != "LOCALVERSION" and v[0] != "n" and not (v[0] == "m" and v[1] == "y")}
    if unexpected:
        fail("existing settings changed; coordinator review: " + json.dumps(unexpected, sort_keys=True))
    return changes

def report(old, new, directory=None):
    changes = delta(old, new)
    record = {
        "changes": changes,
        "new_builtin": [k for k, v in changes.items() if v == ["n", "y"]],
        "promoted_to_builtin": [k for k, v in changes.items() if v == ["m", "y"]],
        "new_module": [k for k, v in changes.items() if v == ["n", "m"]],
    }
    if directory:
        (directory / "delta.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record, indent=2))

def prepare(args):
    data, old = base(args.baseline, args.sha256)
    source = Path(args.kernel).resolve(strict=True)
    out = Path(args.output).resolve()
    if out.exists() or source == out or source in out.parents:
        fail("output must be a fresh directory outside the kernel tree")
    if not (source / "scripts/config").is_file() or not (source / "Kconfig").is_file():
        fail("complete matching kernel source required")
    # Use the coordinator's fully patched margay5 source (or next source
    # with separately approved patches), not a vendor or defconfig tree.
    version = subprocess.check_output(["make", "-s", "-C", str(source), "kernelversion"], text=True).strip()
    if version != "7.3.0-rc6":
        fail("unexpected kernel source version " + version)
    out.mkdir(parents=True)
    config = out / ".config"
    config.write_bytes(data)
    for k, v in parse(read(D / "network.config")).items():
        if v != "n" and FLOOR.get(old.get(k, "n"), -1) >= FLOOR[v]:
            continue
        subprocess.run(["bash", str(source / "scripts/config"), "--file", str(config),
                        {"y": "--enable", "m": "--module", "n": "--disable"}[v], k], check=True)
    env = os.environ.copy()
    for k in ("KCONFIG_CONFIG", "KCONFIG_ALLCONFIG", "KCONFIG_DEFCONFIG_LIST", "KBUILD_OUTPUT", "KBUILD_KCONFIG"):
        env.pop(k, None)
    subprocess.run(["make", "-C", str(source), "O=" + str(out), "ARCH=arm64", "olddefconfig"],
                   env=env, check=True)
    new = parse(config.read_bytes())
    report(old, new, out)
    validate(old, new)
    print("PASS: configuration floors retained; review the complete delta.json before selection.")
    print("No Image or module build. Final config SHA256:", digest(config.read_bytes()))

def compare(args):
    _, old = base(args.baseline, args.sha256)
    new = parse(read(args.final))
    report(old, new)
    validate(old, new, args.localversion)
    print("PASS: configuration floors retained; review complete delta.")

def sizes(args):
    a, b = Path(args.baseline_image), Path(args.candidate_image)
    if not a.is_file() or not b.is_file() or a == b:
        fail("two distinct existing packed boot image files required")
    for p in (a, b):
        with p.open("rb") as f:
            if f.read(8) != b"ANDROID!":
                fail("not an Android boot image: " + str(p))
    if not hashlib.sha256(a.read_bytes()).hexdigest().startswith("4570946c"):
        fail("baseline image is not recorded margay5 4570946c")
    x, y = a.stat().st_size, b.stat().st_size
    print(f"margay5={x} candidate={y} delta={y-x:+d} boot_a={BOOT_LIMIT} headroom={BOOT_LIMIT-y}")
    if y > BOOT_LIMIT:
        fail("packed image exceeds boot_a")
    for label, pair in (("raw Image", args.raw), ("module archive", args.modules)):
        if pair:
            old, new = map(Path, pair)
            if not old.is_file() or not new.is_file():
                fail(label + ": missing file")
            u, v = old.stat().st_size, new.stat().st_size
            print(f"{label}: baseline={u} candidate={v} delta={v-u:+d}")
    print("PASS: size only; no install/release authorization.")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for mode, fn in (("prepare", prepare), ("compare", compare)):
        q = sub.add_parser(mode)
        q.add_argument("baseline", help="actual captured /proc/config.gz or same config extracted from margay5 image")
        q.add_argument("sha256", help="verified SHA256 of decompressed baseline")
        if mode == "prepare":
            q.add_argument("kernel")
            q.add_argument("output")
        else:
            q.add_argument("final")
            q.add_argument("--localversion", help="explicitly approved next CONFIG_LOCALVERSION, e.g.=-margay6")
        q.set_defaults(fn=fn)
    q = sub.add_parser("sizes")
    q.add_argument("baseline_image")
    q.add_argument("candidate_image")
    q.add_argument("--raw", nargs=2, metavar=("BASE_IMAGE", "NEW_IMAGE"))
    q.add_argument("--modules", nargs=2, metavar=("BASE_TAR", "NEW_TAR"))
    q.set_defaults(fn=sizes)
    a = p.parse_args()
    a.fn(a)

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        sys.exit("STOP: " + str(e))
