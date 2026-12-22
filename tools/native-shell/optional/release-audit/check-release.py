#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline release checks. Reads files only: no phone, no flashing, no writes
except the optional --manifest file.

  check-release.py image IMG MODULES.tar [--profile release|lab] [--init INIT]
                   [--firmware LIST] [--manifest OUT.json]
  check-release.py rootfs ROOTFS.tar
  check-release.py pair OLD.img OLD.tar NEW.img NEW.tar

image   boot image v4, ramdisk, module set, stamp, kernel settings, firmware
rootfs  what a Debian tarball for deb-install must not carry
pair    what an upgrade from OLD to NEW does to the way back
FAIL means do not release. NOTE needs a human decision. Exit 1 on any FAIL.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tarfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHELL = HERE.parent.parent                      # tools/native-shell
PAGE, BOOT_A = 4096, 100663296
GUARDED_INIT = "c14c1cfdd154bc03296529b94996ffa033cdae48"   # init.c blob, PID 1 guard
# Ramdisk files copied unchanged from tools/native-shell by build-lynx.sh.
SCRIPTS = {"etc/rc.local": "rc.local", "etc/profile": "profile", **{
    "bin/" + n: n for n in ("oneli-up", "oneli-charger", "dongle-test", "dp-up", "dp-watch",
                            "dp-role-watch", "deb-enter", "bt-up", "sway-up", "wifi-up")}}
CONFIG = {"CONFIG_ARM64_ONELI_FDT_TEST": "y", "CONFIG_BOOT_CONFIG": None, "CONFIG_WIREGUARD": "m",
          "CONFIG_IP_ADVANCED_ROUTER": "y", "CONFIG_IP_MULTIPLE_TABLES": "y",
          "CONFIG_IPV6_MULTIPLE_TABLES": "y", "CONFIG_ATH11K_PCI": "m", "CONFIG_USB_CONFIGFS_NCM": "y"}
# Signed or per-device files that stay on the phone.
PRIVATE = ("*.mbn", "*.mdt", "*.b[0-9][0-9]", "board.bin", "bdwlan*", "regdb.bin", "amss20.bin",
           "*zap*", "*_sqe.fw", "*.jsn", "modem*", "adsp*", "cdsp*", "slpi*")

found = []


def say(level, text):
    found.append((level, text))
    print(f"{level:4}  {text}")


def check(ok, text, bad=None):
    say("ok" if ok else "FAIL", text if ok else bad or text)
    return ok


def sha(b):
    return hashlib.sha256(b).hexdigest()


def private(name):
    return any(fnmatch.fnmatch(name.lower(), p) for p in PRIVATE)


def read_image(path):
    d = Path(path).read_bytes()
    if d[:8] != b"ANDROID!" or struct.unpack_from("<I", d, 40)[0] != 4:
        sys.exit(f"STOP: {path} is not a v4 boot image")
    ks, rs = struct.unpack_from("<2I", d, 8)
    up = lambda n: (n + PAGE - 1) // PAGE * PAGE
    r = PAGE + up(ks)
    if r + rs > len(d):
        sys.exit(f"STOP: {path} is truncated")
    raw = d[r:r + rs]
    if raw[:4] != bytes.fromhex("02214c18"):
        sys.exit("STOP: ramdisk is not legacy lz4, the only format known to boot")
    cpio = subprocess.run(["lz4", "-dc"], input=raw, stdout=subprocess.PIPE, check=True).stdout
    kernel = d[PAGE:PAGE + ks]
    m = re.search(rb"Linux version (\S+)", kernel)
    i = kernel.find(b"IKCFG_ST")
    cfg = zlib.decompressobj(31).decompress(kernel[i + 8:]).decode() if i >= 0 else None
    return {"sha256": sha(d), "size": len(d), "kernel": kernel, "ramdisk": raw, "files": read_cpio(cpio),
            "cmdline": d[44:1580].split(b"\0")[0].decode(), "signature": struct.unpack_from("<I", d, 1580)[0],
            "release": m[1].decode() if m else "?", "config": cfg}


def read_cpio(c):
    out, p = {}, 0
    while c[p:p + 6] == b"070701":
        f = [int(c[p + 6 + 8 * i:p + 14 + 8 * i], 16) for i in range(13)]
        name = c[p + 110:p + 109 + f[11]].decode()
        q = (p + 110 + f[11] + 3) & ~3
        if name == "TRAILER!!!":
            return out
        out[name.lstrip("/")] = (f[1], c[q:q + f[6]])
        p = (q + f[6] + 3) & ~3
    sys.exit("STOP: damaged ramdisk archive")


