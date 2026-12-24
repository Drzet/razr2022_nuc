#!/usr/bin/env -S python3 -I
# SPDX-License-Identifier: GPL-2.0-only
"""camset against a small synthetic set: the good set passes, and every kind
of mismatch is refused. No kernel build needed. Needs lz4."""
import hashlib

import io
import json
import os
import struct
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "../camset")
sys.dont_write_bytecode = True
REL = "7.3.0-rc6-dpdiag-camera2-gtest-dirty"
ID = "ab" * 20
FW = {"lib/firmware/qcom/gmu_gen70000.bin": b"gmu", "lib/firmware/qca/hpbtfw21.tlv": b"bt", "lib/firmware/qca/hpnv21g.bin": b"nv"}
CAM = ["qcom-camss", "i2c-qcom-cci", "camcc-sm8450", "hi1336", "ov32c4c", "ov50a", "dw9719", "ak7375", "wl2864c-regulator"]
sha = lambda b: hashlib.sha256(b).hexdigest()

def cpio(files):
    o = b""
    for n, d in [*files.items(), ("TRAILER!!!", b"")]:
        f = [1, 0o100755 if d else 0, 0, 0, 1, 0, len(d), 0, 0, 0, 0, len(n) + 1, 0]
        o += b"070701" + b"".join(b"%08X" % v for v in f) + n.encode() + b"\0"
        o += bytes(-len(o) % 4) + d
        o += bytes(-len(o) % 4)
    return o

def image(kernel, files):
    rd = subprocess.run(["lz4", "-l", "-9", "-c"], input=cpio(files), stdout=subprocess.PIPE, check=True).stdout
    h = bytearray(4096)
    h[:8] = b"ANDROID!"
    struct.pack_into("<2I", h, 8, len(kernel), len(rd))
    struct.pack_into("<I", h, 40, 4)
    pad = lambda b: b + bytes(-len(b) % 4096)
    return bytes(h) + pad(kernel) + pad(rd)

def build(d, rel=REL, mods=None, rd_mods=None, stamp=None, fw=FW, kid=ID, tar_rel=None, extra=None):
    mk = lambda n: b"\x7fELF" + n.encode() + b"\0vermagic=" + rel.encode() + b" SMP\0"
    mods = mods or {f"kernel/x/{n}.ko": mk(n) for n in CAM + ["ufs_qcom"]}
    st = stamp or hashlib.md5("".join(f"{hashlib.md5(v).hexdigest()}  ./{k}\n" for k, v in sorted(mods.items())).encode()).hexdigest()
    kernel = b"MZ" + b"Linux version " + rel.encode() + b" (x) #1\0" + bytes.fromhex(kid) + bytes(99)
    rd = {"init": b"init", "etc/oneli-modules.md5": st.encode() + b"\n", **fw}
    for n in rd_mods or ["kernel/x/ufs_qcom.ko"]:
        rd[f"lib/modules/{rel}/{n}"] = mods[n]
    rd.update(extra or {})
    img = image(kernel, rd)
    name = f"oneli-shell-{sha(img)[:8]}.img"
    open(os.path.join(d, name), "wb").write(img)
    t = io.BytesIO()
    with tarfile.open(fileobj=t, mode="w") as z:
        for n, v in mods.items():
            i = tarfile.TarInfo(f"lib/modules/{tar_rel or rel}/{n}")
            i.size = len(v)
            z.addfile(i, io.BytesIO(v))
    open(os.path.join(d, f"modules-{rel}.tar"), "wb").write(t.getvalue())
    s = {"image": name, "image_sha256": sha(img), "modules": f"modules-{rel}.tar", "modules_sha256": sha(t.getvalue()), "release": rel,
         "stamp": st, "kernel_sha256": sha(kernel), "build_id": ID, "init_sha256": sha(b"init"), "bootable": True, "firmware": {}}
    p = os.path.join(d, f"camera-set-{sha(img)[:8]}.json")
    json.dump(s, open(p, "w"))
    return p, os.path.join(d, name), sha(img), os.path.join(d, s["modules"])

bad = 0

