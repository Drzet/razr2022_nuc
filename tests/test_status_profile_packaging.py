"""Status-profile identity controls; nonbootable synthetic inputs only."""
import json
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

import package_oneli_status_profile as p
import package_oneli_n1_calibration as c
from test_loader_fixup_packaging import archive, pin, REL, DT, HEAD, OFF
from test_n1_packaging_method import AOSP, archive_read, records, elf, ent, boot, pad, vendor

b,n,v,rd,r=p.prior,p.n1,p.v,p.rd,p.prior.r43


def main():
    real=p.INIT
    assert real==(712632,"bee78b7b342edd803b083d1be7880e60f6da18728a70e6beb900afe0f53740cd")
    assert p.MARKER==b"N1_LOADER_STATUS_PROFILE_V1"
    assert b.PRODUCER_ID==16805312634 and b.KERNEL=="f7de4e49f6918286f511c3d980f74737b8cc349c"
    historical=(dict(b.ENTRIES),n.INIT,dict(c.CONTROLS),dict(n.PRIVATE),dict(v.PINS),b.PRODUCER,b.MANIFEST)
    oldpins={**{"loader-"+k:x[0] for k,x in b.ENTRIES.items()},
             "N1-diagnostic":n.INIT,**{"N1-"+k:x[0] for k,x in c.CONTROLS.items()},
             "Ubuntu-profile":(701688,"a1326ca2ab5f4b0c1a58d5ed4a68a4d9ccf52297335f50b65b0f2ef05da848d5"),
             "Ubuntu-legacy":(701648,"a837396fe8cf55924cbd95d33a9ebb2c2726e9541a982b2cd58a85fb3fbc4a3b"),
             "Ubuntu-41":(701688,"b107c4459f5b1c2e651bd69b0b71aab619e2ec3c9890f3666e439ac44228642f"),
             "Ubuntu-379":(701688,"c49c2ab91f0672ba98db79f8c93cf16f85104f4f43467740c55838680758bd42")}
    assert all(x!=real for x in oldpins.values())
    rejects=0
    with tempfile.TemporaryDirectory(prefix="synthetic-status-profile-") as td:
        root=Path(td)
        k=bytearray(8201)
        struct.pack_into("<QQQ",k,8,*HEAD)
        k[56:60]=b"ARM\x64"
        rel=b"Linux version "+REL.encode()+b" fixture"
        k[64:64+len(rel)]=rel
        k[OFF:OFF+len(DT)]=DT
        kernel=bytes(k)
        common=REL.encode()+b"\0oneli_fdt_status\0oneli_fdt_reason\0"
        profile=elf(528,common+p.MARKER+b"\0")
        legacy={key:elf(512+16*i,common+(marker+b"\0" if marker else b""))
                for i,(key,(_,marker)) in enumerate(b.ENTRIES.items())}
        synthetic={key:(pin(data),b.ENTRIES[key][1]) for key,data in legacy.items()}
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
        stock=root/"stock.zip"; stock.write_bytes(b"synthetic stock identity only")
        producer=root/"producer.zip"; zp,mp=archive(producer,kernel)
        producer_bytes=producer.read_bytes()
        init=root/"init"
        priv={name:pin(data) for name,data in originals.items()}
        pins={name:priv[name][1] for name in v.PINS}
        for folder in ("a","b","reject","legacy","public"):
            (root/folder).mkdir(mode=0o700)
        (root/"public").chmod(0o755)
        def path(parent="a"):
            return root/parent/p.OUTPUT_DIR
        def run(command,parent="a",out=None,reader=AOSP):
            return p.process(command,root,stock,producer,init,reader,out or path(parent))
        def reject(label,why,command="pack",parent="reject",out=None,reader=AOSP):
            nonlocal rejects
            target=out or path(parent)
            try:
                run(command,parent,out,reader)
            except (ValueError,OSError,zipfile.BadZipFile) as exc:
                assert why in str(exc),(label,str(exc))
                if command=="pack" and parent=="reject":
                    assert not target.exists()
                rejects+=1; print("PASS reject",label)
            else:
                raise AssertionError(label)
        with patch.multiple(b,RELEASE=REL,PRODUCER=zp,MANIFEST=mp,IMAGE=pin(kernel),
                            IMAGE_HEADER=HEAD,DTB=pin(DT),DTB_OFFSET=OFF,CONFIG=pin(b"synthetic config\n")[1],
                            ENTRIES=synthetic), patch.object(b.LoaderFixup,"release",REL), \
             patch.object(p,"INIT",pin(profile)), \
             patch.multiple(n,PRIVATE=priv,STOCK_ARCHIVE=pin(stock.read_bytes())), \
             patch.multiple(v,PINS=pins,IMAGE=pin(t)[1]), \
             patch.multiple(r,TEST5_SIZE=len(t),TEST5_RAMDISK=len(tr),TEST5_OFFSET=4096+len(pad(t)),
                            TEST5_INIT=pin(old)[1],TEST5_MEMBERS=21,TEST5_METADATA=19):
            legacy_saved={}
            for key,data in legacy.items():
                init.write_bytes(data)
                out=root/"legacy"/("oneli-loader-fixup-"+key)
                result=b.process("pack",key,root,stock,producer,init,AOSP,out)
                assert b.process("verify",key,root,stock,producer,init,AOSP,out)==result
                legacy_saved[key]=((out/v.OUTPUT).read_bytes(),(out/"manifest.json").read_bytes())
            init.write_bytes(profile)
            result=run("pack")
            assert result==run("verify")==run("pack","b")
            identity=result["accepted_inputs"]
            assert identity["entry"]=="status-profile" and identity["profile_marker"]==p.MARKER.decode()
            assert identity["init_sha256"]==pin(profile)[1] and identity["init_bytes"]==len(profile)
            assert identity["kernel_artifact"]==16805312634 and identity["producer_manifest_sha256"]==mp
            assert identity["config_sha256"]==b.CONFIG and identity["dtb_sha256"]==pin(DT)[1]
            assert "calibration_seconds" not in identity and "calibration_marker" not in identity
            assert result["independent_unpack"]=="pass" and not result["runtime_validated"]
            assert str(root) not in json.dumps(result)
            image=path()/v.OUTPUT; mf=path()/"manifest.json"
            saved=image.read_bytes(); manifest=mf.read_bytes()
            assert saved==(path("b")/v.OUTPUT).read_bytes() and pin(saved)==(result["bytes"],result["sha256"])
            assert stat.S_IMODE(path().stat().st_mode)==0o700 and all(not(f.stat().st_mode&0o077) for f in path().iterdir())
            report,actual_kernel,ram,raw=v.split(saved)
            assert actual_kernel==kernel and raw==rd.replace(template,profile)
            aa,bb=records(template),records(raw)
            assert len(aa)==len(bb)==22
            for x,y in zip(aa,bb):
                assert x[0]==y[0]
                if x[0]=="init":
                    assert y[2]==profile and x[1][:54]+x[1][62:]==y[1][:54]+y[1][62:]
                else:
                    assert x[3]==y[3]
            assert archive_read(ram)==[(x[0],x[2]) for x in bb[:-1]]
            assert json.loads(manifest)["accepted_inputs"]==identity
            print("PASS status profile pack/repeat/saved verify/AOSP/libarchive/20 unchanged non-init records",len(saved),pin(saved)[1])
            for key,data in legacy.items():
                init.write_bytes(data)
                reject("legacy "+key,"digest" if len(data)==len(profile) else "file type/size")
                init.write_bytes(profile)
                # Existing bindings reject the new profile even at equal length.
                try:
                    b.process("pack",key,root,stock,producer,init,AOSP,root/"reject"/("oneli-loader-fixup-"+key))
                except ValueError as exc:
                    assert ("digest" if len(data)==len(profile) else "file type/size") in str(exc)
                    rejects+=1;print("PASS reject status as legacy",key)
                else:
                    raise AssertionError(key)
                im,man=legacy_saved[key]
                image.write_bytes(im)
                reject("saved legacy image "+key,"kernel or newc content changed","verify","a")
                image.write_bytes(saved)
                mf.write_bytes(man)
                reject("saved legacy manifest "+key,"saved manifest","verify","a")
                mf.write_bytes(manifest)
            for key,oldpin in oldpins.items():
                init.write_bytes(elf(oldpin[0],b"identity-size fixture"))
                with patch.object(p,"INIT",real):
                    reject("production pin vs "+key,"digest" if oldpin[0]==real[0] else "file type/size")
            # Re-pin only nonbootable fixtures to exercise the independent structural gates.
            marker=p.MARKER
            for label,payload,why in [
                ("missing marker",elf(len(profile),common),"profile marker"),
                ("duplicate marker",elf(len(profile),common+marker+b"\0"+marker+b"\0"),"profile marker"),
                ("unterminated marker",elf(len(profile),common+marker+b"x"),"profile marker"),
                ("marker substring",elf(len(profile),common+marker+b"\0"+marker+b"x"),"profile marker"),
                ("mixed calibration 41",elf(len(profile),common+marker+b"\0"+b.MARKERS[0]+b"\0"),"profile marker"),
                ("mixed calibration 379",elf(len(profile),common+marker+b"\0"+b.MARKERS[1]+b"\0"),"profile marker"),
                ("stale release",elf(len(profile),n.RELEASE.encode()+b"\0oneli_fdt_status\0oneli_fdt_reason\0"+marker+b"\0"),"markers/release"),
                ("mixed release",elf(len(profile),common+n.RELEASE.encode()+b"\0"+marker+b"\0"),"markers/release"),
                ("missing reason",elf(len(profile),REL.encode()+b"\0oneli_fdt_status\0"+marker+b"\0"),"markers/release"),
                ("emulator marker",elf(len(profile),common+marker+b"\0N1Q FIXTURE\0"),"markers/release"),
                ("bad ELF",b"X"+profile[1:],"ELF64")]:
                init.write_bytes(payload)
                with patch.object(p,"INIT",pin(payload)):
                    reject(label,why)
            init.write_bytes(profile+b"x");reject("wrong size","file type/size")
            init.write_bytes(profile[:-1]+b"x");reject("wrong digest","digest")
            init.write_bytes(profile)
            for file in [root/name for name in originals]+[stock,producer]:
                before=file.read_bytes()
                file.write_bytes(bytes([before[0]^1])+before[1:])
                reject("corrupt "+file.name,"digest")
                file.write_bytes(before)
            for label,kw,why in [("config",{"config":b"wrong"},"config identity"),
                ("source",{"source":b"wrong"},"source identity"),("release",{"release":"STALE"},"producer release"),
                ("DTB",{"dtb":b"wrong"},"producer DTB"),("manifest",{"bad_manifest":True},"checksum mismatch"),
                ("duplicate",{"duplicate":True},"ZIP members/CRC")]:
                pp,mm=archive(producer,kernel,**kw)
                with patch.multiple(b,PRODUCER=pp,MANIFEST=mm):
                    reject("repinned producer "+label,why)
            producer.write_bytes(producer_bytes)
            alias=root/"alias";init.rename(alias);init.symlink_to(alias.name)
            reject("init symlink","file type/size");init.unlink();alias.rename(init)
            reject("wrong output name","profile output name mismatch",out=root/"reject"/"oneli-loader-fixup-41")
            reject("public parent","output parent must be private",parent="public")
            reject("existing output","fresh",parent="a")
            badreader=root/"badreader";badreader.mkdir();(badreader/"unpack_bootimg.py").write_text("raise RuntimeError")
            reject("wrong reader","unpacker identity",reader=badreader)
            image.write_bytes(saved+bytes(4096));reject("saved trailing page","trailer","verify","a");image.write_bytes(saved)
            image.write_bytes(saved[:44]+b"X"+saved[45:]);reject("saved header","header","verify","a");image.write_bytes(saved)
            mf.chmod(0o644);reject("saved permissions","file type/mode","verify","a");mf.chmod(0o600)
            mf.rename(path()/"original");mf.symlink_to("original")
            # directory contents is checked before type; remove extra via external private path.
            (path()/"original").rename(root/"manifest-copy")
            mf.unlink();mf.symlink_to(root/"manifest-copy")
            reject("saved symlink","file type/mode","verify","a")
            mf.unlink();(root/"manifest-copy").rename(mf)
            extra=path()/"extra";extra.write_bytes(b"x")
            reject("unexpected saved file","directory contents","verify","a");extra.unlink()
            assert run("verify")==result
            for key,(im,man) in legacy_saved.items():
                out=root/"legacy"/("oneli-loader-fixup-"+key)
                assert (out/v.OUTPUT).read_bytes()==im and (out/"manifest.json").read_bytes()==man
            assert all((root/name).read_bytes()==data for name,data in originals.items())
            assert producer.read_bytes()==producer_bytes
        cmd=[sys.executable,str(Path(p.__file__)),"pack","--inputs",str(root),"--stock-archive",str(stock),
             "--producer",str(producer),"--init",str(init),"--aosp",str(AOSP),"--out",str(path("reject"))]
        for label,args,code in [("entry override",["--entry","41"],2),("hash override",["--init-sha256","fake"],2),
                                 ("delay override",["--delay","41"],2),("fixture under production pins",[],1)]:
            ret=subprocess.run(cmd+args,capture_output=True,text=True)
            assert ret.returncode==code and not ret.stdout and str(root) not in ret.stderr
            assert not path("reject").exists()
            rejects+=1;print("PASS reject CLI",label)
    assert p.INIT==real
    assert historical==(dict(b.ENTRIES),n.INIT,dict(c.CONTROLS),dict(n.PRIVATE),dict(v.PINS),b.PRODUCER,b.MANIFEST)
    print(f"PASS {rejects} rejection controls; synthetic fixture cleanup; all historical pins unchanged")


if __name__=="__main__":
    main()
