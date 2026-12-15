#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Audit exact retained public producer and QEMU text. No kernel/module run."""
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
REL="7.3.0-rc6-g25d4c756069c"
KERNEL="25d4c756069c175c5bb37905d8a713cb826f741d"
PROJECT="46994d70778bcca5a28fec7d4eefa124c3e1a45c"
ARCHIVE="7a05af79cda90dd35f5e9d3be8e80f6e850d7836bb0c9337627b4d5f2ebb3b48"
QEMU="89a27dc7f7365fadd19e9f452037b2a80425b14312e3b9356ba5b3c0daedfb32"
RELEASE={
    "Image":"0afa6b10e1518114404dac3d40963ba4e520eef48dbac0adf352d49c3204231f",
    "Module.symvers":"2b6d7c6e2b419ab4c503211d802fd978e35f9e48793d2851c4167e4234ae1481",
    "System.map":"563c5822b2e613c6d7980e1c4440085ba35db1ad0172b8d7661377693945b021",
    "kernel.config":"fa8dec989096c3b630b7a16184f379eed128ea9d283b2ade7321dbc8dc6cfd01",
    "kernel.release":"36325ed7912c74d8b0a4f13bdf37c6e4cd06627e8545894ca264a2f15ec58ad8",
    "modules.builtin":"9c34ce2ca118af31dc78096426348ae1a6c4fb2aa58948394ac72e4e5f6a58a9",
    "modules.builtin.modinfo":"82e47bfd647effc5b6aa170018b49abd267501143842ddd16154d23cb5ad2330",
    "modules.order":"24fcc6a9f6f92547123c1e6f1ac10a8b38235c4f3a77d57796ba1a3a4a49c4e2",
    "modules.tar.zst":"307080f3768e049ac7252d7bdb6ff5cb9c4199c7c5925a03dab462b62b946109",
    "sm8475-motorola-oneli.dtb":"a1aa0efbb7502860d7b52b111cd960923ea6d02045ebef13491c0ee6458d8174",
    "source-identity.txt":"af5b054a19a96e9fcc333f4c881002d7886d53c9b472971742a2edfdd67d0d23"}
G="kernel/drivers/usb/gadget/"
FILES=[G+"libcomposite.ko",G+"function/u_serial.ko",G+"function/usb_f_acm.ko"]
DEPS=[[],[FILES[0]],[FILES[1],FILES[0]]]
PINS=[(90744,"b0c6927800033f87285f1e4faca102bcac111ddae18eea646154b1318d831d1b"),
      (25480,"2732905f9c3eb54a2de78d19fedc2b4977fbed068032cf7f312abe4c2d58f8b5"),
      (16512,"40515d6cf40154baab27aa6b91102570dedc6ba9ea8af08594ad6e71c3c44525")]
DEP_SHA="06a55c423f0516c54e9e48e27632304d5710f737c304f4d9c7ba20361ac22732"
TUPLES=[("identity",4,1,0,0),("bad-ddr",9,1,3,0),("active-offline",9,1,4,0),
        ("bad-chosen",6,1,0,3),("bad-key",6,1,0,2),("bad-console",6,1,0,7),
        ("bad-type",5,1,0,0),("bad-child",6,1,0,1),("bad-root-meta",6,1,0,2),
        ("selected",1,1,0,0),("selected-meta",1,1,0,0),("selected-rng512",1,1,0,0),("bad-rng513",6,1,0,11)]
def sha(b):return hashlib.sha256(b).hexdigest()
def zipcheck(path,digest,count):
    assert sha(path.read_bytes())==digest
    z=zipfile.ZipFile(path)
    assert len(z.namelist())==len(set(z.namelist())) and (count is None or len(z.namelist())==count) and z.testzip() is None
    return z
def nodes(b):
    magic,total,p,strings,_,version,last,_,ss,sz=struct.unpack_from(">10I",b)
    assert magic==0xd00dfeed and total==len(b) and version==17 and last<=17
    stop=p+sz;assert stop<=total and strings+ss<=total
    stack=[];tree={};ended=False
    while p<stop:
        tag=struct.unpack_from(">I",b,p)[0];p+=4
        if tag==1:
            end=b.index(b"\0",p,stop);name=b[p:end].decode("ascii")
            assert (not stack and not name) or (stack and name and "/" not in name)
            stack.append(name);p=(end+4)&~3;path="/".join(stack) or "/"
            assert path not in tree;tree[path]={}
        elif tag==2:
            assert stack;stack.pop()
        elif tag==3:
            n,k=struct.unpack_from(">II",b,p);p+=8
            assert stack and k<ss and p+n<=stop
            key=b[strings+k:b.index(b"\0",strings+k,strings+ss)].decode("ascii")
            props=tree["/".join(stack) or "/"];assert key not in props
            props[key]=b[p:p+n];p=(p+n+3)&~3
        elif tag==4:pass
        elif tag==9:
            assert not stack;ended=True;break
        else:raise ValueError("invalid FDT tag")
    assert ended
    return tree