def run(what, want, *args):
    global bad
    r = subprocess.run([TOOL, *args], capture_output=True, text=True)
    last = (r.stderr.strip() or r.stdout.strip()).split("\n")[-1]
    ok = (r.returncode == 0) == (want is None) and (want is None or want in last)
    bad |= not ok
    print("ok   " if ok else "WRONG", what + ":", last[:120])

def case(what, want, **k):
    with tempfile.TemporaryDirectory() as d:
        run(what, want, "check", build(d, **k)[0])

case("good set", None)
case("other build's image, same release", "module stamp", stamp="0" * 32)
case("kernel from another build", "kernel build ID", kid="cd" * 20)
case("archive of another release", "same release", tar_rel="7.3.0-rc6-dpdiag-g1")
case("boot module not from the archive", "boot modules", extra={f"lib/modules/{REL}/kernel/x/ufs_qcom.ko": b"other"})
case("camera module in the ramdisk", "no camera module in the ramdisk", rd_mods=["kernel/x/hi1336.ko"])
with tempfile.TemporaryDirectory() as d:
    p, img, h, tar = build(d)
    with open(tar, "r+b") as f:
        f.seek(600)
        f.write(b"!")
    run("damaged archive", "SHA-256", "check", p)
with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as o:
    p, img, h, tar = build(d)
    old = "7.3.0-rc6-dpdiag-ginstalled"
    _, bi, bh, _ = build(o, rel=old)
    run("boot command", None, "boot", p, "--baseline", bi, bh)
    run("boot without the installed image", "needs --baseline", "boot", p)
    open(os.path.join(o, "i"), "wb").write(b"init")
    open(os.path.join(o, "j"), "wb").write(b"other")
    run("compiled init is the installed one", None, "init", os.path.join(o, "i"), bi, bh)
    run("compiled init differs", "compiled init identical", "init", os.path.join(o, "j"), bi, bh)
    _, xi, xh, _ = build(o, rel=old, extra={"init": b"other"})
    run("init differs from the installed image", "init identical", "check", p, "--baseline", xi, xh)
    run("boot with a different init", "init identical", "boot", p, "--baseline", xi, xh)
    run("wrong installed image", "SHA-256", "check", p, "--baseline", bi, "0" * 64)
    _, bi, bh, _ = build(o, rel=old, fw={**FW, "lib/firmware/qca/hpnv21g.bin": b"older"})
    run("firmware differs from the installed image", "identical", "check", p, "--baseline", bi, bh)
    _, bi, bh, _ = build(o)
    run("same release as the installed kernel", "differs from the installed", "check", p, "--baseline", bi, bh)
with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as o:
    # The desktop of 23 December: another release, more modules, same init and
    # firmware. "ssh" is a stand-in whose boot_a is a file larger than the image.
    p, img, h, tar = build(d)
    iris = "7.3.0-rc6-dpdiag-iris2-gtest-dirty"
    ko = {f"kernel/x/{n}.ko": b"\x7fELF" + n.encode() + b"\0vermagic=" + iris.encode() + b" SMP\0" for n in ("ufs_qcom", "qcom-iris", "videocc-sm8450")}
    _, bi, bh, _ = build(o, rel=iris, mods=ko)
    open(os.path.join(o, "boot_a"), "wb").write(open(bi, "rb").read() + bytes(70000))
    with open(os.path.join(o, "ssh"), "w") as f:
        f.write(f"#!/bin/bash\nc=${{@: -1}}; exec bash -c \"${{c//\\/dev\\/disk\\/by-partlabel/{o}}}\"\n")
    os.chmod(os.path.join(o, "ssh"), 0o755)
    os.environ["PATH"] = o + ":" + os.environ["PATH"]
    run("boot command beside the Iris desktop", None, "boot", p, "--baseline", bi, bh)
    run("Iris image is in boot_a", None, "installed", bi, bh, "root@172.16.42.1")
    run("another image is in boot_a", "boot_a holds this image", "installed", img, h, "root@172.16.42.1")
print("ALL SET CASES AS EXPECTED" if not bad else "FAILED")
sys.exit(bad)
