#!/usr/bin/env python3
"""Verify the accepted USB2 producer and reuse the resident radio/ACM archive builders."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace
import zipfile

HERE = Path(__file__).resolve().parent
KERNEL = "8358090d0078139dcb5ac47d66a441232abd3822"
WORKFLOW = "c21cb59e17a0fc32184101455663ccafd04745fc"
RELEASE = "7.3.0-rc6-oneli-usb2diag1-g8358090d0078"
RUN = 48963434302
ARTIFACT = 16613391660
ZIP_SHA = "b7e9e2ceb7f9ab827d8a3781302cd37294cf38c6043246f0a2bd29fd4526f7a1"
ZIP_SIZE = 44661310
BUSYBOX_DEB_SHA = "c833be48abfa16bc19c4966ec93e289ff1ce5d2f1476cad3a57bd105378cd15c"
CHECKS = {
    "Image": "d610e33560193d9f9bd98cda8a500e683fcb72ec95680d7ff61ff9324050f297",
    "sm8475-motorola-oneli.dtb": "a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2",
    "kernel.config": "f7b1895f306b55a92c65449120ec9dbcd561b54a0667d68a1e2cdbcdded8ccfc",
    "radio-modules.tar.zst": "e1ed2be277cae0152eb3ccf0b1d807884622ad65479920ffa54aace7967c8a24",
}
FILES = set(CHECKS) | {"Module.symvers", "System.map", "modules.order",
                       "kernel.release", "module-sha256.txt", "source-identity.txt"}
PREPOWER = "kernel/drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.ko"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def manifest(path, pattern):
    entries = {}
    for line in path.read_text().splitlines():
        m = re.fullmatch(pattern, line)
        require(m is not None, "malformed digest manifest: " + line)
        name = m[2].removeprefix("./")
        require(name not in entries, "duplicate manifest entry: " + name)
        entries[name] = m[1]
    return entries


def inspect(zip_path, work):
    require(zip_path.stat().st_size == ZIP_SIZE and sha(zip_path) == ZIP_SHA,
            "wrong producer ZIP size/digest")
    release = work / "release"
    release.mkdir()
    with zipfile.ZipFile(zip_path) as z:
        names = [name for name in z.namelist() if name.startswith("release/") and not name.endswith("/")]
        require(len(names) == 11 and set(names) == {"release/" + n for n in FILES | {"SHA256SUMS"}},
                "unexpected producer release tree")
        for name in names:
            (release / Path(name).name).write_bytes(z.read(name))
    sums = manifest(release / "SHA256SUMS", r"([0-9a-f]{64})  ((?:\./)?[A-Za-z0-9._-]+)")
    require(set(sums) == FILES, "wrong release manifest")
    for name, digest in sums.items():
        require(sha(release / name) == digest, "release digest mismatch: " + name)
    require(all(sums[name] == value for name, value in CHECKS.items()), "wrong accepted binary")
    require((release / "Image").stat().st_size == 36502016, "wrong Image length")
    require((release / "kernel.release").read_text().strip() == RELEASE, "wrong release")
    identity = dict(line.split("=", 1) for line in (release / "source-identity.txt").read_text().splitlines())
    for key, value in {"kernel_source": KERNEL, "project_workflow": WORKFLOW,
                       "kernel_release": RELEASE, "LOCALVERSION": "-oneli-usb2diag1",
                       "reduced_config_sha256": CHECKS["kernel.config"],
                       "dtb_sha256": CHECKS["sm8475-motorola-oneli.dtb"]}.items():
        require(identity.get(key) == value, "wrong source identity: " + key)
    installed = work / "installed"
    installed.mkdir()
    subprocess.run(["tar", "--no-same-owner", "-I", "zstd", "-xf",
                    str(release / "radio-modules.tar.zst"), "-C", str(installed)], check=True)
    lib = installed / "lib/modules"
    require({p.name for p in lib.iterdir()} == {RELEASE}, "mixed installed releases")
    root = lib / RELEASE
    hashes = manifest(release / "module-sha256.txt", r"([0-9a-f]{64})  (lib/modules/[^\s]+\.ko)")
    files = sorted(root.rglob("*.ko"))
    require(len(files) == 1175 and set(hashes) == {str(p.relative_to(installed)) for p in files},
            "wrong installed module inventory")
    abi = set()
    for p in files:
        name = str(p.relative_to(installed))
        require(not p.is_symlink() and sha(p) == hashes[name], "module digest mismatch: " + name)
        with p.open("rb") as f:
            elf = f.read(20)
        require(elf[:6] == b"\x7fELF\x02\x01" and int.from_bytes(elf[18:20], "little") == 183,
                "not ARM64 ELF: " + name)
        magic = subprocess.check_output(["modinfo", "-F", "vermagic", str(p)], text=True).strip()
        require(magic.split()[:1] == [RELEASE] and "aarch64" in magic.split(), "wrong module ABI: " + name)
        abi.add(magic)
    require(len(abi) == 1, "mixed module vermagic")
    deps = {}
    for line in (root / "modules.dep").read_text().splitlines():
        name, sep, rhs = line.partition(":")
        require(sep and name not in deps, "bad modules.dep line")
        deps[name] = rhs.split()
    require(set(deps) == {str(p.relative_to(root)) for p in files}, "wrong modules.dep inventory")
    require(all(d in deps for values in deps.values() for d in values), "unresolved dependency")
    require(PREPOWER in deps and not deps[PREPOWER], "changed PCI early module dependency")
    cfg = (release / "kernel.config").read_text()
    for symbol in ("I2C_QCOM_GENI", "QCOM_GPI_DMA", "PHY_NXP_PTN3222", "PHY_SNPS_EUSB2"):
        require("CONFIG_" + symbol + "=y" in cfg.splitlines(), "missing built-in transport: " + symbol)
    require("CONFIG_USB_GADGET_VBUS_DRAW=2" in cfg.splitlines(), "changed power declaration")
    acm = load("acm", "stage-oneli-usb-acm.py")
    order = acm.closure(cfg, root)
    require([Path(p).name for p in order] == ["libcomposite.ko", "u_serial.ko", "usb_f_acm.ko"],
            "unexpected gadget dependency order")
    return release, installed, hashes, order, sorted(abi)[0]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("producer", "busybox-deb", "work", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--tested-sha", required=True)
    a = p.parse_args()
    require(re.fullmatch(r"[0-9a-f]{40}", a.tested_sha), "bad tested SHA")
    a.work.mkdir(parents=True, exist_ok=False)
    release, installed, hashes, order, abi = inspect(a.producer, a.work)
    require(sha(a.busybox_deb) == BUSYBOX_DEB_SHA, "wrong static BusyBox package")
    bbroot = a.work / "busybox"
    subprocess.run(["dpkg-deb", "-x", str(a.busybox_deb), str(bbroot)], check=True)
    bb = bbroot / "usr/bin/busybox"
    native = load("native", "build-native-diag.py")
    native.assert_elf_static_arm64(bb.read_bytes())
    # Actual ARM64 binary under qemu-user, not host BusyBox.
    applets = subprocess.check_output(["qemu-aarch64", str(bb), "--list"], text=True).splitlines()
    required = {"sh", "cat", "uname", "tr", "mount", "mkdir", "ln", "insmod",
                "sleep", "timeout", "stty", "poweroff"}
    require(required.issubset(applets), "candidate BusyBox missing applets")
    (a.work / "busybox-applets.txt").write_text("\n".join(applets) + "\n")
    import time
    start = time.monotonic()
    proc = subprocess.run(["qemu-aarch64", str(bb), "timeout", "-k", "2", "1",
                           "/bin/sleep", "10"], capture_output=True, timeout=8)
    elapsed = time.monotonic() - start
    (a.work / "busybox-timeout.txt").write_text(
        f"exit={proc.returncode} elapsed={elapsed:.3f}\n{proc.stderr.decode(errors='replace')}")
    require(proc.returncode != 0 and 0.75 <= elapsed < 7, "ARM64 BusyBox timeout test failed")
    meta = dict(kernel_commit=KERNEL, kernel_release=RELEASE,
                producer_run=RUN, producer_artifact=ARTIFACT,
                producer_zip_sha256=ZIP_SHA, producer_zip_bytes=ZIP_SIZE,
                producer_workflow=WORKFLOW, verified_module_count=len(hashes),
                image_sha256=CHECKS["Image"], config_sha256=CHECKS["kernel.config"],
                dtb_sha256=CHECKS["sm8475-motorola-oneli.dtb"],
                modules_archive_sha256=CHECKS["radio-modules.tar.zst"],
                module_manifest_sha256=sha(release / "module-sha256.txt"),
                vermagic=abi, early_module_order=[PREPOWER], early_deps={PREPOWER: []},
                tested_userspace_sha=a.tested_sha, hardware_tested=False)
    # The existing radio builder is reused only after the new, separate
    # producer verifier passed. Historical verifier and identities unchanged.
    base = load("radio_base", "package-radio-development.py")
    base.RELEASE, base.KERNEL = RELEASE, KERNEL
    base.verify = lambda *_: dict(meta)
    resident = a.work / "resident"
    base.build(release, installed, bb, resident)
    acm = load("acm", "stage-oneli-usb-acm.py")
    acm.stage(SimpleNamespace(base=resident / "radio-early.cpio", config=release / "kernel.config",
                              installed=installed, module_sha256=release / "module-sha256.txt",
                              release=RELEASE, output=a.output))
    raw = a.output / "radio-usb-acm.cpio"
    gz = a.output / "radio-usb-acm.cpio.gz"
    data, entries = native.verify_payload(raw, gz)
    prefix = "lib/modules/" + RELEASE + "/"
    names = [prefix + n for n in [PREPOWER, *order]]
    require({n for n in data if n.endswith(".ko")} == set(names), "wrong embedded module inventory")
    for name in names:
        require(data[name][1] == (installed / name).read_bytes(), "embedded module mismatch: " + name)
    require(data["bin/busybox"][1] == bb.read_bytes(), "wrong embedded BusyBox")
    require(data["etc/oneli-acm.modules"][1].decode().splitlines() == order, "wrong load list")
    require(data["etc/oneli-acm.release"][1] == (RELEASE + "\n").encode(), "wrong embedded release")
    old, _ = native.validate_archive(resident / "radio-early.cpio")
    require(data["init"][1] == old["init"][1].replace(acm.ANCHOR, acm.HOOK), "changed resident init")
    stage_meta = json.loads((a.output / "usb-acm-inputs.json").read_text())
    stage_meta.update(meta, busybox_package_sha256=BUSYBOX_DEB_SHA,
                      busybox_sha256=sha(bb), init_sha256=hashlib.sha256(data["init"][1]).hexdigest(),
                      module_order=order, embedded_module_sha256={n: hashes[n] for n in names},
                      cpio_bytes=raw.stat().st_size, gzip_bytes=gz.stat().st_size,
                      descriptor_contract={"bDeviceClass": "0xef", "bDeviceSubClass": "0x02",
                                           "bDeviceProtocol": "0x01", "max_speed": "high-speed",
                                           "bmAttributes": "0x80", "MaxPower_mA": 2,
                                           "physical_power_verified": False},
                      usb_identity="explicit private packaging only; no default", shell_enabled=False)
    (a.output / "usb-acm-inputs.json").write_text(json.dumps(stage_meta, indent=2, sort_keys=True) + "\n")
    print("RAZR_USB2_MATCHING_ARCHIVE_PASS")


if __name__ == "__main__":
    main()
