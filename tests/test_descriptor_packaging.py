"""Synthetic-only descriptor pack/verify regression. Never private inputs."""
import hashlib
import json
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch

import package_oneli_descriptor as d
from test_chosen_discard_packaging import archive, DT, HEAD, OFF
from test_n1_packaging_method import AOSP, archive_read, records, elf, ent, boot, pad, vendor

b,n,v,rd,r=d.base,d.n,d.v,d.rd,d.base.r43
REL="SYNTHETIC-DESCRIPTOR-NOT-A-KERNEL"
def pin(data): return len(data),hashlib.sha256(data).hexdigest()

def fake_module(name):
    x=bytearray(512)
    x[:7]=b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HH",x,16,1,183)
    deps={"libcomposite.ko":"","u_serial.ko":"libcomposite","usb_f_acm.ko":"u_serial,libcomposite"}
    s=("\0name="+name[:-3]+"\0vermagic="+REL+" SMP preempt mod_unload aarch64\0depends="+deps[name]+"\0").encode()
    x[64:64+len(s)]=s
    return bytes(x)

def main():
    assert d.INIT==(708120,"a5af1ea8b5ba6b0b5c9ee3bb729a45823bd7c343f9498cc9deee06d61370df08")
    assert dict(d.MODULES)=={
        "libcomposite.ko":(90744,"113ca7936b73e4afe69dd1a3864974e08b56c7c15b94d42df0b22eb0bdec3e49"),
        "u_serial.ko":(25480,"44ec5c9258299f8be161857972444a68ab4a0dba78cc001d86e52afde6275756"),
        "usb_f_acm.ko":(16512,"767bc0ce3c14af8cae6587f996f88e4c46c5cd92a0a6b1233bb09a8acfeabe10")}
    assert pin(Path(b.__file__).read_bytes())[1]==d.BASE_SHA
    original_pins=(d.INIT,dict(d.MODULES),dict(b.ENTRIES),b.PRODUCER,dict(n.PRIVATE))
    print("PASS exact production pins and unchanged base wrapper")
    count=0
    def rejects(label,why,fn):
        nonlocal count
        try: fn()
        except (ValueError,OSError) as ex:
            assert why in str(ex),(label,str(ex))
            count+=1; print("PASS reject",label)
        else: raise AssertionError(label)
    with tempfile.TemporaryDirectory(prefix="synthetic-descriptor-") as td:
        root=Path(td)
        k=bytearray(8201)
        struct.pack_into("<QQQ",k,8,*HEAD)
        k[56:60]=b"ARM\x64"
        rel=b"Linux version "+REL.encode()+b" fixture"
        k[64:64+len(rel)]=rel; k[OFF:OFF+len(DT)]=DT
        kernel=bytes(k)
        mods={name:fake_module(name) for name in d.MODULES}
        mpins={name:pin(data) for name,data in mods.items()}
        md=root/"modules"; md.mkdir()
        for name,data in mods.items(): (md/name).write_bytes(data)
        tokens=(REL.encode()+b"\0oneli_fdt_status\0oneli_fdt_reason\0oneli_fdt_site\0"+
                d.MARKER+b"\0"+d.PRODUCT+b"0x1209\n\0"+"0x0001\n\0".encode()+
                d.ROOT.encode()+b"\0"+
                b"".join(name.encode()+b"\0"+p[1].encode()+b"\0" for name,p in mpins.items()))
        init=elf(1024,tokens)
        ip=root/"init"; ip.write_bytes(init)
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
        for name,data in originals.items(): (root/name).write_bytes(data)
        stock=root/"stock.zip"; stock.write_bytes(b"synthetic stock archive identity only")
        producer=root/"producer.zip"; zp,manifest=archive(producer,kernel,release=REL)
        priv={name:pin(data) for name,data in originals.items()}
        for folder in ("one","two","reject","public"):
            (root/folder).mkdir(mode=0o700)
        (root/"public").chmod(0o755)
        def target(folder="one"): return root/folder/d.OUT
        def run(command="pack",folder="one",out=None,reader=AOSP):
            return d.process(command,root,stock,producer,ip,md,reader,out or target(folder))
        def bad(label,why,fn=None):
            rejects(label,why,fn or (lambda:run(folder="reject")))
            assert not target("reject").exists()
        with patch.multiple(b,RELEASE=REL,PRODUCER=zp,MANIFEST=manifest,IMAGE=pin(kernel),
                            IMAGE_HEADER=HEAD,DTB=pin(DT),DTB_OFFSET=OFF,CONFIG=pin(b"synthetic config\n")[1]), \
             patch.multiple(d,INIT=pin(init),MODULES=mpins), \
             patch.multiple(n,PRIVATE=priv,STOCK_ARCHIVE=pin(stock.read_bytes())), \
             patch.multiple(v,PINS={name:priv[name][1] for name in v.PINS},IMAGE=pin(t)[1]), \
             patch.multiple(r,TEST5_SIZE=len(t),TEST5_RAMDISK=len(tr),TEST5_OFFSET=4096+len(pad(t)),
                            TEST5_INIT=pin(old)[1],TEST5_MEMBERS=21,TEST5_METADATA=19):
            result=run()
            assert result==run("verify")==run(folder="two")
            saved=target()/v.OUTPUT; mf=target()/"manifest.json"
            image=saved.read_bytes(); mbytes=mf.read_bytes()
            assert image==(target("two")/v.OUTPUT).read_bytes()
            assert result["unchanged_non_init_records"]==20 and result["added_records"]==4
            assert result["independent_unpack"]==result["independent_libarchive"]=="pass" and not result["runtime_validated"]
            assert result["output"]["sha256"]==pin(image)[1] and str(root) not in json.dumps(result)
            _,actual_kernel,ram,raw=v.split(image)
            assert actual_kernel==kernel
            oldrec,newrec=records(template),records(raw)
            assert len(newrec)==len(oldrec)+4
            for x,y in zip(oldrec[:-1],newrec):
                if x[0]=="init":
                    assert y[2]==init and x[1][:54]+x[1][62:]==y[1][:54]+y[1][62:]
                else: assert x[3]==y[3]
            assert oldrec[-1][3]==newrec[-1][3]
            assert archive_read(ram)==[(x[0],x[2]) for x in newrec[:-1]]
            ir=d.independent_records(raw)
            i=next(i for i,row in enumerate(ir) if row[0]=="init")
            a=list(ir); row=ir[i]; fields=list(row[1]); fields[1]^=1
            a[i]=(row[0],tuple(fields),*row[2:])
            rejects("independent libarchive wrong mode","independent archive member/mode",lambda:d.independent_archive(ram,a))
            a=list(ir); a[i]=(row[0],row[1],row[2],b"x"+row[3][1:],row[4])
            rejects("independent libarchive wrong payload","independent archive payload",lambda:d.independent_archive(ram,a))
            assert [x[0] for x in newrec[-5:-1]]==[d.ROOT]+[d.ROOT+"/"+m for m in mods]
            assert stat.S_IMODE(target().stat().st_mode)==0o700
            assert all(not(p.stat().st_mode&0o077) for p in target().iterdir())
            print("PASS pack/repeat/separate verify/AOSP/libarchive/20 unchanged records/4 additions")

            ip.write_bytes(init+b"x"); bad("wrong init size","qualified enabled descriptor init")
            ip.write_bytes(init[:-1]+b"x"); bad("wrong init digest","qualified enabled descriptor init")
            ip.write_bytes(init)
            for label,payload,why in (
                ("fixture marker",tokens.replace(d.MARKER,b"N1_DISCARD_DESCRIPTOR_FIXTURE_V1"),"exclusive descriptor marker"),
                ("wrong product",tokens.replace(d.PRODUCT,b"not-product\0"),"descriptor release/identity/module markers"),
                ("wrong release",tokens.replace(REL.encode(),b"stale"),"descriptor release/identity/module markers"),
                ("duplicate marker",tokens+d.MARKER+b"\0","exclusive descriptor marker"),
                ("shell",tokens+b"/bin/sh\0","stale or forbidden init marker"),
                ("old control",tokens+b.MARKERS[1]+b"\0","stale or forbidden init marker"),
                ("disabled marker mixed",tokens+b"N1_DISCARD_DESCRIPTOR_FIXTURE_V1\0","stale or forbidden init marker")):
                sample=elf(1024,payload)
                with patch.object(d,"INIT",pin(sample)):
                    rejects(label,why,lambda:d.check_init(sample))
            alias=root/"init-real"; ip.rename(alias); ip.symlink_to(alias)
            bad("init symlink","regular file"); ip.unlink(); alias.rename(ip)
            for name,data in mods.items():
                f=md/name
                f.write_bytes(data[:-1]); bad("short "+name,"regular single-link size"); f.write_bytes(data)
                f.write_bytes(data[:-1]+b"x"); bad("digest "+name,"descriptor module"); f.write_bytes(data)
                f.unlink(); bad("missing "+name,"exact module input names"); f.write_bytes(data)
                elsewhere=root/"module-real"; f.rename(elsewhere); f.symlink_to(elsewhere)
                rejects("symlink "+name,"Too many levels",lambda:run(folder="reject"))
                f.unlink(); elsewhere.rename(f)
                hard=root/"hardlink"; hard.hardlink_to(f)
                bad("hardlink "+name,"regular single-link size"); hard.unlink()
                altered=data.replace(b" SMP preempt",b" BAD preempt",1)
                with patch.object(d,"MODULES",dict(mpins,**{name:pin(altered)})):
                    rejects("module metadata "+name,"module metadata/dependencies",lambda:d.check_module(name,altered))
            (md/"extra.ko").write_bytes(b"extra"); bad("extra module","exact module input names"); (md/"extra.ko").unlink()
            (md/"extra").mkdir(); bad("extra directory","exact module input names"); (md/"extra").rmdir()
            real=root/"module-dir"; md.rename(real); md.symlink_to(real,target_is_directory=True)
            bad("module directory symlink","module input directory type"); md.unlink(); real.rename(md)

            # Independently exercise structural guards even if a synthetic input is repinned.
            generic_rows=b"".join(x[3] for x in oldrec[:-1])
            for label,addition,why in (
                ("reserved directory",ent(d.ROOT,mode=0o40755),"generic reserved path"),
                ("reserved mountpoint",ent(d.CFG,mode=0o40755),"generic reserved path"),
                ("extra executable",ent("opener",b"dummy",0o100755),"extra generic executable"),
                ("non-exec ELF",ent("opener",b"\x7fELFdummy"),"extra generic executable"),
                ("non-exec script",ent("opener",b"#!/bin/sh\n"),"extra generic executable")):
                rejects(label,why,lambda:d.check_base_paths(generic_rows+addition+trailer,trailer))
            for label,addition,why in (
                ("vendor reserved root",ent(d.ROOT,mode=0o40755),"vendor reserved path"),
                ("vendor reserved child",ent(d.ROOT+"/bad",b"x"),"vendor reserved path"),
                ("vendor config mountpoint",ent(d.CFG,mode=0o40755),"vendor reserved path"),
                ("vendor root init",ent("init",b"x"),"vendor reserved path/init"),
                ("vendor alias",ent("alias",("/"+d.ROOT).encode(),0o120777),"vendor link into reserved path")):
                rejects(label,why,lambda:d.check_base_paths(template,addition+trailer))
            rejects("vendor extra archive","independent newc trailer",lambda:d.check_base_paths(template,trailer+trailer))
            rejects("vendor duplicate","independent newc duplicate",lambda:d.check_base_paths(template,ent("a")+ent("a")+trailer))
            for name in originals:
                f=root/name; before=f.read_bytes(); f.write_bytes(bytes([before[0]^1])+before[1:])
                bad("changed partner "+name,"digest"); f.write_bytes(before)
            for f in (stock,producer):
                before=f.read_bytes(); f.write_bytes(bytes([before[0]^1])+before[1:])
                bad("changed archive "+f.name,"digest"); f.write_bytes(before)

            bad("wrong output name","descriptor output name",lambda:run(out=root/"reject"/"other"))
            bad("public output parent","private output parent",lambda:run(folder="public"))
            rejects("existing output","fresh output",lambda:run())
            def altered_raw(rows):
                return pad(b"".join(rows),512)
            rawrows=[x[3] for x in newrec]
            changes=[
                ("missing module",rawrows[:-2]+rawrows[-1:]),
                ("extra opener",rawrows[:-1]+[ent("opener",b"bad",0o100755)]+rawrows[-1:]),
                ("wrong module mode",rawrows[:-2]+[ent(d.ROOT+"/"+list(mods)[-1],list(mods.values())[-1],0o100755,999)]+rawrows[-1:]),
                ("wrong module data",rawrows[:-2]+[ent(d.ROOT+"/"+list(mods)[-1],b"bad",0o100400,999)]+rawrows[-1:]),
                ("changed unchanged record",[rawrows[0][:6]+b"00000099"+rawrows[0][14:]]+rawrows[1:]),
                ("reordered modules",rawrows[:-3]+[rawrows[-2],rawrows[-3]]+rawrows[-1:])]
            for label,rr in changes:
                sample=altered_raw(rr)
                rejects(label,"archive member count" if label in ("missing module","extra opener") else
                        "archive path/order delta" if label=="reordered modules" else
                        "unchanged record bytes" if label=="changed unchanged record" else
                        "new record metadata/payload",lambda:d.verify_records(template,sample,init,mods))
                corrupt=v.header(originals[v.STOCK],kernel,rd.compress(sample))+pad(kernel)+pad(rd.compress(sample))
                saved.write_bytes(corrupt)
                rejects("saved "+label,"kernel or newc content changed",lambda:run("verify"))
                saved.write_bytes(image)
            for label,corrupt,why in (
                ("header",image[:44]+b"X"+image[45:],"header"),
                ("trailer",image+bytes(4096),"trailer"),
                ("kernel",image[:4096]+b"X"+image[4097:],"identity")):
                saved.write_bytes(corrupt); rejects("saved "+label,why,lambda:run("verify")); saved.write_bytes(image)
            mf.write_text("{}"); rejects("saved manifest","saved manifest verification",lambda:run("verify")); mf.write_bytes(mbytes)
            mf.chmod(0o644); rejects("saved public manifest","private saved file type/mode",lambda:run("verify")); mf.chmod(0o600)
            extra=target()/"extra"; extra.write_bytes(b"x"); rejects("saved extra file","private saved directory contents",lambda:run("verify")); extra.unlink()
            assert run("verify")==result
            assert all((root/name).read_bytes()==data for name,data in originals.items())
        # CLI exposes no pin, delay or descriptor-identity overrides.
        cmd=[sys.executable,str(Path(d.__file__)),"pack","--inputs",str(root),
             "--stock-archive",str(stock),"--producer",str(producer),"--init",str(ip),
             "--modules",str(md),"--aosp",str(AOSP),"--out",str(target("reject"))]
        for label,extra,code in (("synthetic under production pins",[],1),("identity override",["--vid","0xffff"],2),
                                 ("hash override",["--init-sha256","bad"],2),("old entry override",["--entry","41"],2)):
            p=subprocess.run(cmd+extra,capture_output=True,text=True)
            assert p.returncode==code and not p.stdout and not target("reject").exists()
            count+=1; print("PASS reject CLI",label)
    assert original_pins==(d.INIT,dict(d.MODULES),dict(b.ENTRIES),b.PRODUCER,dict(n.PRIVATE))
    print(f"PASS {count} rejection controls; synthetic fixtures removed; original pins unchanged")

if __name__=="__main__": main()
