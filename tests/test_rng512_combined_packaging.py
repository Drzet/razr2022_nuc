#!/usr/bin/env python3
"""Nonbootable synthetic fixtures only. No enabled consumer or private input."""
import hashlib
import json
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

import package_oneli_rng512_combined as d
import oneli_rng512_producer as rng
from test_chosen_discard_packaging import DT, HEAD, OFF
from test_n1_packaging_method import AOSP, archive_read, records, elf, ent, boot, pad, vendor

n,v,rd,r=d.n,d.v,d.rd,d.base.r43
REL="SYNTHETIC-INDICATOR-NOT-A-KERNEL"
def pin(b):return len(b),hashlib.sha256(b).hexdigest()
def enc(obj):return json.dumps(obj,sort_keys=True).encode()
def private(path,data):
    path.write_bytes(data);path.chmod(0o600)
def fake_module(name):
    x=bytearray(512)
    x[:7]=b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HH",x,16,1,183)
    deps={"libcomposite.ko":"","u_serial.ko":"libcomposite","usb_f_acm.ko":"u_serial,libcomposite"}
    s=("\0name="+name[:-3]+"\0vermagic="+REL+" SMP preempt mod_unload aarch64\0depends="+deps[name]+"\0").encode()
    x[64:64+len(s)]=s
    return bytes(x)
def synthetic_producer(path,kernel):
    files={name:b"synthetic\n" for name in d.RELEASE_HASHES}
    files.update({"Image":kernel,"sm8475-motorola-oneli.dtb":DT,
                  "kernel.release":(REL+"\n").encode()})
    hashes={k:pin(data)[1] for k,data in files.items()}
    logs={"evidence/log-%d.txt"%i:b"synthetic log\n" for i in range(15)}
    with zipfile.ZipFile(path,"w") as z:
        for k,data in files.items():z.writestr("release/"+k,data)
        z.writestr("release/SHA256SUMS","".join(f"{h}  ./{k}\n" for k,h in sorted(hashes.items())))
        for k,data in logs.items():z.writestr(k,data)
        z.writestr("evidence/log-hashes.txt","".join(f"{pin(data)[1]}  {k}\n" for k,data in logs.items()))
        z.writestr("evidence/kernel-sha.txt",d.KERNEL+"\n")
        z.writestr("evidence/project-sha.txt",d.PROJECT+"\n")
        for i in range(53):z.writestr(f"fixture/{i}",b"inert")
    return pin(path.read_bytes()),hashes

