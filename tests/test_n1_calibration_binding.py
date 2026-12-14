"""Exercise the closed calibration binding on nonbootable synthetic inputs only.
Run with PYTHONPATH=scripts and the pinned AOSP directory as sole argument.
"""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

import package_oneli_n1_calibration as c
n = c.n1
v, rd, r = n.v, n.rd, n.r43
REL = "SYNTHETIC-NOT-A-KERNEL"
HEAD = (0, 12288, 10)
DT = b"synthetic-not-a-dtb"
OFF = 256
AOSP = Path(sys.argv[1]).resolve()


def pin(data):
    return len(data), hashlib.sha256(data).hexdigest()


def pad(data, align=4096):
    return data + bytes(-len(data) % align)


def elf(length, extra):
    # ELF structural fixture only: no functional executable instructions.
    head = struct.pack("<16sHHIQQQI6H", b"\x7fELF\x02\x01\x01", 2, 183, 1,
                       0x10078, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    return (head + struct.pack("<II6Q", 1, 5, 0, 65536, 0, length, length, 4096)
            + bytes(4) + extra).ljust(length, b"\0")


def ent(name, data=b"", mode=0o100644, ino=1):
    name = name.encode() + b"\0"
    fields = (ino, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name), 0)
    return pad(b"070701" + b"".join(b"%08X" % x for x in fields) + name, 4) + pad(data, 4)


def boot(kernel, ram, signature=b""):
    h = bytearray(4096)
    struct.pack_into("<8sIIII16xI", h, 0, b"ANDROID!", len(kernel), len(ram), 123, 1584, 4)
    h[44:48] = b"test"
    struct.pack_into("<I", h, 1580, len(signature))
    return bytes(h) + pad(kernel) + pad(ram) + pad(signature)


def vendor():
    ram = rd.compress(ent("lib", mode=0o40755) + ent("TRAILER!!!", mode=0))
    dt = b"\xd0\x0d\xfe\xed" + (40).to_bytes(4, "big") + bytes(32)
    table = struct.pack("<III32s16I", len(ram), 0, 1, b"fixture", *([0] * 16))
    cfg = b"fixture=1\n"
    h = bytearray(4096)
    h[:8] = b"VNDRBOOT"
    struct.pack_into("<II", h, 8, 4, 4096)
    struct.pack_into("<I", h, 24, len(ram))
    struct.pack_into("<II", h, 2096, 2128, len(dt))
    struct.pack_into("<IIII", h, 2112, 108, 1, 108, len(cfg))
    return bytes(h) + pad(ram) + pad(dt) + pad(table) + pad(cfg)


def fixture_zip(path, kernel):
    source = f"project={n.PROJECT}\nkernel={n.KERNEL}\ncoordinator={n.COORDINATOR}\n".encode()
    files = {name: b"synthetic\n" for name in ("Module.symvers", "System.map", "kernel.config",
             "modules.builtin", "modules.builtin.modinfo", "modules.order", "modules.tar.zst")}
    files.update({"Image": kernel, "sm8475-motorola-oneli.dtb": DT,
                  "kernel.release": (REL + "\n").encode(), "source-identity.txt": source})
    manifest = "".join(f"{pin(data)[1]}  ./{name}\n" for name, data in sorted(files.items())).encode()
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr("release/" + name, data)
        z.writestr("release/SHA256SUMS", manifest)
        z.writestr("evidence/kernel-sha.txt", n.KERNEL + "\n")
        z.writestr("evidence/project-sha.txt", n.PROJECT + "\n")
        for i in range(66):
            z.writestr(f"evidence/fixture-{i}", b"synthetic")
    return pin(path.read_bytes()), pin(manifest)[1]