def read_modules(path):
    rel, files = None, {}
    with tarfile.open(path) as t:
        for m in t:
            parts = m.name.removeprefix("./").split("/", 3)
            if parts[:2] != ["lib", "modules"][:len(parts)] or ".." in m.name.split("/"):
                sys.exit(f"STOP: unexpected path in module archive: {m.name}")
            if len(parts) > 2:
                if rel not in (None, parts[2]):
                    sys.exit("STOP: module archive holds more than one release")
                rel = parts[2]
            if m.isfile():
                files[parts[3]] = t.extractfile(m).read()
    if not rel:
        sys.exit("STOP: empty module archive")
    return rel, files


def stamps(files):
    """build-lynx.sh: md5 over `md5sum` lines in `sort` order. That order follows
    the build host's locale, so accept C order and dictionary order."""
    names = ["./" + n for n in files if ".ko" in n.rsplit("/", 1)[-1]]
    text = "".join(n + "\n" for n in names)
    result = set()
    for loc in ("C", "C.UTF-8", "en_US.UTF-8", "en_GB.UTF-8"):
        order = subprocess.run(["sort"], input=text, capture_output=True, text=True,
                               env={"PATH": os.environ["PATH"], "LC_ALL": loc}).stdout.split()
        lines = "".join(f"{hashlib.md5(files[n[2:]]).hexdigest()}  {n}\n" for n in order)
        result.add(hashlib.md5(lines.encode()).hexdigest())
    return result


def vermagic(b):
    m = re.search(rb"vermagic=(\S+)", b)
    return m[1].decode() if m else "?"


def firmware_list(path):
    known = {}
    for line in Path(path).read_text().splitlines():
        if line and line[0] != "#":
            digest, name, licence = line.split(None, 2)
            known[name] = (digest, licence)
    return known