def main():
    assert d.PRODUCER==(84888241,"7a05af79cda90dd35f5e9d3be8e80f6e850d7836bb0c9337627b4d5f2ebb3b48")
    assert d.KERNEL=="25d4c756069c175c5bb37905d8a713cb826f741d" and d.RELEASE=="7.3.0-rc6-g25d4c756069c"
    assert d.BOUND_HANDOFF=="5c593dfaf177064a3f1cf0504336795e213e759b"
    assert d.IMAGE==(37095936,"0afa6b10e1518114404dac3d40963ba4e520eef48dbac0adf352d49c3204231f")
    assert d.DTB==(108746,"a1aa0efbb7502860d7b52b111cd960923ea6d02045ebef13491c0ee6458d8174")
    assert dict(d.MODULES)=={
        "libcomposite.ko":(90744,"b0c6927800033f87285f1e4faca102bcac111ddae18eea646154b1318d831d1b"),
        "u_serial.ko":(25480,"2732905f9c3eb54a2de78d19fedc2b4977fbed068032cf7f312abe4c2d58f8b5"),
        "usb_f_acm.ko":(16512,"40515d6cf40154baab27aa6b91102570dedc6ba9ea8af08594ad6e71c3c44525")}
    assert all(d.MODULES[k]!=d.previous.MODULES[k] and d.MODULES[k]!=d.prior.MODULES[k] for k in d.MODULES)
    original=(d.PRODUCER,dict(d.MODULES),dict(d.RELEASE_HASHES),dict(n.PRIVATE))
    count=0
    def reject(label,why,fn):
        nonlocal count
        try:fn()
        except (ValueError,OSError) as ex:
            assert why in str(ex),(label,str(ex))
            count+=1; print("PASS reject",label)
        else:raise AssertionError(label)
    with tempfile.TemporaryDirectory(prefix="synthetic-combined-packaging-") as td:
        root=Path(td);k=bytearray(8201)
        struct.pack_into("<QQQ",k,8,*HEAD);k[56:60]=b"ARM\x64"
        rel=b"Linux version "+REL.encode()+b" fixture";k[64:64+len(rel)]=rel;k[OFF:OFF+len(DT)]=DT
        kernel=bytes(k);prod=root/"producer.zip"
        zp,hashes=synthetic_producer(prod,kernel)
        mods={name:fake_module(name) for name in d.MODULES};mpins={name:pin(data) for name,data in mods.items()}
        md=root/"modules";md.mkdir()
        for name,data in mods.items():(md/name).write_bytes(data)
        # Inert identity tokens, NOT an approved or operational USB identity.
        baseline=b"""#define DESCRIPTOR_LAB_APPROVED 0
#define DESC_VID "0xffff"
#define DESC_PID "0xfffe"
#define DESC_PRODUCT "ONELI_NATIVE_INDICATOR_FIXTURE_V1"
#define DESC_MARKER "N1_INDICATOR_DESCRIPTOR_FIXTURE_V1"
"""
        baseline+=("#define DESCRIPTOR_RELEASE \""+d.prior.RELEASE+"\"\n"+"\n".join(p[1] for p in d.prior.MODULES.values())+"\n").encode()
        product="SYNTHETIC_TEST_PRODUCT";marker="SYNTHETIC_TEST_MARKER"
        contract=baseline.replace(b"APPROVED 0",b"APPROVED 1").replace(b"0xffff",b"0xabcd").replace(b"0xfffe",b"0x1234").replace(b"ONELI_NATIVE_INDICATOR_FIXTURE_V1",product.encode()).replace(b"N1_INDICATOR_DESCRIPTOR_FIXTURE_V1",marker.encode())
        contract=contract.replace(d.prior.RELEASE.encode(),REL.encode())
        for name in mpins:contract=contract.replace(d.prior.MODULES[name][1].encode(),mpins[name][1].encode())
        tokens=(REL.encode()+b"\0oneli_fdt_status\0oneli_fdt_reason\0oneli_fdt_site\0"+
                marker.encode()+b"\0"+d.IND_MARKER+b"\0"+product.encode()+b"\n\0"+
                b"0xabcd\n\0"+"0x1234\n\0".encode()+d.ROOT.encode()+b"\0"+d.IND_SYS.encode()+b"\0"+
                b"white:flash\0flash_brightness\0flash_timeout\0flash_strobe\0"+
                b"".join(name.encode()+b"\0"+p[1].encode()+b"\0" for name,p in mpins.items()))
        init=elf(2048,tokens);ip=root/"init";rp=root/"repeat";private(ip,init);private(rp,init)
        cp=root/"contract.h";private(cp,contract)
        qr=root/"qualification.json"
        report_obj=dict(schema="oneli-indicator-local-qualification-v1",status="PASS",release=REL,kernel=d.KERNEL,
            producer=d.PRODUCER_ID,source_commit="1"*40,qualification_handoff_commit="2"*40,observer_commit="3"*40,
            contract_sha256=pin(contract)[1],repeat_builds=2,standalone_executed=False,runtime_validated=False,
            output=dict(bytes=len(init),sha256=pin(init)[1]))
        report=enc(report_obj);private(qr,report)
        fixed=dict(d.FIXED,release=REL,producer_sha256=zp[1])
        q=dict(fixed,qualified_source_commit="1"*40,qualification_handoff_commit="2"*40,observer_commit="3"*40,
               contract_sha256=pin(contract)[1],qualification_report_sha256=pin(report)[1],
               init_bytes=len(init),init_sha256=pin(init)[1],descriptor_vid="0xabcd",descriptor_pid="0x1234",
               descriptor_product=product,descriptor_marker=marker)
        bp=root/"binding.json";private(bp,enc(q))
        expected=pin(enc(q))[1]
        old=elf(127,b"old")
        t=(b"Linux version "+v.RELEASE.encode()+b" fixture").ljust(8193,b"\0")
        def rows(i):return [ent("etc",mode=0o40755,ino=i)]+[ent(f"etc/f{x}",bytes([x])*(x+1),ino=i+x+1) for x in range(18)]
        a,z=rows(2),rows(100);trailer=ent("TRAILER!!!",mode=0)
        stockraw=b"".join(a[:7])+ent("init",old,0o100755)+b"".join(a[7:])+trailer
        template=pad(ent(".",mode=0o40755)+b"".join(z[:7])+ent("init",old,0o100755)+b"".join(z[7:])+trailer,512)
        tr=rd.compress(template)
        originals={v.STOCK:boot(b"not a kernel",rd.compress(stockraw),b"S"*4096),
                   v.VENDOR:vendor(),v.TEST5:boot(t,tr),"dtbo.img":b"not an overlay"}
        for name,data in originals.items():(root/name).write_bytes(data)
        stock=root/"stock.zip";stock.write_bytes(b"synthetic stock archive identity only")
        priv={name:pin(data) for name,data in originals.items()}
        for folder in ("one","two","reject","public"):(root/folder).mkdir(mode=0o700)
        (root/"public").chmod(0o755)
        def target(folder="one"):return root/folder/d.OUT
        def run(command="pack",folder="one",**kw):
            args=dict(binding=bp,binding_sha=expected,contract=cp,qualification_report=qr)
            args.update(kw)
            return d.process(command,root,stock,prod,ip,rp,md,AOSP,target(folder),**args)
        def bad(label,why,fn=None):
            reject(label,why,fn or (lambda:run(folder="reject")))
            assert not target("reject").exists()
        def fixture_producer(path):
            n.pinned_file(path,d.PRODUCER,"synthetic producer ZIP")
            with zipfile.ZipFile(path) as z:
                k=z.read("release/Image");d.check_kernel(k);return k
        with patch.multiple(d,RELEASE=REL,PRODUCER=zp,RELEASE_HASHES=hashes,IMAGE=pin(kernel),
                            IMAGE_HEADER=HEAD,DTB=pin(DT),DTB_OFFSET=OFF,MODULES=mpins,
                            CONFIG=hashes["kernel.config"],MODULE_ARCHIVE=hashes["modules.tar.zst"],
                            FIXED=fixed,BOUND_CONTRACT_SHA=pin(baseline)[1],producer=fixture_producer), \
             patch.multiple(rng,RELEASE=REL,IMAGE=pin(kernel),IMAGE_HEADER=HEAD,DTB=pin(DT),DTB_OFFSET=OFF), \
             patch.multiple(n,PRIVATE=priv,STOCK_ARCHIVE=pin(stock.read_bytes())), \
             patch.multiple(v,PINS={name:priv[name][1] for name in v.PINS},IMAGE=pin(t)[1]), \
             patch.multiple(r,TEST5_SIZE=len(t),TEST5_RAMDISK=len(tr),TEST5_OFFSET=4096+len(pad(t)),
                            TEST5_INIT=pin(old)[1],TEST5_MEMBERS=21,TEST5_METADATA=19):
            result=run();assert result==run("verify")==run(folder="two")
            saved=target()/v.OUTPUT;mf=target()/"manifest.json";image=saved.read_bytes();mbytes=mf.read_bytes()
            assert image==(target("two")/v.OUTPUT).read_bytes()
            assert result["unchanged_non_init_records"]==20 and result["added_records"]==4
            assert result["independent_unpack"]==result["independent_libarchive"]=="pass"
            assert result["accepted_inputs"]["qualification"]==q and not result["runtime_validated"]
            m=result["placement_model"];assert m["minimum_combined_bytes"]==m["generic_compressed_bytes"]+m["vendor_platform_bytes"]
            assert not m["actual_loaded_initrd_extent_known"] and not m["loader_addresses_known"]
            _,actual_kernel,ram,raw=v.split(image);assert actual_kernel==kernel
            oldrec,newrec=records(template),records(raw)
            assert len(newrec)==len(oldrec)+4 and archive_read(ram)==[(x[0],x[2]) for x in newrec[:-1]]
            for x,y in zip(oldrec[:-1],newrec):
                if x[0]=="init":assert y[2]==init and x[1][:54]+x[1][62:]==y[1][:54]+y[1][62:]
                else:assert x[3]==y[3]
            assert oldrec[-1][3]==newrec[-1][3]
            assert [x[0] for x in newrec[-5:-1]]==[d.ROOT]+[d.ROOT+"/"+m for m in mods]
            assert stat.S_IMODE(target().stat().st_mode)==0o700
            print("PASS synthetic combined pack/repeat/separate verify/AOSP/libarchive/20 unchanged records/4 additions")
            bad("unapproved binding digest","independently approved binding digest",lambda:run(folder="reject",binding_sha="0"*64))
            for label,updates,why in (
                ("old release",{"release":d.prior.RELEASE},"binding schema and fixed producer"),
                ("old kernel",{"kernel":d.prior.KERNEL},"binding schema and fixed producer"),
                ("old producer",{"producer_sha256":d.prior.PRODUCER[1]},"binding schema and fixed producer"),
                ("pending handoff",{"qualification_handoff_commit":d.BOUND_HANDOFF},"pending private qualification"),
                ("missing source",{"qualified_source_commit":""},"qualified source/review/observer commit"),
                ("missing observer",{"observer_commit":""},"qualified source/review/observer commit"),
                ("disabled init pin",{"init_sha256":d.DISABLED_INIT[1]},"enabled init pin"),
                ("old descriptor pin",{"init_sha256":d.previous.INIT[1]},"enabled init pin"),
                ("fixture VID",{"descriptor_vid":"0xffff"},"descriptor identity syntax"),
                ("stock VID",{"descriptor_vid":"0x22b8"},"stock Motorola identity"),
                ("old product",{"descriptor_product":d.previous.PRODUCT[:-2].decode()},"distinct enabled descriptor identity"),
                ("fixture marker",{"descriptor_marker":"N1_INDICATOR_DESCRIPTOR_FIXTURE_V1"},"distinct enabled descriptor identity"),
                ("wrong product",{"descriptor_product":"WRONG_SYNTHETIC_PRODUCT"},"private contract identity"),
                ("extra field",{"extra":"no"},"binding schema and fixed producer")):
                q2=dict(q,**updates);private(bp,enc(q2))
                bad(label,why,lambda:run(folder="reject",binding_sha=pin(enc(q2))[1]))
            duplicate=enc(q)[:-1]+b',"release":"other"}';private(bp,duplicate)
            bad("duplicate binding key","duplicate JSON key",lambda:run(folder="reject",binding_sha=pin(duplicate)[1]))
            private(bp,enc(q))
            private(cp,contract+b"\n")
            bad("contract digest","qualification input identity")
            q2=dict(q,contract_sha256=pin(cp.read_bytes())[1]);private(bp,enc(q2))
            bad("non-identity contract change","non-identity contract change",lambda:run(folder="reject",binding_sha=pin(enc(q2))[1]))
            private(cp,contract);private(bp,enc(q))
            private(qr,report+b"x");bad("qualification report digest","qualification input identity");private(qr,report)
            for key,value in (("release",d.prior.RELEASE),("observer_commit","4"*40),("repeat_builds",1),("runtime_validated",True)):
                altered=enc(dict(report_obj,**{key:value}));private(qr,altered)
                q2=dict(q,qualification_report_sha256=pin(altered)[1]);private(bp,enc(q2))
                bad("report "+key,"qualification report binding identity",lambda:run(folder="reject",binding_sha=pin(enc(q2))[1]))
            private(qr,report);private(bp,enc(q))
            private(rp,init+b"x");bad("repeat mismatch","independent repeat build bytes");private(rp,init)
            rp.unlink();rp.hardlink_to(ip);bad("repeat hardlink","private regular single-link input");rp.unlink();private(rp,init)
            ip.chmod(0o644);bad("public init","private regular single-link input");ip.chmod(0o600)
            private(ip,init[:-1]+b"x");private(rp,ip.read_bytes());bad("init mismatch","qualified enabled indicator init");private(ip,init);private(rp,init)
            for label,payload,why in (
                ("missing LED marker",tokens.replace(d.IND_MARKER,b"missing"),"exclusive enabled and indicator markers"),
                ("duplicate LED marker",tokens+d.IND_MARKER+b"\0","exclusive enabled and indicator markers"),
                ("wrong new module hash",tokens.replace(mpins["libcomposite.ko"][1].encode(),b"0"*64),"indicator release/identity/module/LED markers"),
                ("old release in ELF",tokens+d.prior.RELEASE.encode()+b"\0","stale or forbidden init marker"),
                ("fixture marker in ELF",tokens+b"N1_INDICATOR_DESCRIPTOR_FIXTURE_V1\0","stale or forbidden init marker"),
                ("shell in ELF",tokens+b"/bin/sh\0","stale or forbidden init marker")):
                sample=elf(2048,payload);q2=dict(q,init_bytes=len(sample),init_sha256=pin(sample)[1])
                reject(label,why,lambda:d.check_init(sample,q2))
            for name,data in mods.items():
                f=md/name;f.write_bytes(data[:-1]+b"x");bad("module digest "+name,"descriptor module");f.write_bytes(data)
                f.unlink();bad("missing "+name,"exact module input names");f.write_bytes(data)
            (md/"extra").write_bytes(b"x");bad("extra module","exact module input names");(md/"extra").unlink()
            generic_rows=b"".join(x[3] for x in oldrec[:-1])
            for p in (d.ROOT,d.CFG,d.IND_SYS):
                reject("generic reserved "+p,"generic reserved path",lambda:d.check_base_paths(generic_rows+ent(p,mode=0o40755)+trailer,trailer))
                reject("vendor reserved "+p,"vendor reserved path",lambda:d.check_base_paths(template,ent(p,mode=0o40755)+trailer))
                reject("vendor alias "+p,"vendor link into reserved path",lambda:d.check_base_paths(template,ent("alias",("/"+p).encode(),0o120777)+trailer))
            reject("extra opener","extra generic executable",lambda:d.check_base_paths(generic_rows+ent("opener",b"dummy",0o100755)+trailer,trailer))
            for f in (stock,prod):
                before=f.read_bytes();f.write_bytes(bytes([before[0]^1])+before[1:])
                bad("changed archive "+f.name,"digest");f.write_bytes(before)
            bad("public output parent","private output parent",lambda:run(folder="public"))
            reject("existing output","fresh output",lambda:run())
            rawrows=[x[3] for x in newrec]
            for label,rr in (
                ("missing module",rawrows[:-2]+rawrows[-1:]),
                ("extra LED mountpoint",rawrows[:-1]+[ent(d.IND_SYS,mode=0o40755)]+rawrows[-1:]),
                ("extra opener",rawrows[:-1]+[ent("opener",b"bad",0o100755)]+rawrows[-1:]),
                ("changed original",[rawrows[0][:6]+b"00000099"+rawrows[0][14:]]+rawrows[1:])):
                mutated=pad(b"".join(rr),512)
                reject(label,"unchanged record bytes" if label=="changed original" else "archive member count",
                       lambda:d.verify_records(template,mutated,init,mods))
                ram2=rd.compress(mutated)
                saved.write_bytes(v.header(originals[v.STOCK],kernel,ram2)+pad(kernel)+pad(ram2))
                reject("saved "+label,"kernel or newc content changed",lambda:run("verify"));saved.write_bytes(image)
            saved.write_bytes(image[:44]+b"X"+image[45:]);reject("saved header","header",lambda:run("verify"));saved.write_bytes(image)
            mf.write_text("{}");reject("saved manifest","saved manifest verification",lambda:run("verify"));mf.write_bytes(mbytes)
            assert run("verify")==result
            assert all((root/name).read_bytes()==data for name,data in originals.items())
        # CLI cannot supply arbitrary producer/init pin overrides, and synthetic
        # production invocation cannot succeed even with its own digest.
        cmd=[sys.executable,str(Path(d.__file__)),"pack","--inputs",str(root),
             "--stock-archive",str(stock),"--producer",str(prod),"--init",str(ip),
             "--init-repeat",str(rp),"--modules",str(md),"--aosp",str(AOSP),"--out",str(target("reject")),
             "--binding",str(bp),"--binding-sha256",expected,"--contract",str(cp),"--qualification-report",str(qr)]
        for label,extra,code in (("synthetic under production pins",[],1),("pin override",["--init-sha256","bad"],2),
                                 ("identity override",["--vid","0x1234"],2)):
            p=subprocess.run(cmd+extra,capture_output=True,text=True)
            assert p.returncode==code and not p.stdout and not target("reject").exists()
            count+=1;print("PASS reject CLI",label)
    assert original==(d.PRODUCER,dict(d.MODULES),dict(d.RELEASE_HASHES),dict(n.PRIVATE))
    print(f"PASS {count} RNG512 combined rejection controls; synthetic fixtures removed; prior pins unchanged")
if __name__=="__main__":main()