def check_dt(b):
    t=nodes(b);ctl="/soc@0/spmi@c400000/pmic@2/led-controller@ee00";led=ctl+"/led-0"
    u32=lambda x:struct.pack(">I",x)
    assert t["/"]["compatible"]==b"motorola,oneli\0qcom,sm8475\0"
    assert t[ctl]=={"compatible":b"qcom,pm8350c-flash-led\0qcom,spmi-flash-led\0",
                   "reg":u32(0xee00),"status":b"okay\0"}
    assert t[led]=={"function":b"flash\0","color":u32(0),"led-sources":u32(1),
                   "led-max-microamp":u32(5000),"flash-max-microamp":u32(100000),
                   "flash-max-timeout-us":u32(100000)}
    assert [k for k in t if k.startswith(ctl+"/")]==[led]
    usb=t["/soc@0/usb@a600000"]
    for k,v in {"compatible":b"qcom,sm8450-dwc3\0qcom,snps-dwc3\0",
        "reg":bytes.fromhex("000000000a60000000000000000fc100"),"status":b"okay\0",
        "dr_mode":b"peripheral\0","maximum-speed":b"high-speed\0"}.items():
        assert usb[k]==v,k
    return dict(nodes=len(t),controller=ctl,child=led,properties={k:v.hex() for k,v in t[led].items()})
