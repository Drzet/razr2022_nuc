#!/usr/bin/env python3
"""Opt-in derivative of the verified reduced-radio newc payload; never overwrite it."""
import argparse
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ANCHOR = b'say RADIO_EARLY_HOLD\nwhile :; do "$BB" sleep 60; done\n'
HOOK = b'say RADIO_EARLY_HOLD\n"$BB" sh /bin/oneli-usb-acm run || :\nwhile :; do "$BB" sleep 60; done\n'
MODULES = {"CONFIG_CONFIGFS_FS": "configfs", "CONFIG_USB_GADGET": "udc-core",
           "CONFIG_USB_LIBCOMPOSITE": "libcomposite", "CONFIG_USB_U_SERIAL": "u_serial",
           "CONFIG_USB_F_ACM": "usb_f_acm"}
REQUIRED = ("ARM64", "BLK_DEV_INITRD", "RD_GZIP", "BINFMT_SCRIPT", "PROC_FS",
            "SYSFS", "DEVTMPFS", "TMPFS", "TTY", "PRINTK", "USB_CONFIGFS_ACM")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def closure(config, root):
    cfg = set(config.splitlines())
    if any(f"CONFIG_{name}=y" not in cfg for name in REQUIRED):
        raise ValueError("missing built-in early USB diagnostic requirement")
    if not any(f"CONFIG_USB_CONFIGFS={v}" in cfg for v in ("y", "m")):
        raise ValueError("missing USB_CONFIGFS")
    deps = {}
    for line in (root / "modules.dep").read_text().splitlines():
        name, sep, rest = line.partition(":")
        if not sep or name in deps:
            raise ValueError("invalid modules.dep")
        deps[name] = rest.split()
    order = []

    def visit(name, stack=()):
        p = PurePosixPath(name)
        if (p.is_absolute() or ".." in p.parts or not name.endswith(".ko") or
                name in stack or name not in deps or not (root / name).is_file()):
            raise ValueError("missing/invalid/cyclic module dependency: " + name)
        if name not in order:
            for dep in deps[name]:
                visit(dep, (*stack, name))
            order.append(name)

    for symbol, module in MODULES.items():
        if symbol + "=y" in cfg:
            continue
        if symbol + "=m" not in cfg or "CONFIG_MODULES=y" not in cfg:
            raise ValueError("missing gadget configuration: " + symbol)
        matches = [name for name in deps if PurePosixPath(name).name == module + ".ko"]
        if len(matches) != 1:
            raise ValueError("missing/ambiguous gadget module: " + module)
        visit(matches[0])
    return order


def stage(a):
    spec = importlib.util.spec_from_file_location("native_diag", HERE / "build-native-diag.py")
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    if not re.fullmatch(r"[A-Za-z0-9._+-]+", a.release) or a.release in (".", ".."):
        raise ValueError("invalid kernel release")
    prefix = "lib/modules/" + a.release + "/"
    root = a.installed / prefix
    config = a.config.read_text()
    order = closure(config, root)
    hashes = {}
    for line in a.module_sha256.read_text().splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (lib/modules/[^\s]+\.ko)", line)
        if not match or match[2] in hashes:
            raise ValueError("invalid module digest manifest")
        hashes[match[2]] = match[1]

    def checked(name):
        data = (a.installed / name).read_bytes()
        if hashes.get(name) != sha(data):
            raise ValueError("module digest mismatch: " + name)
        if data[:6] != b"\x7fELF\x02\x01" or int.from_bytes(data[18:20], "little") != 183:
            raise ValueError("not AArch64 ELF: " + name)
        magic = subprocess.check_output(["modinfo", "-F", "vermagic", str(a.installed / name)], text=True).split()
        if not magic or magic[0] != a.release or "aarch64" not in magic:
            raise ValueError("module ABI mismatch: " + name)
        return data

    base_data, base_entries = native.validate_archive(a.base)
    init = base_data["init"][1]
    if init.count(ANCHOR) != 1 or b"RADIO_EARLY_READY_V1" not in init or b"RADIO_EARLY_QEMU_SHUTDOWN" not in init:
        raise ValueError("unexpected resident radio init")
    entries = {}
    kinds = {stat.S_IFDIR: "dir", stat.S_IFREG: "file", stat.S_IFLNK: "link", stat.S_IFCHR: "char"}
    for name, mode, data, major, minor in base_entries:
        if name.endswith(".ko") and (not name.startswith(prefix) or checked(name) != data):
            raise ValueError("resident module differs from selected build: " + name)
        entries[name] = native.record(name, kinds[stat.S_IFMT(mode)], data, stat.S_IMODE(mode), major, minor)
    entries["init"] = native.record("init", "file", init.replace(ANCHOR, HOOK))

    def add(name, data, mode=0o644):
        for parent in reversed(PurePosixPath(name).parents):
            path = str(parent)
            if path != "." and path not in entries:
                entries[path] = native.record(path, "dir")
        if name in entries and entries[name][2] != data:
            raise ValueError("archive path collision: " + name)
        entries[name] = native.record(name, "file", data, mode)

    for name in order:
        add(prefix + name, checked(prefix + name))
    add("bin/oneli-usb-acm", (HERE / "oneli-usb-acm.sh").read_bytes(), 0o755)
    add("etc/oneli-acm.release", (a.release + "\n").encode())
    add("etc/oneli-acm.modules", "".join(name + "\n" for name in order).encode())
    a.output.mkdir(parents=True, exist_ok=False)
    raw = a.output / "radio-usb-acm.cpio"
    gz = a.output / "radio-usb-acm.cpio.gz"
    raw.write_bytes(native.archive(list(entries.values())))
    gz.write_bytes(gzip.compress(raw.read_bytes(), compresslevel=9, mtime=0))
    native.verify_payload(raw, gz)
    meta = {"kernel_release": a.release, "base_sha256": sha(a.base.read_bytes()),
            "config_sha256": sha(a.config.read_bytes()), "module_manifest_sha256": sha(a.module_sha256.read_bytes()),
            "module_order": order, "cpio_sha256": sha(raw.read_bytes()), "gzip_sha256": sha(gz.read_bytes()),
            "hardware_tested": False}
    (a.output / "usb-acm-inputs.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "config", "installed", "module-sha256", "output"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--release", required=True)
    stage(p.parse_args())


if __name__ == "__main__":
    main()
