"""Test the production binding with scoped synthetic pins, never real inputs.
Run: PYTHONPATH=scripts python3 -B tests/test_n1_identity_binding.py "$AOSP"
"""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

import package_oneli_n1 as n
from test_n1_packaging_method import boot, elf, ent, pad, vendor, sha, AOSP

v, rd, r = n.v, n.rd, n.r43
REL = "SYNTHETIC-NOT-A-KERNEL"
DT = b"synthetic-not-a-dtb"
HEAD = (0, 12288, 10)
OFF = 256
k = bytearray(8201)
struct.pack_into("<QQQ", k, 8, *HEAD)
k[56:60] = b"ARM\x64"  # structural header only; no executable instructions
marker = b"Linux version " + REL.encode() + b" fixture"
k[64:64+len(marker)] = marker
k[OFF:OFF+len(DT)] = DT
K = bytes(k)
I = elf(512, REL.encode() + b"\0oneli_fdt_status\0oneli_fdt_reason\0")
OLD = elf(127, b"old")
T = (b"Linux version " + v.RELEASE.encode() + b" fixture").ljust(8193, b"\0")


def pin(data):
    return len(data), sha(data)


def fixture_zip(path, *, kernel=K, dtb=DT, release=REL, source=None, bad_manifest=False):
    source = source if source is not None else (f"project={n.PROJECT}\nkernel={n.KERNEL}\ncoordinator={n.COORDINATOR}\n").encode()
    files = {name: b"synthetic\n" for name in ("Module.symvers", "System.map", "kernel.config",
                 "modules.builtin", "modules.builtin.modinfo", "modules.order", "modules.tar.zst")}
    files.update({"Image": kernel, "sm8475-motorola-oneli.dtb": dtb,
                  "kernel.release": (release+"\n").encode(), "source-identity.txt": source})
    manifest = "".join(f"{sha(data)}  ./{name}\n" for name, data in sorted(files.items())).encode()
    if bad_manifest:
        manifest = b"0"*64 + manifest[64:]
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items(): z.writestr("release/"+name, data)
        z.writestr("release/SHA256SUMS", manifest)
        z.writestr("evidence/kernel-sha.txt", n.KERNEL+"\n")
        z.writestr("evidence/project-sha.txt", n.PROJECT+"\n")
        for i in range(66): z.writestr(f"evidence/fixture-{i}", b"synthetic")
    return pin(path.read_bytes()), sha(manifest)


