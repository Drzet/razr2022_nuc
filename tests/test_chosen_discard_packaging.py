"""Two-entry CHOSEN immutable binding controls; nonbootable synthetic fixtures only.

No private stock input, actual init, kernel build, or real phone image.
"""
import hashlib
import json
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch
import warnings
import zipfile

import package_oneli_chosen_discard as b
import package_oneli_chosen_site as old_site
import package_oneli_loader_fixup as old_loader
import package_oneli_status_profile as old_status
from test_n1_packaging_method import AOSP, archive_read, records, elf, ent, boot, pad, vendor

n, v, rd, r = b.n1, b.v, b.rd, b.r43
REL = "SYNTHETIC-CHOSEN-DISCARD-NOT-A-KERNEL"
DT = b"synthetic-only-not-a-dtb"
HEAD = (0, 12288, 10)
OFF = 256


def pin(data):
    return len(data), hashlib.sha256(data).hexdigest()


def archive(path, kernel, *, config=b"synthetic config\n", release=REL,
            source=None, dtb=DT, bad_manifest=False, duplicate=False):
    source = source if source is not None else (
        f"project={b.PROJECT}\nkernel={b.KERNEL}\ncoordinator={b.COORDINATOR}\n").encode()
    files = {name: b"synthetic\n" for name in ("Module.symvers", "System.map",
             "modules.builtin", "modules.builtin.modinfo", "modules.order", "modules.tar.zst")}
    files.update({"Image": kernel, "kernel.config": config, "sm8475-motorola-oneli.dtb": dtb,
                  "kernel.release": (release+"\n").encode(), "source-identity.txt": source})
    mf = "".join(f"{pin(data)[1]}  ./{name}\n" for name,data in sorted(files.items())).encode()
    if bad_manifest:
        mf = b"0"*64+mf[64:]
    with zipfile.ZipFile(path, "w") as z:
        for name,data in files.items():
            z.writestr("release/"+name, data)
        z.writestr("release/SHA256SUMS", mf)
        z.writestr("evidence/kernel-sha.txt", b.KERNEL+"\n")
        z.writestr("evidence/project-sha.txt", b.PROJECT+"\n")
        for i in range(56 if duplicate else 57):
            z.writestr(f"evidence/fixture-{i}", b"synthetic")
        if duplicate:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                z.writestr("release/Image", kernel)
    return pin(path.read_bytes()), pin(mf)[1]