def cmd_image(a):
    im = read_image(a.image)
    f, rel = im["files"], im["release"]
    release = a.profile == "release"
    print(f"image {im['sha256']}\nkernel release {rel}\n")
    check(im["size"] <= BOOT_A, f"fits boot_a ({im['size']} bytes)")
    if not release and im["cmdline"] == "oneli.shell":
        say("NOTE", "rescue image: stays in the RAM shell, Debian is mounted but not started")
    else:
        check(im["signature"] == 0 and im["cmdline"] == "", "header: unsigned, empty command line",
              f"header carries a signature or command line: {im['cmdline']!r}")

    # Module archive, stamp and boot subset
    mrel, mods = read_modules(a.modules)
    kos = {n: b for n, b in mods.items() if n.endswith(".ko")}
    check(mrel == rel, "module archive matches the kernel release", f"module archive is {mrel}, kernel is {rel}")
    wrong = [n for n, b in kos.items() if vermagic(b) != rel or b[18:20] != b"\xb7\x00"]
    check(not wrong, f"all {len(kos)} modules are ARM64 for this release", f"foreign modules: {wrong[:5]}")
    stamp = f.get("etc/oneli-modules.md5", (0, b""))[1].decode().strip()
    check(stamp in stamps(mods), f"build stamp {stamp} matches the archive",
          f"build stamp {stamp or 'missing'} does not match the archive: oneli-up would delete the full set")
    side = Path(str(a.modules).removesuffix(".tar") + ".id")
    if side.exists():
        check(side.read_text().strip() == stamp, ".id sidecar matches the image", ".id sidecar differs from the image")
    else:
        say("FAIL", f"{side.name} missing: push-modules needs it")
    base = f"lib/modules/{rel}/"
    dirs = {n.split("/")[2] for n in f if re.match(r"lib/modules/[^/]+/", n)}
    check(dirs == {rel}, "ramdisk holds one module release", f"ramdisk module releases: {sorted(dirs)}")
    boot = {n[len(base):]: v[1] for n, v in f.items() if n.startswith(base) and n.endswith(".ko")}
    differ = [n for n, b in boot.items() if kos.get(n) != b]
    check(boot and not differ, f"{len(boot)} boot modules are identical to the archive", f"boot modules differ: {differ[:5]}")
    deps = dict(line.split(":", 1) for line in mods.get("modules.dep", b"").decode().splitlines())
    gap = sorted({d for n in boot for d in deps.get(n, "").split() if d not in boot})
    check(not gap, "boot module dependencies are complete", f"boot subset lacks dependencies: {gap[:5]}")
    flat = [n for n, v in f.items() if re.fullmatch(r"lib/modules/[^/]+\.ko", n) and vermagic(v[1]) != rel]
    check(not flat, "gadget and console modules match", f"stale modules: {flat}")

    # Access surface and PID 1
    init = f.get("init", (0, b""))[1]
    lab_init = b"native Linux RAM shell. Root." in init or b"/dev/ttyGS0" in init
    marker = "etc/oneli-release" in f
    if release:
        check(marker, "release marker present", "release marker missing: rc.local starts SSH with an empty root password")
        check(not lab_init, "init has no serial root shell", "init contains the serial root shell")
        if "bin/dropbearmulti" in f:
            say("NOTE", "dropbear is still in the ramdisk. rc.local does not start it when the marker is present")
    else:
        check(marker != lab_init, "lab image: marker and init agree", "marker and init disagree about the profile")
        say("NOTE", "lab profile: root without a password on USB. Never publish this image")
    blob = (SHELL / "init.c").read_bytes()
    git = hashlib.sha1(b"blob %d\0" % len(blob) + blob).hexdigest()
    if git != GUARDED_INIT:
        guard = b"if (getpid() != 1) _exit(128 + sig);" in blob
        say("NOTE" if guard else "FAIL", f"init.c {git[:12]} is not the qualified {GUARDED_INIT[:12]}, guard line "
            + ("present" if guard else "MISSING"))
    else:
        say("ok", "init.c is the qualified PID 1 guard source")
    if a.init:
        check(Path(a.init).read_bytes() == init, "init in the image is the given build", "init in the image is another build")
    else:
        say("NOTE", "init binary not compared, give --init with the build's init")
    stale = [n for n, s in SCRIPTS.items() if f.get(n, (0, None))[1] != (SHELL / s).read_bytes()]
    check(not stale, "ramdisk scripts match this checkout", f"ramdisk scripts differ from this checkout: {stale}")

    # Kernel settings
    if im["config"] is None:
        say("FAIL", "kernel carries no settings (IKCONFIG)")
    else:
        cfg = dict(re.findall(r"^(CONFIG_\w+)=(.*)$", im["config"], re.M))
        bad = {k: cfg.get(k) for k, v in CONFIG.items() if cfg.get(k) != v}
        check(not bad, "required kernel settings present, including VPN policy routing", f"kernel settings: {bad}")

    # Firmware
    known = firmware_list(a.firmware)
    here = {n[len("lib/firmware/"):]: v[1] for n, v in f.items()
            if n.startswith("lib/firmware/") and v[0] & 0o170000 == 0o100000}
    for n, b in sorted(here.items()):
        if private(n.rsplit("/", 1)[-1]):
            say("FAIL", f"firmware {n}: signed or per-device file")
        elif n not in known:
            say("FAIL" if release else "NOTE", f"firmware {n}: no licence record")
        else:
            check(sha(b) == known[n][0], f"firmware {n}: pinned, {known[n][1]}", f"firmware {n}: not the pinned version")
    for n in sorted(set(known) - set(here)):
        say("FAIL" if release else "NOTE", f"firmware {n}: missing from the ramdisk")
    if a.manifest:
        Path(a.manifest).write_text(json.dumps({
            "profile": a.profile, "kernel_release": rel, "module_stamp": stamp, "module_count": len(kos),
            "sha256": {"image": im["sha256"], "kernel": sha(im["kernel"]), "ramdisk": sha(im["ramdisk"]),
                       "init": sha(init), "modules_tar": sha(Path(a.modules).read_bytes()),
                       "config": sha((im["config"] or "").encode()),
                       **{"firmware/" + n: sha(b) for n, b in sorted(here.items())}},
            "findings": [list(x) for x in found if x[0] != "ok"]}, indent=1) + "\n")


FORBIDDEN = (("etc/ssh/ssh_host_*_key", "SSH host key, every installation would share it"),
             ("etc/NetworkManager/system-connections/*", "saved network or VPN profile"),
             ("etc/wireguard/*", "WireGuard profile"), ("var/lib/bluetooth/*", "Bluetooth pairing"),
             ("*/.*_history", "shell history"), ("var/log/journal/*", "journal"),
             ("var/log/oneli-ramdisk/*", "ramdisk log"), ("var/lib/systemd/random-seed", "random seed"),
             ("etc/oneli/ramdisk-log", "lab switch"), ("etc/oneli/handoff-delay", "lab switch"),
             ("etc/oneli/no-systemd", "lab switch"), ("etc/oneli/usb3-cycle", "lab switch"),
             ("etc/modprobe.d/oneli-test-*", "test rule"))
NOT_EMPTY = {"etc/machine-id": "machine identity", "var/lib/dbus/machine-id": "machine identity",
             "root/.ssh/authorized_keys": "owner's SSH key"}