def main():
    prior = (n.PRODUCER, n.IMAGE, n.INIT, dict(n.PRIVATE), dict(v.PINS), r.IMAGE, r.INIT)
    with tempfile.TemporaryDirectory(prefix="synthetic-n1-binding-") as td:
        root = Path(td)
        oldrows = [ent("etc", mode=0o40755, ino=2)] + [ent(f"etc/f{i}", bytes([i])*(i+1), ino=i+3) for i in range(18)]
        newrows = [ent("etc", mode=0o40755, ino=100)] + [ent(f"etc/f{i}", bytes([i])*(i+1), ino=101+i) for i in range(18)]
        trailer = ent("TRAILER!!!", mode=0)
        stockraw = b"".join(oldrows[:7])+ent("init", OLD, 0o100755)+b"".join(oldrows[7:])+trailer
        template = pad(ent(".", mode=0o40755)+b"".join(newrows[:7])+ent("init", OLD, 0o100755)+b"".join(newrows[7:])+trailer, 512)
        tr = rd.compress(template)
        originals = {v.STOCK: boot(b"not a kernel", rd.compress(stockraw), b"S"*4096),
                     v.VENDOR: vendor(), v.TEST5: boot(T, tr), "dtbo.img": b"not an overlay"}
        for name,data in originals.items(): (root/name).write_bytes(data)
        stockzip = root/"stock.zip"; stockzip.write_bytes(b"synthetic stock archive identity only")
        init = root/"init"; init.write_bytes(I)
        producer = root/"producer.zip"; zp, mp = fixture_zip(producer)
        private = {name:pin(data) for name,data in originals.items()}
        pins = {name:private[name][1] for name in (v.STOCK,v.VENDOR,v.TEST5)}
        out = root/"out"
        def run(command="pack", dest=out):
            return n.process(command, root, stockzip, producer, init, AOSP, dest)
        def reject(label, why, dest=None):
            target = dest or root/"reject"
            try: run(dest=target)
            except (ValueError, OSError) as exc:
                assert why in str(exc), (label, str(exc))
                assert not target.exists(), label
                print("PASS reject", label)
            else: raise AssertionError(label)
        with patch.multiple(n, RELEASE=REL, PRODUCER=zp, MANIFEST=mp, IMAGE=pin(K), IMAGE_HEADER=HEAD,
                            DTB=pin(DT), DTB_OFFSET=OFF, INIT=pin(I), PRIVATE=private,
                            STOCK_ARCHIVE=pin(stockzip.read_bytes())), patch.object(n.N1,"release",REL), \
             patch.multiple(v,PINS=pins,IMAGE=sha(T)), patch.multiple(r,TEST5_SIZE=len(T),
                            TEST5_RAMDISK=len(tr),TEST5_OFFSET=4096+len(pad(T)),TEST5_INIT=sha(OLD),
                            TEST5_MEMBERS=21,TEST5_METADATA=19):
            result = run(); assert result == run("verify") == run(dest=root/"second")
            assert set(result) == {"status","private_unsigned","runtime_validated","accepted_inputs","bytes","sha256","sections","independent_unpack"}
            assert result["independent_unpack"] == "pass" and not result["runtime_validated"]
            assert result["accepted_inputs"]["init_sha256"] == sha(I)
            data = (out/v.OUTPUT).read_bytes(); assert sha(data)==result["sha256"]
            assert data == (root/"second"/v.OUTPUT).read_bytes()
            report, kernel, ramdisk, raw = v.split(data)
            assert kernel == K and raw == rd.replace(template,I)
            assert result["bytes"] == len(data) and (out.stat().st_mode & 0o777)==0o700
            assert all((p.stat().st_mode & 0o077)==0 for p in out.iterdir())
            assert str(root) not in json.dumps(result)
            print("PASS synthetic binding, deterministic pack, saved verify, independent unpack, sanitized result")
            print("SYNTHETIC",len(data),sha(data))
            for path,label,why in [(root/name,name,name+" digest") for name in originals] + [(stockzip,"stock archive","stock archive digest"),(init,"consumer","accepted Debian init digest"),(producer,"producer","N1 producer ZIP digest")]:
                original=path.read_bytes(); path.write_bytes(bytes([original[0]^1])+original[1:])
                reject(label,why); path.write_bytes(original)
            original=init.read_bytes(); init.write_bytes(original+b"x"); reject("consumer size","file type/size"); init.write_bytes(original)
            alias=root/"alias"; init.rename(alias); init.symlink_to(alias.name)
            reject("consumer symlink","file type/size"); init.unlink(); alias.rename(init)
            original=producer.read_bytes()
            for label,kwargs,why in [("manifest checksum",{"bad_manifest":True},"checksum mismatch"),
                                      ("source identity",{"source":b"wrong"},"source identity"),
                                      ("producer release",{"release":"wrong"},"producer release"),
                                      ("producer DTB",{"dtb":b"wrong"},"producer DTB identity"),
                                      ("Image identity",{"kernel":K+b"x"},"N1 Image identity")]:
                newzp,newmp=fixture_zip(producer,**kwargs)
                with patch.multiple(n,PRODUCER=newzp,MANIFEST=newmp): reject(label,why)
            producer.write_bytes(original)
            with patch.object(n,"MANIFEST","0"*64): reject("manifest pin","manifest identity")
            with patch.object(n,"IMAGE_HEADER",(0,4096,0)): reject("ARM header","Image header")
            with patch.object(n,"DTB_OFFSET",OFF+1): reject("embedded DTB","embedded DTB identity")
            badinit=I.replace(b"oneli_fdt_reason",b"unknown_fdt_word"); init.write_bytes(badinit)
            with patch.object(n,"INIT",pin(badinit)): reject("consumer marker","markers/release")
            init.write_bytes(I)
            orig=originals[v.STOCK]; bad=orig[:1584]+b"X"+orig[1585:]; (root/v.STOCK).write_bytes(bad)
            with patch.object(n,"PRIVATE",dict(private,**{v.STOCK:pin(bad)})), patch.object(v,"PINS",dict(pins,**{v.STOCK:sha(bad)})): reject("stock header padding","stock header padding")
            (root/v.STOCK).write_bytes(orig)
            orig=originals[v.TEST5]; bad=orig[:44]+b"X"+orig[45:]; (root/v.TEST5).write_bytes(bad)
            with patch.object(n,"PRIVATE",dict(private,**{v.TEST5:pin(bad)})), patch.object(v,"PINS",dict(pins,**{v.TEST5:sha(bad)})): reject("template command line","command line")
            (root/v.TEST5).write_bytes(orig)
            with patch.object(r,"TEST5_METADATA",99): reject("historical template gate","metadata")
            try: run()
            except ValueError as exc: assert "fresh" in str(exc); print("PASS reject existing output")
            else: raise AssertionError("existing output")
            m=out/"manifest.json"; original=m.read_bytes(); m.write_bytes(b"{}")
            try: run("verify")
            except ValueError as exc: assert "manifest" in str(exc); print("PASS reject saved manifest tamper")
            else: raise AssertionError("manifest tamper")
            m.write_bytes(original)
            image=out/v.OUTPUT; image.write_bytes(data+b"\0"*4096)
            try: run("verify")
            except ValueError as exc: assert "trailer" in str(exc); print("PASS reject saved image tamper")
            else: raise AssertionError("image tamper")
            image.write_bytes(data)
            assert all((root/name).read_bytes()==original for name,original in originals.items())
            assert not (root/"reject").exists()
        # Production CLI rejects an override before touching any fixture input.
        cmd=[sys.executable,str(Path(n.__file__)),"pack","--inputs",str(root),"--stock-archive",str(stockzip),"--producer",str(producer),"--init",str(init),"--aosp",str(AOSP),"--out",str(root/"cli-out")]
        proc=subprocess.run(cmd+["--image-sha256","override"],capture_output=True,text=True)
        assert proc.returncode==2 and "unrecognized arguments" in proc.stderr and not (root/"cli-out").exists()
        print("PASS reject CLI identity override")
        proc=subprocess.run(cmd,capture_output=True,text=True)
        assert proc.returncode==1 and not proc.stdout and str(root) not in proc.stderr and not (root/"cli-out").exists()
        print("PASS reject fixture under real production pins; sanitized failure")
    assert prior==(n.PRODUCER,n.IMAGE,n.INIT,n.PRIVATE,v.PINS,r.IMAGE,r.INIT)
    print("PASS fixture cleanup; historical pins unchanged")

if __name__ == "__main__": main()
