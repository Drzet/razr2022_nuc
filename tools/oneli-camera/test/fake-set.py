#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Test only: write what a finished build leaves, with stand-in modules but real
settings and device trees.  fake-set.py SHELL_DIR KIND PARTS_DIR INIT
KIND: desktop (the installed set) or camera. PARTS_DIR holds KIND.config, KIND.dtb"""
import gzip, hashlib, importlib.util, io, os, subprocess, sys, tarfile
from pathlib import Path
src = (Path(__file__).parent / "test-camset.py").read_text().split("\nbad = 0")[0]
m = {"__file__": str(Path(__file__).parent / "test-camset.py")}
exec(compile(src, "test-camset.py", "exec"), m)
out, kind, parts, init = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]).read_bytes()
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
kernel = b"MZ" + b"Linux version " + rel.encode() + b" (x) #1\0" + bytes.fromhex(kid) + b"IKCFG_ST" + gzip.compress((parts / (kind + ".config")).read_bytes()) + bytes(8) + (parts / (kind + ".dtb")).read_bytes() + bytes(64)
rd = {"init": init, "bin/dp-up": b"dp-up", "etc/oneli-modules.md5": stamp.encode() + b"\n", **m["FW"]}
for n in ("ufs_qcom", "panel-oneli-cover"):
    rd["lib/modules/%s/%sx/%s.ko" % (rel, K, n)] = mods[K + "x/%s.ko" % n]
if os.environ.get("CHANGE"):
    rd[os.environ["CHANGE"]] = b"changed"
img = m["image"](kernel, rd); h = hashlib.sha256(img).hexdigest()
out.mkdir(parents=True, exist_ok=True); name = "oneli-shell-%s.img" % h[:8]; (out / name).write_bytes(img)
with tarfile.open(out / ("modules-%s.tar" % rel), "w") as z:
    dep = "".join(k + ":\n" for k in mods).encode()
    for k, v in [*mods.items(), ("modules.dep", dep)]:
        i = tarfile.TarInfo("lib/modules/%s/%s" % (rel, k)); i.size = len(v); z.addfile(i, io.BytesIO(v))
for f in ("modules-%s.id" % rel, "oneli-modules.md5"):
    (out / f).write_text(stamp + "\n")
if cam:
    ko_dir = out.parent / "linux-ncm/out"; ko_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["gcc", "-nostdlib", "-static", "-Wl,--build-id=0x" + kid, "-xc", "-", "-o", str(ko_dir / "vmlinux")], input=b"void _start(void){}", check=True)
print("kernel release " + rel); print("modules build id " + stamp); print("DONE: %s" % (out / name))