def cmd_rootfs(a):
    names, text = set(), {}
    want = {"etc/passwd", "etc/shadow", "etc/ssh/sshd_config.d/oneli.conf"}
    with tarfile.open(a.rootfs, "r|*") as t:
        for m in t:
            n = m.name.removeprefix("./").strip("/")
            if not n:
                continue
            names.add(n)
            if m.isfile() and n in want:
                text[n] = t.extractfile(m).read().decode()
            if m.isdir():
                continue
            for pat, why in FORBIDDEN:
                if fnmatch.fnmatch(n, pat):
                    say("FAIL", f"{n}: {why}")
            value = t.extractfile(m).read().strip() if m.isfile() and n in NOT_EMPTY else b""
            if value and value != b"uninitialized":
                say("FAIL", f"{n}: {NOT_EMPTY[n]}")
            leaf = n.rsplit("/", 1)[-1]
            if m.isfile() and "firmware/" in n and "ath11k" in n and leaf in ("board.bin", "regdb.bin"):
                say("FAIL", f"{n}: Motorola calibration data")
            elif m.isfile() and n.startswith("etc/oneli/wifi-b/") and private(leaf):
                say("FAIL", f"{n}: Motorola calibration data")
            if re.search(r"etc/systemd/system/[^/]+\.wants/serial-getty@ttyGS0", n):
                say("NOTE", "login prompt on the USB serial port is enabled")
    serial = any("serial-getty@ttyGS0" in t for _, t in found)
    check("lib" in names and not any(n.startswith("lib/") for n in names), "/lib is Debian's link",
          "/lib is a real directory: Debian's usr-merge is broken")
    check(any(n in names for n in ("usr/lib/systemd/systemd",)), "systemd present", "no systemd: the handoff would stay in the ramdisk")
    for line in text.get("etc/shadow", "").splitlines():
        user, pw = line.split(":")[:2]
        if pw == "":
            say("FAIL", f"{user} has an empty password" + (", reachable on USB serial" if serial and user == "root" else ""))
        elif pw[0] not in "!*":
            say("FAIL", f"{user} has a preset password")
    if "etc/shadow" not in text:
        say("FAIL", "no etc/shadow")
    check("PasswordAuthentication no" in text.get("etc/ssh/sshd_config.d/oneli.conf", ""), "SSH accepts keys only",
          "SSH password logins are not disabled")
    for line in text.get("etc/passwd", "").splitlines():
        u = line.split(":")
        if 1000 <= int(u[2]) < 60000:
            say("FAIL", f"user account {u[0]} is preset")


def cmd_pair(a):
    old, new = read_image(a.old), read_image(a.new)
    (orel, om), (nrel, nm) = read_modules(a.old_modules), read_modules(a.new_modules)
    for im, rel, files, who in ((old, orel, om, "old"), (new, nrel, nm, "new")):
        st = im["files"].get("etc/oneli-modules.md5", (0, b""))[1].decode().strip()
        check(im["release"] == rel and st in stamps(files), f"{who} image and modules belong together",
              f"{who} image and modules do not belong together")
        im["stamp"] = st
    if old["release"] != new["release"]:
        say("ok", "releases differ: both module sets can stay on the phone, the way back needs only boot_a")
    elif old["stamp"] == new["stamp"]:
        say("ok", "same modules: the way back needs only boot_a")
    else:
        say("NOTE", f"both builds are named {new['release']} with different modules. Installing one set deletes the "
            "other, and starting the wrong image leaves only the boot subset. Keep the old archive and .id, and push "
            "them before flashing back")
    if sha(old["kernel"]) == sha(new["kernel"]):
        say("ok", "identical kernel")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("image")
    p.add_argument("image"); p.add_argument("modules")
    p.add_argument("--profile", choices=("release", "lab"), default="release")
    p.add_argument("--init"); p.add_argument("--manifest")
    p.add_argument("--firmware", default=str(HERE / "firmware.list"))
    p = sub.add_parser("rootfs"); p.add_argument("rootfs")
    p = sub.add_parser("pair")
    for n in ("old", "old_modules", "new", "new_modules"):
        p.add_argument(n)
    a = ap.parse_args()
    {"image": cmd_image, "rootfs": cmd_rootfs, "pair": cmd_pair}[a.cmd](a)
    bad = sum(x[0] == "FAIL" for x in found)
    notes = sum(x[0] == "NOTE" for x in found)
    print(f"\n{'FAIL' if bad else 'PASS'}: {bad} failed, {notes} to decide")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
