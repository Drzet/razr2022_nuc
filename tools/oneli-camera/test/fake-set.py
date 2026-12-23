#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Test only: stand-in modules, but real settings, device trees and archive tools.
  fake-set.py desktop SHELL_DIR PARTS_DIR INIT LINUX_DIR PACK_V4   a complete installed set
  fake-set.py camera SHELL_DIR PARTS_DIR      what the kernel part of build-lynx.sh leaves
PARTS_DIR holds desktop.config, desktop.dtb, camera.config, camera.dtb"""
import gzip, hashlib, io, os, subprocess, sys, tarfile
from pathlib import Path
kind, out, parts = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3])
cam = kind == "camera"
rel = "7.3.0-rc6-dpdiag-iris3-cover2-%sg6ae444199945-dirty" % ("camera3-" if cam else "")
def ko(n, tag=b""):
    return b"\x7fELF" + bytes(14) + b"\xb7\0" + n.encode() + b"\0vermagic=" + rel.encode() + b" SMP\0alias=of:N*T*C" + tag + b"\0"
K = "kernel/drivers/"
mods = {K + "media/platform/qcom/iris/qcom-iris.ko": ko("iris", b"qcom,sm8450-iris"), K + "clk/qcom/videocc-sm8450.ko": ko("vcc", b"qcom,sm8475-videocc")}
for n in ["ufs_qcom", "panel-oneli-cover", "qcom-camss", "i2c-qcom-cci", "camcc-sm8450"] + (["hi1336", "ov32c4c", "ov50a", "dw9719", "ak7375", "wl2864c-regulator", "v4l2-cci"] if cam else []):
    mods[K + "x/%s.ko" % n] = ko(n)
if os.environ.get("DROP"):
    del mods[K + "x/%s.ko" % os.environ["DROP"]]
stamp = hashlib.md5("".join("%s  ./%s\n" % (hashlib.md5(v).hexdigest(), k) for k, v in sorted(mods.items())).encode()).hexdigest()
kid = ("ab" if cam else "cd") * 20
kernel = b"MZ" + bytes(54) + b"ARMd" + b"Linux version " + rel.encode() + b" (x) #1\0" + bytes.fromhex(kid) + b"IKCFG_ST" + gzip.compress((parts / (kind + ".config")).read_bytes()) + bytes(8) + (parts / (kind + ".dtb")).read_bytes() + bytes(64)
out.mkdir(parents=True, exist_ok=True)
(out / "Image").write_bytes(kernel)
R = "lib/modules/" + rel
mods_dep = "".join(k + ":\n" for k in mods).encode()
for k, v in [*mods.items(), ("modules.dep", mods_dep)]:
    f = out / "modroot" / R / k; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(v)
with tarfile.open(out / ("modules-%s.tar" % rel), "w") as z:
    z.add(out / "modroot/lib", "lib")
for f in ("modules-%s.id" % rel, "oneli-modules.md5"):
    (out / f).write_text(stamp + "\n")
FLAT = ("libcomposite", "u_serial", "usb_f_acm", "u_ether", "usb_f_ncm", "onelifb")
for n in FLAT:
    (out / (n + ".ko")).write_bytes(ko(n))
boot = [K + "x/%s.ko" % n for n in ("ufs_qcom", "panel-oneli-cover")]
if os.environ.get("EXTRA_BOOT"):
    boot.append(K + "x/%s.ko" % os.environ["EXTRA_BOOT"])
lst = ["dir /%s%s 0755 0 0" % (R, d) for d in ("", "/kernel", "/kernel/drivers", "/kernel/drivers/x")] + ["file /%s/%s %s/modroot/%s/%s 0644 0 0" % (R, f, out, R, f) for f in ["modules.dep", *boot]]
(out / "bootmods.list").write_text("\n".join(lst) + "\n")
if cam:
    ko_dir = out.parent / "linux-ncm/out"; ko_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["gcc", "-nostdlib", "-static", "-Wl,--build-id=0x" + kid, "-xc", "-", "-o", str(ko_dir / "vmlinux")], input=b"void _start(void){}", check=True)
    print("kernel release " + rel); print("modules build id " + stamp); sys.exit()
init, linux, pack = Path(sys.argv[4]).read_bytes(), sys.argv[5], sys.argv[6]
m = {"__file__": __file__}
exec(compile((Path(__file__).resolve().parents[1] / "make-image").read_text().rsplit("\nmain(sys.argv", 1)[0], "make-image", "exec"), m)
d = lambda n: (n, 0o040755, 0, 0, (0, 0), b"")
f = lambda n, b, mode=0o100755: (n, mode, 0, 0, (0, 0), b)
items = [d("bin"), d("dev"), ("dev/console", 0o020600, 0, 0, (5, 1), b""), ("dev/null", 0o020666, 0, 0, (1, 3), b""), d("etc"), d("lib"), d("lib/modules"),
         f("init", init), f("bin/busybox", b"BusyBox v1.36.1 (2026-12-15 20:01:02 GMT)"), ("bin/sh", 0o120777, 0, 0, (0, 0), b"busybox")]
items += [f("lib/modules/%s.ko" % n, ko(n), 0o100644) for n in FLAT] + [f("lib/libc.so.6", b"the C library of cat5"), f("bin/dp-up", b"dp-up"), f("etc/oneli-modules.md5", (stamp + "\n").encode(), 0o100644)]
for l in lst:
    x = l.split(); items.append(d(x[1][1:]) if x[0] == "dir" else f(x[1][1:], Path(x[2]).read_bytes(), 0o100644))
items += [d("lib/firmware"), d("lib/firmware/qca"), d("lib/firmware/qcom"), f("lib/firmware/qcom/gmu_gen70000.bin", b"gmu", 0o100644), f("lib/firmware/qca/hpbtfw21.tlv", b"bt", 0o100644), f("lib/firmware/qca/hpnv21g.bin", b"nv", 0o100644),
          ("lib/firmware/gmu_gen70000.bin", 0o120777, 0, 0, (0, 0), b"qcom/gmu_gen70000.bin")]
m["write"](items, linux, out / "ramdisk.cpio")
subprocess.run(["lz4", "-l", "-9", "-f", "-q", str(out / "ramdisk.cpio"), str(out / "ramdisk.lz4")], check=True)
subprocess.run([sys.executable, pack, str(out / "Image"), str(out / "ramdisk.lz4"), str(out / "x.img")], check=True, stdout=subprocess.DEVNULL)
h = hashlib.sha256((out / "x.img").read_bytes()).hexdigest(); os.rename(out / "x.img", out / ("oneli-shell-%s.img" % h[:8]))
for x in ["Image", "bootmods.list", "oneli-modules.md5", "ramdisk.cpio", "ramdisk.lz4", *(n + ".ko" for n in FLAT)]:
    (out / x).unlink()
subprocess.run(["rm", "-r", str(out / "modroot")], check=True)