def audit(archive,qemu,out,evidence):
    pins=re.findall(r'\{"([^"]+\.ko)",(\d+),"([0-9a-f]{64})"\}',
                    (ROOT/"userspace/n1-indicator/contract.h").read_text())
    assert pins==[(Path(f).name,str(n),h) for f,(n,h) in zip(FILES,PINS)]
    assert (ROOT/"userspace/n1-indicator/kernel.release").read_bytes()==(REL+"\n").encode()
    with zipcheck(archive,ARCHIVE,None) as z:
        archive_members=len(z.namelist())
        rows=z.read("release/SHA256SUMS").decode().splitlines()
        assert len(rows)==len(RELEASE)
        got={}
        for line in rows:
            h,n=line.split()
            assert n.startswith("./") and n[2:] in RELEASE and n[2:] not in got
            got[n[2:]]=h;assert sha(z.read("release/"+n[2:]))==h
        assert got==RELEASE
        log_rows=z.read("evidence/log-hashes.txt").decode().splitlines()
        assert log_rows and len({l.split()[1] for l in log_rows})==len(log_rows)
        for row in log_rows:
            h,n=row.split();assert sha(z.read(n))==h
        assert z.read("release/kernel.release")== (REL+"\n").encode()
        assert z.read("evidence/kernel-sha.txt")== (KERNEL+"\n").encode()
        assert z.read("evidence/project-sha.txt")== (PROJECT+"\n").encode()
        assert f"kernel={KERNEL}\n" in z.read("release/source-identity.txt").decode()
        cfg=set(z.read("release/kernel.config").decode().splitlines())
        wanted=("CONFIG_LEDS_CLASS=y","CONFIG_LEDS_CLASS_FLASH=y","CONFIG_LEDS_QCOM_FLASH=y",
            "CONFIG_LEDS_TRIGGERS=y","CONFIG_NAMESPACES=y","CONFIG_NET_NS=y","CONFIG_SYSFS=y",
            "# CONFIG_V4L2_FLASH_LED_CLASS is not set","CONFIG_CONFIGFS_FS=y","CONFIG_USB_GADGET=y",
            "CONFIG_TTY=y","CONFIG_USB_LIBCOMPOSITE=m","CONFIG_USB_U_SERIAL=m","CONFIG_USB_F_ACM=m",
            "CONFIG_USB_CONFIGFS=m","CONFIG_USB_CONFIGFS_ACM=y","# CONFIG_U_SERIAL_CONSOLE is not set",
            "# CONFIG_USB_G_SERIAL is not set","# CONFIG_MODULE_SIG is not set","# CONFIG_MODVERSIONS is not set")
        assert set(wanted)<=cfg
        builtin=set(z.read("release/modules.builtin").decode().splitlines())
        assert {"kernel/drivers/leds/led-class-flash.ko","kernel/drivers/leds/flash/leds-qcom-flash.ko",
                "kernel/drivers/mfd/qcom-spmi-pmic.ko"}<=builtin
        assert not builtin.intersection(FILES)
        syms={l.split()[-1] for l in z.read("release/System.map").decode().splitlines() if l.strip()}
        assert {"qcom_flash_led_probe","qcom_flash_strobe_set","qcom_flash_led_brightness_set",
                "flash_strobe_store","led_classdev_flash_register_ext","qcom_flash_led_driver_init","leds_init"}<=syms
        assert sum(bool(re.fullmatch(r"__initcall__kmod_leds_qcom_flash__\d+_\d+_qcom_flash_led_driver_init6",s)) for s in syms)==1
        assert sum(bool(re.fullmatch(r"__initcall__kmod_led_class__\d+_\d+_leds_init4",s)) for s in syms)==1
        VMLINUX_SHA=z.read("evidence/vmlinux-sha256.txt").decode().split()[0]
        assert re.fullmatch("[0-9a-f]{64}",VMLINUX_SHA)
        # Stream the decompressed linked backing to a digest; never run it.
        with tempfile.TemporaryFile() as f:
            f.write(z.read("evidence/vmlinux.zst"));f.seek(0)
            with subprocess.Popen(["zstd","-dc"],stdin=f,stdout=subprocess.PIPE) as proc:
                h=hashlib.sha256();size=0
                while chunk:=proc.stdout.read(1024*1024):
                    h.update(chunk);size+=len(chunk)
                assert proc.wait(timeout=90)==0 and h.hexdigest()==VMLINUX_SHA
        dt=check_dt(z.read("release/sm8475-motorola-oneli.dtb"))
        assert sha(z.read("release/sm8475-motorola-oneli.dtb"))==RELEASE["sm8475-motorola-oneli.dtb"]
        assert z.read("evidence/n1-link.log").startswith(b"PASS N1 reason backing")
        assert z.read("evidence/site-link.log").startswith(b"PASS CHOSEN site backing")
        symvers={}
        for l in z.read("release/Module.symvers").decode().splitlines():
            a=l.split();assert len(a)>=3 and a[1] not in symvers;symvers[a[1]]=a[2]
        raw=subprocess.check_output(["zstd","-dc"],input=z.read("release/modules.tar.zst"),timeout=90)
    prefix="lib/modules/"+REL+"/"
    result=[];allowed={"vmlinux"};defined=set()
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        members=t.getmembers();assert len(members)==len({m.name for m in members})==1522
        def read(name):
            m=t.getmember(prefix+name);assert m.isfile();return t.extractfile(m).read()
        dep=read("modules.dep");assert sha(dep)==DEP_SHA
        graph={}
        for l in dep.decode().splitlines():
            k,v=l.split(":",1);assert k not in graph;graph[k]=v.split()
        out.mkdir(parents=True,exist_ok=False)
        for i,rel in enumerate(FILES):
            n,h=PINS[i];name=Path(rel).name;b=read(rel)
            assert graph[rel]==DEPS[i] and len(b)==n and sha(b)==h
            assert b[:7]==b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH",b,16)==(1,183)
            tokens=b.split(b"\0");assert ("name="+name[:-3]).encode() in tokens
            assert ("vermagic="+REL+" SMP preempt mod_unload aarch64").encode() in tokens
            assert ("depends="+",".join(Path(d).stem for d in DEPS[i])).encode() in tokens
            p=out/name;p.write_bytes(b) # disposable fixture byte input only
            undef=set();defs=set()
            for l in subprocess.check_output(["readelf","-Ws",str(p)],text=True,timeout=15).splitlines():
                a=l.split()
                if len(a)>=8 and a[0].endswith(":") and a[4]=="GLOBAL":
                    (undef if a[6]=="UND" else defs).add(a[7])
            assert len(undef)==(69,51,35)[i]
            for sym in undef:
                owner=symvers.get(sym);assert owner in allowed,(name,sym,owner)
                if owner!="vmlinux":assert sym in defined,(name,sym)
            allowed.add(rel.removeprefix("kernel/").removesuffix(".ko"));defined.update(defs)
            result.append(dict(path=prefix+rel,bytes=n,sha256=h,dependencies=DEPS[i],
                strong_imports=len(undef),export_owners=sorted({symvers[s] for s in undef})))
    with zipcheck(qemu,QEMU,3) as z:
        records=json.loads(z.read("qemu/results.json"))
        assert [(x["case"],x["status"],x["valid"],x["reason"],x["site"]) for x in records]==TUPLES
        for i,row in enumerate(records):
            assert row["exact_x0_readback"] is True
            selected=row["status"]==1
            assert row["selected_early_only"] is selected
            if selected:assert row["seed_retirement_exact"] is True
            else:assert row["guest_rc"]==0 and row["source_unchanged"] is True
        assert records[11]["rng_bytes_preserved"]==512
        qh=sha(z.read("qemu/results.json"))
        assert z.read("qemu.log").endswith(b"PASS RNG-compatible candidate representative same-boot fallback and selected early returns\n")
    evidence.write_text(json.dumps(dict(release=REL,kernel=KERNEL,project=PROJECT,archive_sha256=ARCHIVE,
        archive_members=archive_members,manifest=RELEASE,log_hashes=len(log_rows),vmlinux_sha256=VMLINUX_SHA,
        vmlinux_bytes=size,config=list(wanted),dt=dt,modules=result,modules_dep_sha256=DEP_SHA,
        qemu_archive_sha256=QEMU,qemu_results_sha256=qh,qemu_tuples=TUPLES,
        scope="retained bytes only; selected PI early-only, no actual native LED or USB probe"),indent=2)+"\n")
    print(f"PASS exact {archive_members}-member producer, 11 release and {len(log_rows)} log hashes, linked backing, DT, three modules, 13 QEMU tuples")
if __name__=="__main__":
    audit(*map(Path,sys.argv[1:]))