def main():
    actual = dict(c.CONTROLS)
    assert actual == {
        "41": ((712632, "c61c6be2d6f735d061c9732bf107f9472f06e128ba08896d7b2a5c6c312849f2"), b"N1_CALIBRATION_41_SECONDS"),
        "379": ((712640, "f01646feb1d0301982fb0d9c6006f5f22f1b4a35d4b543574b416f71a5844c12"), b"N1_CALIBRATION_379_SECONDS"),
    }
    diagnostic_hash = v.sha(Path(n.__file__).read_bytes())
    assert diagnostic_hash == "2c00cd5a4982b92e6cce772cbd80dae67257b1864bcb63c31288b28394a30785"
    historical = (n.INIT, n.IMAGE, dict(n.PRIVATE), dict(v.PINS), r.IMAGE, r.INIT)
    rejects = 0
    with tempfile.TemporaryDirectory(prefix="synthetic-n1-calibration-") as td:
        root = Path(td)
        k = bytearray(8201)
        struct.pack_into("<QQQ", k, 8, *HEAD)
        k[56:60] = b"ARM\x64"
        release = b"Linux version " + REL.encode() + b" fixture"
        k[64:64+len(release)] = release
        k[OFF:OFF+len(DT)] = DT
        kernel = bytes(k)
        common = REL.encode() + b"\0oneli_fdt_status\0oneli_fdt_reason\0"
        # Different sizes; deliberately fake ELF bodies with no runnable code.
        diagnostic = elf(512, common)
        controls = {key: elf(528 + 8*i, common + marker + b"\0")
                    for i, (key, (_, marker)) in enumerate(actual.items())}
        synthetic = {key: (pin(data), actual[key][1]) for key, data in controls.items()}
        old = elf(127, b"old")
        t = (b"Linux version " + v.RELEASE.encode() + b" fixture").ljust(8193, b"\0")
        def rows(ino):
            return [ent("etc", mode=0o40755, ino=ino)] + [ent(f"etc/f{i}", bytes([i])*(i+1), ino=ino+1+i) for i in range(18)]
        a, b = rows(2), rows(100)
        trailer = ent("TRAILER!!!", mode=0)
        stockraw = b"".join(a[:7])+ent("init", old, 0o100755)+b"".join(a[7:])+trailer
        template = pad(ent(".", mode=0o40755)+b"".join(b[:7])+ent("init", old, 0o100755)+b"".join(b[7:])+trailer, 512)
        tr = rd.compress(template)
        originals = {v.STOCK: boot(b"not a kernel", rd.compress(stockraw), b"S"*4096),
                     v.VENDOR: vendor(), v.TEST5: boot(t, tr), "dtbo.img": b"not an overlay"}
        for name, data in originals.items():
            (root/name).write_bytes(data)
        archive = root/"stock.zip"
        archive.write_bytes(b"synthetic stock archive identity only")
        producer = root/"producer.zip"
        zp, mp = fixture_zip(producer, kernel)
        init = root/"init"
        private = {name: pin(data) for name, data in originals.items()}
        pins = {name: private[name][1] for name in (v.STOCK, v.VENDOR, v.TEST5)}
        for folder in ("a", "b", "reject", "cross", "public"):
            (root/folder).mkdir(mode=0o700)
        (root/"public").chmod(0o755)

        def run(command, key, parent="a", reader=AOSP, name=None):
            return c.process(command, key, root, archive, producer, init, reader,
                             root/parent/(name or "n1-calibration-"+key))

        def reject(label, why, key="41", parent="reject", reader=AOSP, name=None):
            nonlocal rejects
            target = root/parent/(name or "n1-calibration-"+key)
            try:
                run("pack", key, parent, reader, name)
            except (ValueError, OSError) as exc:
                assert why in str(exc), (label, str(exc))
                assert not target.exists(), label
                rejects += 1
                print("PASS reject", label)
            else:
                raise AssertionError(label)

        def reject_verify(label, why, key, parent="a"):
            nonlocal rejects
            try:
                run("verify", key, parent)
            except (ValueError, OSError) as exc:
                assert why in str(exc), (label, str(exc))
                rejects += 1
                print("PASS reject", label)
            else:
                raise AssertionError(label)

        with patch.multiple(n, RELEASE=REL, PRODUCER=zp, MANIFEST=mp, IMAGE=pin(kernel), IMAGE_HEADER=HEAD,
                            DTB=pin(DT), DTB_OFFSET=OFF, INIT=pin(diagnostic), PRIVATE=private,
                            STOCK_ARCHIVE=pin(archive.read_bytes())), patch.object(n.N1, "release", REL), \
             patch.object(c, "CONTROLS", synthetic), patch.multiple(v, PINS=pins, IMAGE=pin(t)[1]), \
             patch.multiple(r, TEST5_SIZE=len(t), TEST5_RAMDISK=len(tr), TEST5_OFFSET=4096+len(pad(t)),
                            TEST5_INIT=pin(old)[1], TEST5_MEMBERS=21, TEST5_METADATA=19):
            init.write_bytes(diagnostic)
            d = n.process("pack", root, archive, producer, init, AOSP, root/"diagnostic")
            assert d == n.process("verify", root, archive, producer, init, AOSP, root/"diagnostic")
            assert d["accepted_inputs"]["consumer"] == "accepted-local-debian-arm64"
            assert "calibration_seconds" not in d["accepted_inputs"]
            saved_d = (root/"diagnostic"/v.OUTPUT).read_bytes()
            saved_dm = (root/"diagnostic"/"manifest.json").read_bytes()
            print("PASS unchanged diagnostic pack and saved verify")
            results = {}
            for key, data in controls.items():
                init.write_bytes(data)
                result = run("pack", key)
                assert result == run("verify", key) == run("pack", key, "b")
                identity = result["accepted_inputs"]
                assert identity["calibration_seconds"] == int(key) and identity["calibration_marker"] == actual[key][1].decode()
                assert identity["init_sha256"] == pin(data)[1] and identity["init_bytes"] == len(data)
                assert identity["consumer"] == "accepted-local-debian-arm64-calibration-"+key
                assert identity["diagnostic_wrapper_sha256"] == diagnostic_hash
                assert result["independent_unpack"] == "pass" and not result["runtime_validated"]
                assert str(root) not in json.dumps(result)
                out = root/"a"/("n1-calibration-"+key)
                image = (out/v.OUTPUT).read_bytes()
                assert pin(image) == (result["bytes"], result["sha256"])
                assert image == (root/"b"/out.name/v.OUTPUT).read_bytes()
                assert (out.stat().st_mode & 0o777) == 0o700
                assert all((p.stat().st_mode & 0o077) == 0 for p in out.iterdir())
                report, actual_kernel, ramdisk, raw = v.split(image)
                assert actual_kernel == kernel and raw == rd.replace(template, data)
                assert json.loads((out/"manifest.json").read_text())["accepted_inputs"] == identity
                results[key] = result
                print("PASS control", key, "pack, repeat, verify, independent unpack", len(image), pin(image)[1])
            assert len({d["sha256"], *(x["sha256"] for x in results.values())}) == 3
            for key, data in controls.items():
                other = "379" if key == "41" else "41"
                init.write_bytes(controls[other]); reject("swapped control "+key, "file type/size", key)
                init.write_bytes(diagnostic); reject("diagnostic as control "+key, "file type/size", key)
                init.write_bytes(data+b"x"); reject("wrong size "+key, "file type/size", key)
                init.write_bytes(data[:-1]+b"x"); reject("wrong digest "+key, "digest", key)
                marker, alt = actual[key][1], actual[other][1]
                for label, payload, why in [
                    ("swapped marker", elf(len(data), common+alt+b"\0"), "calibration marker"),
                    ("mixed markers", elf(len(data), common+marker+b"\0"+alt+b"\0"), "calibration marker"),
                    ("duplicate marker", elf(len(data), common+marker+b"\0"+marker+b"\0"), "calibration marker"),
                    ("no terminated marker", elf(len(data), common+marker+b"x"), "calibration marker"),
                    ("emulator marker", elf(len(data), common+marker+b"\0N1Q FIXTURE\0"), "markers/release"),
                    ("missing release", elf(len(data), b"oneli_fdt_status\0oneli_fdt_reason\0"+marker+b"\0"), "markers/release"),
                    ("invalid ELF", b"X"+data[1:], "ELF64"),
                ]:
                    init.write_bytes(payload)
                    # Deliberately repin synthetic fixture only, exercise secondary marker/ELF check.
                    with patch.object(c, "CONTROLS", dict(synthetic, **{key: (pin(payload), marker)})):
                        reject(label+" "+key, why, key)
                init.write_bytes(data)
                try:
                    n.process("pack", root, archive, producer, init, AOSP, root/"reject-diagnostic")
                except ValueError as exc:
                    assert "file type/size" in str(exc) and not (root/"reject-diagnostic").exists()
                    rejects += 1; print("PASS reject calibration as diagnostic", key)
                else:
                    raise AssertionError("control accepted as diagnostic")
            init.write_bytes(controls["41"])
            for path,label in [(root/name,name) for name in originals]+[(archive,"stock archive"),(producer,"producer ZIP")]:
                before = path.read_bytes(); path.write_bytes(bytes([before[0]^1])+before[1:])
                reject("wrong "+label, "digest"); path.write_bytes(before)
            alias = root/"alias"; init.rename(alias); init.symlink_to(alias.name)
            reject("init symlink", "file type/size"); init.unlink(); alias.rename(init)
            reject("invalid selector", "unknown calibration selector", "42")
            reject("mismatched directory", "output name mismatch", name="n1-calibration-379")
            reject("public parent", "output parent must be private", parent="public")
            badreader = root/"bad-reader"; badreader.mkdir(); (badreader/"unpack_bootimg.py").write_text("raise RuntimeError")
            reject("wrong AOSP reader", "unpacker identity", reader=badreader)
            try:
                run("pack", "41")
            except ValueError as exc:
                assert "fresh" in str(exc); rejects += 1; print("PASS reject existing output")
            else:
                raise AssertionError("existing output")
            # Rename/copy the other control's saved pair to the correct-looking directory.
            cross = root/"cross"/"n1-calibration-41"; cross.mkdir(mode=0o700)
            otherdir = root/"a"/"n1-calibration-379"
            for p in otherdir.iterdir():
                (cross/p.name).write_bytes(p.read_bytes())
            reject_verify("cross-control saved output", "kernel or newc content changed", "41", "cross")
            out = root/"a"/"n1-calibration-41"
            mf = out/"manifest.json"; before = mf.read_bytes(); mf.write_bytes((otherdir/"manifest.json").read_bytes())
            reject_verify("cross-control manifest", "saved manifest", "41"); mf.write_bytes(before)
            image = out/v.OUTPUT; before = image.read_bytes(); image.write_bytes(before+bytes(4096))
            reject_verify("saved trailing page", "trailer", "41"); image.write_bytes(before)
            assert run("verify", "41") == results["41"]
            assert (root/"diagnostic"/v.OUTPUT).read_bytes() == saved_d
            assert (root/"diagnostic"/"manifest.json").read_bytes() == saved_dm
            assert all((root/name).read_bytes() == data for name, data in originals.items())
        cmd = [sys.executable, str(Path(c.__file__)), "pack", "--inputs", str(root), "--stock-archive", str(archive),
               "--producer", str(producer), "--init", str(init), "--aosp", str(AOSP), "--out", str(root/"reject"/"n1-calibration-41")]
        for label, args, code in [("missing selector", [], 2), ("arbitrary selector", ["--control", "42"], 2),
                                  ("hash override", ["--control", "41", "--init-sha256", "override"], 2),
                                  ("delay override", ["--control", "41", "--delay", "42"], 2),
                                  ("marker override", ["--control", "41", "--marker", "fake"], 2),
                                  ("fixture under production pins", ["--control", "41"], 1)]:
            p = subprocess.run(cmd+args, capture_output=True, text=True)
            assert p.returncode == code and not p.stdout and str(root) not in p.stderr
            assert not (root/"reject"/"n1-calibration-41").exists()
            rejects += 1; print("PASS reject CLI", label)
    assert historical == (n.INIT, n.IMAGE, n.PRIVATE, v.PINS, r.IMAGE, r.INIT)
    assert actual == dict(c.CONTROLS) and v.sha(Path(n.__file__).read_bytes()) == diagnostic_hash
    print(f"PASS {rejects} rejection controls; fixture cleanup; diagnostic and historical pins unchanged")


if __name__ == "__main__":
    main()