def main():
    actual = dict(b.ENTRIES)
    assert actual == {
        "profile": ((712840,"cd7d0922564ba24524cd1929a0b9cbc9c0d86e05c1358b276ed2d62be54826a7"),b"N1_CHOSEN_DISCARD_PROFILE_V1"),
        "41": ((712832,"3f111ee87b50f994c3aa49587e8dd906761c20d79d54a9a9b5fcbe80c64702e6"),b"N1_CHOSEN_DISCARD_CONTROL_41_SECONDS_V1"),
    }
    assert b.PRODUCER==(84876038,"7cc612fca244a8196e70d719a4c57be4f7da8474e2366dae73a0be7a0f7f5417")
    assert b.MANIFEST=="1d6bad73881a7099e532f6a24df8a4418511b9825f1ca1e3d3323f9a7af20281"
    assert b.CONFIG== "21b39f49d35e781a080e4a0377c6e0901ad861602a030c6ce6e28ad3f41363b6"
    assert b.DTB==n.DTB and b.IMAGE!=n.IMAGE and b.RELEASE!=n.RELEASE
    import package_oneli_n1_calibration as c
    stale={"N1-profile":n.INIT, **{"N1-"+k:x[0] for k,x in c.CONTROLS.items()},
           **{"loader-"+k:x[0] for k,x in old_loader.ENTRIES.items()},
           "status":old_status.INIT, **{"site-"+k:x[0] for k,x in old_site.ENTRIES.items()}}
    ubuntu={"profile":(701888,"0395aff3f0c6d5073f4e14b4260a4c52c45e4d525bf0a64765e8c829de3c9388"),
            "41":(701816,"9b3821e258be05a03ea709521310cff39c2b36c55a25a93d2ac4a1a63e813657")}
    assert actual["profile"][0][0]==actual["41"][0][0]+8 and actual["profile"][0][1]!=actual["41"][0][1]
    assert all(pin[1]!=old[1] for pin,_ in actual.values() for old in (*stale.values(),*ubuntu.values()))
    assert b.PRODUCER_MEMBERS==71 and b.PRODUCER!=old_loader.PRODUCER and b.PRODUCER!=old_site.PRODUCER
    print("PASS production pins distinct from all stale N1, loader, status and Ubuntu CI identities")
    # Only synthetic data are substituted in this process, never CLI overrides.
    saved_pins=(n.INIT,n.IMAGE,dict(n.PRIVATE),dict(v.PINS),r.IMAGE,r.INIT,dict(c.CONTROLS),dict(old_loader.ENTRIES),old_loader.PRODUCER,old_status.INIT,dict(old_site.ENTRIES),old_site.PRODUCER)
    rejects=0
    with tempfile.TemporaryDirectory(prefix="synthetic-chosen-discard-") as tmp:
        root=Path(tmp)
        k=bytearray(8201)
        struct.pack_into("<QQQ",k,8,*HEAD)
        k[56:60]=b"ARM\x64"
        rel=b"Linux version "+REL.encode()+b" fixture"
        k[64:64+len(rel)]=rel
        k[OFF:OFF+len(DT)]=DT
        kernel=bytes(k)
        common=REL.encode()+b"\0oneli_fdt_status\0oneli_fdt_reason\0oneli_fdt_site\0"
        fixtures={key:elf(544,common+(marker+b"\0" if marker else b""))
                  for i,(key,(_,marker)) in enumerate(actual.items())}
        synthetic={key:(pin(data),actual[key][1]) for key,data in fixtures.items()}
        old=elf(127,b"old")
        t=(b"Linux version "+v.RELEASE.encode()+b" fixture").ljust(8193,b"\0")
        def rows(i):
            return [ent("etc",mode=0o40755,ino=i)]+[ent(f"etc/f{x}",bytes([x])*(x+1),ino=i+x+1) for x in range(18)]
        a,z=rows(2),rows(100)
        trailer=ent("TRAILER!!!",mode=0)
        stockraw=b"".join(a[:7])+ent("init",old,0o100755)+b"".join(a[7:])+trailer
        template=pad(ent(".",mode=0o40755)+b"".join(z[:7])+ent("init",old,0o100755)+b"".join(z[7:])+trailer,512)
        tr=rd.compress(template)
        originals={v.STOCK:boot(b"not a kernel",rd.compress(stockraw),b"S"*4096),
                   v.VENDOR:vendor(),v.TEST5:boot(t,tr),"dtbo.img":b"not an overlay"}
        for name,data in originals.items():
            (root/name).write_bytes(data)
        stock=root/"stock.zip"
        stock.write_bytes(b"synthetic stock archive identity only")
        producer=root/"producer.zip"
        zp,mp=archive(producer,kernel)
        producer_bytes=producer.read_bytes()
        init=root/"init"
        priv={name:pin(data) for name,data in originals.items()}
        pins={name:priv[name][1] for name in v.PINS}
        for folder in ("first","second","reject","cross","public"):
            (root/folder).mkdir(mode=0o700)
        (root/"public").chmod(0o755)

        def path(key,parent="first"):
            return root/parent/("oneli-chosen-discard-"+key)
        def run(command,key,parent="first",out=None,reader=AOSP):
            return b.process(command,key,root,stock,producer,init,reader,out or path(key,parent))
        def reject(label,why,key="profile",command="pack",parent="reject",out=None,reader=AOSP):
            nonlocal rejects
            target=out or path(key,parent)
            try:
                run(command,key,parent,out,reader)
            except (ValueError,OSError,zipfile.BadZipFile) as exc:
                assert why in str(exc),(label,str(exc))
                if command=="pack" and parent=="reject":
                    assert not target.exists()
                rejects+=1
                print("PASS reject",label)
            else:
                raise AssertionError(label)

        with patch.multiple(b,RELEASE=REL,PRODUCER=zp,MANIFEST=mp,IMAGE=pin(kernel),
                            IMAGE_HEADER=HEAD,DTB=pin(DT),DTB_OFFSET=OFF,CONFIG=pin(b"synthetic config\n")[1],
                            ENTRIES=synthetic), patch.object(b.ChosenDiscard,"release",REL), \
             patch.multiple(n,PRIVATE=priv,STOCK_ARCHIVE=pin(stock.read_bytes())), \
             patch.multiple(v,PINS=pins,IMAGE=pin(t)[1]), \
             patch.multiple(r,TEST5_SIZE=len(t),TEST5_RAMDISK=len(tr),TEST5_OFFSET=4096+len(pad(t)),
                            TEST5_INIT=pin(old)[1],TEST5_MEMBERS=21,TEST5_METADATA=19):
            results={}
            for key,data in fixtures.items():
                init.write_bytes(data)
                result=run("pack",key)
                assert result==run("verify",key)==run("pack",key,"second")
                identity=result["accepted_inputs"]
                assert identity["entry"]==key and identity["init_sha256"]==pin(data)[1]
                assert identity["profile_marker"]==actual[key][1].decode()
                assert identity["config_sha256"]==b.CONFIG and identity["producer_manifest_sha256"]==mp
                assert ("calibration_seconds" in identity)==(key!="profile")
                if key!="profile":
                    assert identity["calibration_seconds"]==int(key)
                assert result["independent_unpack"]=="pass" and not result["runtime_validated"]
                assert str(root) not in json.dumps(result)
                target=path(key)
                saved=(target/v.OUTPUT).read_bytes()
                assert saved==(path(key,"second")/v.OUTPUT).read_bytes()
                assert pin(saved)==(result["bytes"],result["sha256"])
                assert stat.S_IMODE(target.stat().st_mode)==0o700
                assert all(not(p.stat().st_mode&0o077) for p in target.iterdir())
                report,actual_kernel,ram,raw=v.split(saved)
                assert actual_kernel==kernel and raw==rd.replace(template,data)
                aa,bb=records(template),records(raw)
                assert len(aa)==len(bb)==22
                for x,y in zip(aa,bb):
                    assert x[0]==y[0]
                    if x[0]=="init":
                        assert y[2]==data and x[1][:54]+x[1][62:]==y[1][:54]+y[1][62:]
                    else:
                        assert x[3]==y[3]
                assert archive_read(ram)==[(x[0],x[2]) for x in bb[:-1]]
                assert json.loads((target/"manifest.json").read_text())["accepted_inputs"]==identity
                results[key]=result
                print("PASS",key,"pack/repeat/saved verify/AOSP/libarchive/20 unchanged non-init records",len(saved),pin(saved)[1])
            assert len({x["sha256"] for x in results.values()})==2

            for key,data in fixtures.items():
                for other,value in fixtures.items():
                    if key!=other:
                        init.write_bytes(value)
                        reject(f"{other} input as {key}","digest",key)
                init.write_bytes(data+b"x"); reject("wrong size "+key,"file type/size",key)
                init.write_bytes(data[:-1]+b"x"); reject("wrong digest "+key,"digest",key)
                marker=actual[key][1]
                wanted=(marker+b"\0") if marker else b""
                cases=[
                    ("stale N1 release",elf(len(data),n.RELEASE.encode()+b"\0oneli_fdt_status\0oneli_fdt_reason\0oneli_fdt_site\0"+wanted),"markers/release"),
                    ("mixed release",elf(len(data),common+n.RELEASE.encode()+b"\0"+wanted),"markers/release"),
                    ("missing reason",elf(len(data),REL.encode()+b"\0oneli_fdt_status\0oneli_fdt_site\0"+wanted),"markers/release"),
                    ("missing site",elf(len(data),REL.encode()+b"\0oneli_fdt_status\0oneli_fdt_reason\0"+wanted),"markers/release"),
                    ("old loader release",elf(len(data),common+old_loader.RELEASE.encode()+b"\0"+wanted),"markers/release"),
                    ("old site release",elf(len(data),common+old_site.RELEASE.encode()+b"\0"+wanted),"markers/release"),
                    ("old site marker",elf(len(data),common+old_site.MARKERS[0]+b"\0"+wanted),"markers/release"),
                    ("old site control marker",elf(len(data),common+old_site.MARKERS[1]+b"\0"+wanted),"markers/release"),
                    ("old status marker",elf(len(data),common+old_status.MARKER+b"\0"+wanted),"markers/release"),
                    ("old control marker",elf(len(data),common+old_loader.MARKERS[0]+b"\0"+wanted),"markers/release"),
                    ("unterminated marker",elf(len(data),common+marker+b"x"),"profile marker"),
                    ("emulator marker",elf(len(data),common+wanted+b"N1Q FIXTURE\0"),"markers/release"),
                    ("invalid ELF",b"X"+data[1:],"ELF64"),
                    ("wrong marker",elf(len(data),common+(b.MARKERS[1] if marker==b.MARKERS[0] else b.MARKERS[0])+b"\0"),"profile marker"),
                ]
                if marker:
                    cases.extend([("missing marker",elf(len(data),common),"profile marker"),
                                  ("duplicate marker",elf(len(data),common+wanted+wanted),"profile marker"),
                                  ("mixed markers",elf(len(data),common+b"\0".join(b.MARKERS)+b"\0"),"profile marker")])
                for label,payload,why in cases:
                    init.write_bytes(payload)
                    # Repin only a nonbootable fixture, to exercise secondary checks.
                    with patch.object(b,"ENTRIES",dict(synthetic,**{key:(pin(payload),marker)})):
                        reject(label+" "+key,why,key)
                # Synthetic stubs at exact stale/Ubuntu sizes; not executable.
                with patch.object(b,"ENTRIES",actual):
                    for other,(otherpin,_) in actual.items():
                        if key==other: continue
                        init.write_bytes(elf(otherpin[0],b"cross-entry size fixture"))
                        reject("qualified-size cross-entry "+other+" as "+key,"file type/size",key)
                    for label,oldpin in stale.items():
                        init.write_bytes(elf(oldpin[0],b"stale fixture"))
                        reject("stale "+label+" as "+key,"digest" if oldpin[0]==actual[key][0][0] else "file type/size",key)
                    for label,oldpin in ubuntu.items():
                        init.write_bytes(elf(oldpin[0],b"CI size only"))
                        reject("Ubuntu "+label+" as "+key,"file type/size",key)
            init.write_bytes(fixtures["profile"])
            for file in [root/name for name in originals]+[stock,producer]:
                before=file.read_bytes()
                file.write_bytes(bytes([before[0]^1])+before[1:])
                reject("corrupt "+file.name,"digest")
                file.write_bytes(before)
            for label,kw,why in [
                ("source",{"source":b"wrong source\n"},"source identity"),
                ("release",{"release":old_site.RELEASE},"producer release"),
                ("config",{"config":b"wrong config"},"config identity"),
                ("DTB",{"dtb":b"wrong dtb"},"producer DTB"),
                ("manifest checksum",{"bad_manifest":True},"checksum mismatch"),
                ("duplicate member",{"duplicate":True},"ZIP members/CRC")]:
                pp,mm=archive(producer,kernel,**kw)
                with patch.multiple(b,PRODUCER=pp,MANIFEST=mm):
                    reject("repinned synthetic producer "+label,why)
            producer.write_bytes(b"not ZIP")
            with patch.object(b,"PRODUCER",pin(producer.read_bytes())):
                reject("malformed ZIP","zip file")
            producer.write_bytes(producer_bytes)
            with patch.object(b,"MANIFEST","0"*64):
                reject("manifest identity","manifest identity")
            alias=root/"alias"
            init.rename(alias); init.symlink_to(alias.name)
            reject("init symlink","file type/size")
            init.unlink(); alias.rename(init)
            reject("invalid selector","unknown entry selector","42")
            reject("wrong output name","output name mismatch",out=root/"reject"/"wrong")
            reject("public parent","output parent must be private",parent="public")
            badreader=root/"badreader"; badreader.mkdir()
            (badreader/"unpack_bootimg.py").write_text("raise RuntimeError")
            reject("unpacker identity","unpacker identity",reader=badreader)
            reject("existing output","fresh",parent="first")

            for key,data in fixtures.items():
                init.write_bytes(data)
                target=path(key)
                image=target/v.OUTPUT; mf=target/"manifest.json"
                before=image.read_bytes(); manifest=mf.read_bytes()
                for other in fixtures:
                    if key==other: continue
                    image.write_bytes((path(other)/v.OUTPUT).read_bytes())
                    reject(f"saved {other} image as {key}","kernel or newc content changed",key,"verify","first")
                    image.write_bytes(before)
                    mf.write_bytes((path(other)/"manifest.json").read_bytes())
                    reject(f"saved {other} manifest as {key}","saved manifest",key,"verify","first")
                    mf.write_bytes(manifest)
                image.write_bytes(before+bytes(4096))
                reject("saved trailing page "+key,"trailer",key,"verify","first")
                image.write_bytes(before)
                image.write_bytes(before[:44]+b"X"+before[45:])
                reject("saved header "+key,"header",key,"verify","first")
                image.write_bytes(before)
                mf.chmod(0o644)
                reject("public saved manifest "+key,"file type/mode",key,"verify","first")
                mf.chmod(0o600)
                extra=target/"extra"; extra.write_bytes(b"x")
                reject("unexpected saved file "+key,"directory contents",key,"verify","first")
                extra.unlink()
                assert run("verify",key)==results[key]
            assert all((root/name).read_bytes()==data for name,data in originals.items())
            assert producer.read_bytes()==producer_bytes
        # CLI cannot select test identities or bypass any production pin.
        cmd=[sys.executable,str(Path(b.__file__)),"pack","--inputs",str(root),
             "--stock-archive",str(stock),"--producer",str(producer),"--init",str(init),
             "--aosp",str(AOSP),"--out",str(path("profile","reject"))]
        for label,opts,code in [("missing entry",[],2),("unknown entry",["--entry","42"],2),("old entry",["--entry","diagnostic"],2),("long control",["--entry","379"],2),
                ("hash override",["--entry","profile","--init-sha256","override"],2),
                ("delay override",["--entry","41","--delay","42"],2),
                ("fixture under production pins",["--entry","profile"],1)]:
            p=subprocess.run(cmd+opts,capture_output=True,text=True)
            assert p.returncode==code and not p.stdout and str(root) not in p.stderr
            assert not path("profile","reject").exists()
            rejects+=1;print("PASS reject CLI",label)
    assert saved_pins==(n.INIT,n.IMAGE,n.PRIVATE,v.PINS,r.IMAGE,r.INIT,dict(c.CONTROLS),dict(old_loader.ENTRIES),old_loader.PRODUCER,old_status.INIT,dict(old_site.ENTRIES),old_site.PRODUCER)
    assert dict(b.ENTRIES)==actual
    print(f"PASS {rejects} rejection controls; synthetic fixture cleanup; historical pins unchanged")


if __name__=="__main__":
    main()
