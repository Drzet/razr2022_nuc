#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exact TLMM-corrected native indicator, owner-local pack and independent verify.

Derived from immutable descriptor packager ce6ee82948b256dcf486fe1ae1fbd812804b070b.
Use the single retained ordinary qualified executable and exact reviewed
binding/report; the two repeat build results are recorded in CI evidence. No device or USB operations.
"""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import stat
import struct
import sys
from types import MappingProxyType

import package_oneli_chosen_discard as base
import package_oneli_descriptor as previous

n, v, rd, require = base.n1, base.v, base.rd, base.require
import zipfile
import package_oneli_rng512_combined as prior
import oneli_rng512_producer as rng

RELEASE="7.3.0-rc6-uartdiag-gc16cf8c8efab"
KERNEL="c16cf8c8efab18142f931a9f703bf5281098691a"
PROJECT="b742cbf584185e0eb76d54f70b13690b07c12a33"
BASE_KERNEL="839fbb81db1098250bc4d43c22cd103a0c754487"
PRODUCER_ID=17033697085
PRODUCER=(31246660,"1a5213640604018e86a851ca18a2ce5a4657320124105ace8e1e6accf9c9ad86")
IMAGE=(37095936,"2ca30cc3bf34cc8cdc745e43e0d88adfc90f917b5e03a8ea1fd8ba3ead701287")
IMAGE_HEADER=(0,37814272,10)
DTB=(108940,"ec9051c0b68e491cd5a7eb46c1102f64a3cc7c6eef7cb7474e4b902dae71036e")
DTB_OFFSET=0x18e8000
CONFIG="f53a66c9e099f74f0286ad875a15fc0863803fe75d0f6a4a3c3a8c5986098710"
RELEASE_HASHES=MappingProxyType({
    "Image":IMAGE[1],
    "Module.symvers":"9c854ab9045259cd903d5513f6b14dd1d25f5ddd2703d55ef38839c1d0122c12",
    "System.map":"ca7271432066ef05c290a457d76f5c7bc30deed25f62a30cd91faae6c37e7cae",
    "kernel.config":CONFIG,
    "kernel.release":"c865012d70037eb3eca586ca7b185f54c1ccc4e44c0fcd50abe0ead4e244dd98",
    "modules.builtin":"7a15a412170240d3f851daf7be26eb210bb1ab67f8addad97235127c059a8fc1",
    "modules.builtin.modinfo":"c6f60de3adb57e7b5159e3d12c43e8128da3ff42848166ff3ca102b4bd604fd8",
    "modules.order":"4bd4a6759716d107cf69eaacd1d7307278c6b13cec5ca57835b663475e660ddf",
    "modules.tar.zst":"2df6c893ea574b8f92a813405053674cc9d625e16b20a18724ec30b74ed31c72",
    "sm8475-motorola-oneli.dtb":DTB[1],
    "source-identity.txt":"f644b25aceb16c427300f9cb5378bed979d7f610e5f414b3c7951212ea3f08a4"})
QUALIFICATION_SOURCE = "ebd5877d3047b2b028d8ed660757d57467ba9eed"
QUALIFICATION_REVIEW = "e4b3185cc62f7d9a2b0fa952572818236bd148a0"
BINDING_SHA = "aa47a8d3948527a2459bd78993c2ca471fc721b1c4f20b1db04b8ee70003b31e"
CONTRACT_SHA = "47c4d52a9b52e00e4dd218cd635cce56d2f2ef8182c64001e72679b5fe09d338"
REPORT_SHA = "371e41ee3469e073dd051fa10fd54407d0de543a7a842c22cf94a6634539a08b"
INIT = (707224,"c7fa95efa23328009d22bb9c31b9b233d0cc3d1878936d4fa5ded98076dda0fe")
BOUND_HANDOFF = "5c593dfaf177064a3f1cf0504336795e213e759b"
BOUND_SOURCE = "f1b7b8b6dabf8f0d4d21e80f15e29f3b7aa66126"
BOUND_CONTRACT_SHA = "a83156359dad3fa57e8396874a295d13b3df041d6b2333866179fcb9a96d49cb"
DISABLED_INIT = (707224,"75d2882a255bb8a9a40aceb305ba354f99d4225cddcc2499c003245b9eb15063")
IND_MARKER = b"N1_NATIVE_INDICATOR_25D4C756_V1"
ROOT = "oneli-descriptor-modules"
CFG = "oneli-descriptor-cfg"
IND_SYS = "oneli-indicator-sys"
OUT = "oneli-tlmm-indicator-combined"
MODULES = MappingProxyType({
    "libcomposite.ko": (90752, "665b6bf89ac5a087b2cec5abf918a429accdf490c918e6ba98116a1e6a2b3d80"),
    "u_serial.ko": (25496, "c36dd490233eee01a90c25ad7b263f769b8eae3ca19b0942a3e66d756bd8a0a8"),
    "usb_f_acm.ko": (16520, "1feedd12761c66a8a7af0dab2f8df16cd21a352a73b1fd8cb6a8d5519ffba724"),
})
MODULE_ARCHIVE = RELEASE_HASHES["modules.tar.zst"]
BASE_BLOB = "29f11a988b5583f52579077f11d01e4753276bc5"
BASE_SHA = "8cc7ec29f6fd8bc3ab01e68badaa9fa2215f2ece170ab1c3e9415920d495e07c"
PREVIOUS_BLOB = "b8317b18bfd0502a18eb15f4c430264e7ca02f80"
SCHEMA = "oneli-uart-indicator-owner-binding-v1"
FIXED = dict(schema=SCHEMA, release=RELEASE, kernel=KERNEL,
             producer_sha256=PRODUCER[1], bound_handoff=BOUND_HANDOFF)
BIND_FIELDS = set(FIXED) | {
    "qualified_source_commit", "qualification_handoff_commit", "observer_commit",
    "contract_sha256", "qualification_report_sha256", "init_bytes", "init_sha256",
    "descriptor_vid", "descriptor_pid", "descriptor_product", "descriptor_marker",
}
def unique_json(data):
    def pairs(rows):
        obj={}
        for k,val in rows:
            require(k not in obj,"duplicate JSON key")
            obj[k]=val
        return obj
    return json.loads(data,object_pairs_hook=pairs)

def read_private(path,cap):
    st=path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and
            not st.st_mode&0o077 and 0<st.st_size<=cap,"private regular single-link input")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        require((s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_nlink)==
                (st.st_dev,st.st_ino,st.st_size,st.st_mode,st.st_nlink),"private input changed")
        data=f.read(st.st_size+1)
    require(len(data)==st.st_size,"private input size changed")
    return data

PRIOR_INIT_SHA="d1317a3c3ae896f5ca18f2689e387f0cb8969e2b4699390f2d236ae496ef96d7"
PRIOR_REPORT_SHA="ddf6f06cd925acad8de83831ee90d8468de140bd36e6e25bb10f9b12db83f248"

def validate_binding(raw,expected_sha,contract,report):
    require(all(x is not None for x in (QUALIFICATION_SOURCE, QUALIFICATION_REVIEW,
        BINDING_SHA, CONTRACT_SHA, REPORT_SHA, INIT, BOUND_HANDOFF, BOUND_SOURCE,
        BOUND_CONTRACT_SHA, DISABLED_INIT, SCHEMA)), "TLMM consumer qualification pending")
    require(re.fullmatch(r"[0-9a-f]{64}",expected_sha) is not None and
            v.sha(raw)==expected_sha,"independently approved binding digest")
    q=unique_json(raw)
    require(type(q) is dict and set(q)==BIND_FIELDS and all(q[k]==x for k,x in FIXED.items()),
            "binding schema and fixed producer")
    for key in ("qualified_source_commit","qualification_handoff_commit","observer_commit"):
        require(type(q[key]) is str and re.fullmatch(r"[0-9a-f]{40}",q[key]) and
                q[key]!="0"*40,"qualified source/review/observer commit")
    require(q["qualification_handoff_commit"] not in (BOUND_HANDOFF,BOUND_SOURCE),
            "pending private qualification")
    for key in ("contract_sha256","qualification_report_sha256","init_sha256"):
        require(type(q[key]) is str and re.fullmatch(r"[0-9a-f]{64}",q[key]) and
                q[key]!="0"*64,"binding digest syntax")
    require(type(q["init_bytes"]) is int and 64<=q["init_bytes"]<=16<<20 and
            q["init_sha256"] not in (DISABLED_INIT[1],previous.INIT[1],
            "d1317a3c3ae896f5ca18f2689e387f0cb8969e2b4699390f2d236ae496ef96d7",
            "4b0b17a6425d9c7c6a34c42043850f104689e6f5b6c11246810b673e9c48d8b0"),"enabled init pin")
    require(v.sha(contract)==q["contract_sha256"] and
            v.sha(report)==q["qualification_report_sha256"],"qualification input identity")
    for key in ("descriptor_vid","descriptor_pid"):
        require(type(q[key]) is str and re.fullmatch(r"0x[0-9a-f]{4}",q[key]) and
                q[key] not in ("0x0000","0xffff","0xfffe"),"descriptor identity syntax")
    require(q["descriptor_vid"]!="0x22b8","stock Motorola identity prohibited")
    for key in ("descriptor_product","descriptor_marker"):
        require(type(q[key]) is str and re.fullmatch(r"[A-Za-z0-9_-]{8,100}",q[key]) and
                "FIXTURE" not in q[key] and "PENDING" not in q[key] and
                q[key].encode() not in (previous.MARKER,previous.PRODUCT[:-2],IND_MARKER),
                "distinct enabled descriptor identity")
    require(q["descriptor_product"]!=q["descriptor_marker"],"distinct marker and product")
    # Permit only reviewed identity substitutions to the accepted bound contract.
    # If Userspace 5 needs ANY other contract change, STOP for a new review/pin.
    substitutions={
        "DESCRIPTOR_LAB_APPROVED":("1","0"),
        "DESC_VID":('"'+q["descriptor_vid"]+'"','"0xffff"'),
        "DESC_PID":('"'+q["descriptor_pid"]+'"','"0xfffe"'),
        "DESC_PRODUCT":('"'+q["descriptor_product"]+'"','"ONELI_NATIVE_INDICATOR_FIXTURE_V1"'),
        "DESC_MARKER":('"'+q["descriptor_marker"]+'"','"N1_INDICATOR_DESCRIPTOR_FIXTURE_V1"'),
    }
    normalized=contract
    for name,(actual,baseline) in substitutions.items():
        a=("#define "+name+" "+actual+"\n").encode()
        b=("#define "+name+" "+baseline+"\n").encode()
        require(normalized.count(a)==1,"private contract identity "+name)
        normalized=normalized.replace(a,b,1)
    require(v.sha(normalized)==BOUND_CONTRACT_SHA,"non-identity contract change")
    require(expected_sha==BINDING_SHA and q["contract_sha256"]==CONTRACT_SHA and
            q["qualification_report_sha256"]==REPORT_SHA and
            (q["init_bytes"],q["init_sha256"])==INIT and
            q["qualified_source_commit"]==q["observer_commit"]==QUALIFICATION_SOURCE and
            q["qualification_handoff_commit"]==QUALIFICATION_REVIEW,
            "exact retained TLMM qualification identity")
    r=unique_json(report)
    require(type(r) is dict and r.get("status")=="PASS" and
            r.get("schema")=="oneli-indicator-local-qualification-v1" and
            r.get("release")==RELEASE and r.get("kernel")==KERNEL and r.get("producer")==PRODUCER_ID and
            r.get("source_commit")==q["qualified_source_commit"] and
            r.get("qualification_handoff_commit")==q["qualification_handoff_commit"] and
            r.get("observer_commit")==q["observer_commit"] and
            r.get("contract_sha256")==q["contract_sha256"] and
            r.get("repeat_builds")==2 and r.get("changed_inputs_only") is True and
            r.get("prior_qualification")==dict(artifact=17012731971, init_sha256=PRIOR_INIT_SHA,
                modes=["host","sanitizer","arm64"], report_sha256=PRIOR_REPORT_SHA,
                run=49823511930, wrapped_cases_per_mode=732) and
            r.get("wrapped",{}).get("modes",{}).get("arm64",{}).get("cases")==22 and
            r.get("wrapped",{}).get("real_backend_executed") is False and
            r.get("standalone_executed") is False and
            r.get("runtime_validated") is False and
            type(r.get("output")) is dict and
            r["output"].get("normalized_prior_sha256")==PRIOR_INIT_SHA and
            r["output"].get("bytes")==q["init_bytes"] and r["output"].get("sha256")==q["init_sha256"],
            "qualification report binding identity")
    return q

def check_kernel(k):
    n.pinned_bytes(k,IMAGE,"TLMM Image")
    require(k[56:60]==b"ARM\x64" and struct.unpack_from("<QQQ",k,8)==IMAGE_HEADER,"ARM64 header")
    require(b"Linux version "+RELEASE.encode()+b" " in k,"TLMM release")
    dtb=k[DTB_OFFSET:DTB_OFFSET+DTB[0]]
    n.pinned_bytes(dtb,DTB,"TLMM embedded DTB")
    require(k.count(dtb)==1,"template multiplicity")

def producer(path):
    n.pinned_file(path,PRODUCER,"TLMM producer ZIP")
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and z.testzip() is None and
                all(not x.startswith("/") and ".." not in Path(x).parts for x in names),"ZIP members/CRC")
        require(set(names)==set(RELEASE_HASHES)|{"SHA256SUMS"}, "exact flat TLMM producer members")
        raw=z.read("SHA256SUMS").decode("ascii").splitlines()
        got={line.split()[1].removeprefix("./"):line.split()[0] for line in raw}
        require(len(raw)==11 and got==RELEASE_HASHES,"TLMM release manifest")
        for name,digest in got.items():
            require(v.sha(z.read(""+name))==digest,"TLMM release member "+name)
        require(z.read("kernel.release")== (RELEASE+"\n").encode() and
                z.read("source-identity.txt")==f"project={PROJECT}\nkernel={KERNEL}\nbase={BASE_KERNEL}\n".encode(),"TLMM source/release")
        k=z.read("Image");check_kernel(k)
        require(k[DTB_OFFSET:DTB_OFFSET+DTB[0]]==z.read("sm8475-motorola-oneli.dtb"),"embedded template")
        symbols={row[2]:int(row[0],16) for row in (line.split() for line in z.read("System.map").decode("ascii").splitlines()) if len(row)==3 and row[2] in ("_text","_end")}
        require(set(symbols)=={"_text","_end"} and symbols["_end"]-symbols["_text"]==0x2410000,"accepted replay linked span")
        return k

def check_init(data,q):
    n.pinned_bytes(data,(q["init_bytes"],q["init_sha256"]),"qualified enabled indicator init")
    rd.static_init(data)
    marker=q["descriptor_marker"].encode()
    product=q["descriptor_product"].encode()+b"\n\0"
    require(all(x in data for x in (
        RELEASE.encode()+b"\0", b"oneli_fdt_status\0", b"oneli_fdt_reason\0", b"oneli_fdt_site\0",
        product, q["descriptor_vid"].encode()+b"\n\0",q["descriptor_pid"].encode()+b"\n\0",
        ROOT.encode()+b"\0", IND_SYS.encode()+b"\0", b"white:flash\0",
        b"flash_brightness\0", b"flash_timeout\0", b"flash_strobe\0",
        *[x.encode()+b"\0" for x in MODULES],
        *[p[1].encode()+b"\0" for p in MODULES.values()],
    )), "indicator release/identity/module/LED markers")
    require(all(data.count(m)==1 and data.count(m+b"\0")==1 for m in (marker,IND_MARKER)),
            "exclusive enabled and indicator markers")
    require(not any(x in data for x in (
        b"N1_INDICATOR_DESCRIPTOR_FIXTURE_V1", b"ONELI_NATIVE_INDICATOR_FIXTURE_V1",
        b"N1_NATIVE_INDICATOR_PENDING_V1", b"N1_DISCARD_DESCRIPTOR_FIXTURE_V1",
        b"ONELI_NATIVE_DESCRIPTOR_V1", previous.MARKER, previous.PRODUCT,
        b"0xffff\n\0", b"0xfffe\n\0", b"/bin/sh", *base.MARKERS, base.RELEASE.encode(),
        n.RELEASE.encode(), base.old_loader.RELEASE.encode(), base.old_site.RELEASE.encode(),
        base.old_status.MARKER, *base.old_loader.MARKERS, *base.old_site.MARKERS,
        prior.RELEASE.encode(), prior.prior.RELEASE.encode(), prior.prior.IND_MARKER,
        b"7.3.0-rc6-g839fbb81db10", b"7.3.0-rc6-uartdiag-g839fbb81db10",
        b"N1_QEMU_CASE", b"n1-qemu-mismatched-release", b"N1Q FIXTURE",
    )), "stale or forbidden init marker")
    offset=struct.unpack_from("<Q",data,32)[0]
    stride,count=struct.unpack_from("<HH",data,54)
    for i in range(count):
        tag,flags=struct.unpack_from("<II",data,offset+i*stride)
        require(not ((tag==1 and flags&3==3) or
                     (tag==0x6474e551 and flags&1)),"writable executable load/stack")

def check_module(name,data):
    n.pinned_bytes(data, MODULES[name], "descriptor module "+name)
    require(data[:7]==b"\x7fELF\x02\x01\x01" and
            struct.unpack_from("<HH",data,16)==(1,183), "module ELF64 AArch64 ET_REL")
    tokens=data.split(b"\0")
    deps={"libcomposite.ko":"","u_serial.ko":"libcomposite",
          "usb_f_acm.ko":"u_serial,libcomposite"}
    require(all(x in tokens for x in (
        ("name="+name[:-3]).encode(),
        ("vermagic="+RELEASE+" SMP preempt mod_unload aarch64").encode(),
        ("depends="+deps[name]).encode(),
    )), "module metadata/dependencies")

def modules_from(directory):
    require(stat.S_ISDIR(directory.lstat().st_mode), "module input directory type")
    fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        require(set(os.listdir(fd))==set(MODULES), "exact module input names")
        result={}
        for name,pin in MODULES.items():
            f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
            with os.fdopen(f,"rb") as stream:
                s=os.fstat(stream.fileno())
                require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and
                        s.st_size==pin[0],"module input regular single-link size")
                data=stream.read(pin[0]+1)
            check_module(name,data)
            result[name]=data
        require(set(os.listdir(fd))==set(MODULES), "module input names changed")
        return result
    finally:
        os.close(fd)

def independent_records(raw):
    """Read raw newc boundaries independently of rd.parse/replace.
    Vendor may contain links/special nodes; never extract or follow any.
    """
    require(0<len(raw)<=rd.LIMIT,"newc independent limit")
    rows=[]; names=set(); pos=0
    while True:
        h=raw[pos:pos+110]
        require(len(h)==110 and re.fullmatch(rb"07070[12][0-9A-Fa-f]{104}",h),
                "independent newc header")
        fields=tuple(int(h[6+i*8:14+i*8],16) for i in range(13))
        size,ns=fields[6],fields[11]
        require(1<=ns<=4096,"independent newc name length")
        ne=pos+110+ns; body=(ne+3)&~3; end=(body+size+3)&~3
        require(end<=len(raw) and raw[ne-1:ne]==b"\0" and
                b"\0" not in raw[pos+110:ne-1] and not any(raw[ne:body]) and
                not any(raw[body+size:end]),"independent newc boundaries")
        name=raw[pos+110:ne-1].decode("ascii").removeprefix("./")
        data=raw[body:body+size]
        require(fields[12]==(sum(data)&0xffffffff if h[:6]==b"070702" else 0),
                "independent newc checksum")
        rows.append((name,fields,raw[pos:body],data,raw[pos:end]))
        pos=end
        if name=="TRAILER!!!":
            require(size==0 and not any(raw[pos:]),"independent newc trailer")
            return rows
        require(name=="." or (not name.startswith("/") and
                all(x not in ("",".","..") for x in name.split("/"))),
                "independent newc unsafe path")
        require(name not in names and len(names)<65536,"independent newc duplicate")
        names.add(name)

def reserved(name):
    return any(name==p or name.startswith(p+"/") for p in (ROOT,CFG,IND_SYS))

def check_base_paths(template,vendor_raw):
    generic=rd.parse(template)[0]
    require(not any(reserved(p) for p in generic),"generic reserved path exists")
    require(all(p=="init" or stat.S_ISDIR(m.mode) or
                (stat.S_ISREG(m.mode) and not m.mode&0o111 and
                 not m.payload(template).startswith((b"\x7fELF",b"#!")))
                for p,m in generic.items()),"extra generic executable/opener")
    # Stock partner digest plus accepted local reachability review is mandatory.
    # Recheck fresh namespaces on the entire vendor stream, including links;
    # exact identity means no new vendor executable or writer is introduced.
    vendor_rows=independent_records(vendor_raw)
    for name,fields,_,data,_ in vendor_rows[:-1]:
        require(not reserved(name) and name!="init","vendor reserved path/init")
        if stat.S_ISLNK(fields[1]):
            target=data.decode("ascii").rstrip("\0")
            resolved=posixpath.normpath(posixpath.join("/",posixpath.dirname(name),target)).lstrip("/")
            require(not reserved(resolved),"vendor link into reserved path")
    # Other existing vendor executables/aliases are not reclassified from
    # guessed names: they are covered by the exact stock digest and prior
    # coordinator local audit. No claim about live loader or firmware writes.

def record(name,mode,ino,data=b"",links=1):
    encoded=name.encode("ascii")+b"\0"
    fields=(ino,mode,0,0,links,0,len(data),0,0,0,0,len(encoded),0)
    h=b"070701"+b"".join(b"%08x"%x for x in fields)+encoded
    return h+bytes(-len(h)%4)+data+bytes(-len(data)%4)

def build_raw(template,init,modules,q):
    check_init(init,q)
    require(tuple(modules)==tuple(MODULES),"module order/names")
    for name,data in modules.items():
        check_module(name,data)
    updated=rd.replace(template,init)
    entries,end=rd.parse(updated)
    require(not any(reserved(p) for p in entries),"generic reserved path exists")
    # Writer inserts four records just before unchanged trailer.
    cursor=max((m.body+m.size+3)&~3 for m in entries.values())
    used={int(updated[m.start+6:m.start+14],16) for m in entries.values()}
    def next_ino():
        i=1
        while i in used:
            i+=1
        used.add(i)
        return i
    addition=record(ROOT,stat.S_IFDIR|0o700,next_ino(),links=2)
    for name,data in modules.items():
        addition+=record(ROOT+"/"+name,stat.S_IFREG|0o400,next_ino(),data)
    raw=updated[:cursor]+addition+updated[cursor:end]
    return raw+bytes(-len(raw)%512 if len(template)%512==0 else 0)

def verify_records(template,actual,init,modules):
    old,new=independent_records(template),independent_records(actual)
    require(len(new)==len(old)+4,"archive member count")
    require([x[0] for x in new]==[x[0] for x in old[:-1]]+
            [ROOT]+[ROOT+"/"+name for name in MODULES]+["TRAILER!!!"],
            "archive path/order delta")
    for a,b in zip(old[:-1],new):
        if a[0]=="init":
            require(a[2][:54]+a[2][62:]==b[2][:54]+b[2][62:] and
                    b[3]==init and a[3]!=b[3],"init-only size/body delta")
        else:
            require(a[4]==b[4],"unchanged record bytes")
    require(old[-1][4]==new[-1][4],"unchanged trailer")
    additions=new[len(old)-1:-1]
    used={x[1][0] for x in old[:-1]}
    for i,row in enumerate(additions):
        _,f,_,data,_=row
        expected=b"" if i==0 else modules[list(MODULES)[i-1]]
        mode=(stat.S_IFDIR|0o700) if i==0 else (stat.S_IFREG|0o400)
        require(f[0] not in used and f[0]!=0 and
                f[1:11]==(mode,0,0,2 if i==0 else 1,0,len(expected),0,0,0,0)
                and f[12]==0 and data==expected,"new record metadata/payload")
        used.add(f[0])
    # Canonical legacy padding (no extra zero pages).
    tail=sum(len(x[4]) for x in new)
    require(len(actual)==tail+(-tail%512 if len(template)%512==0 else 0),
            "newc trailing padding")
    return {"unchanged_non_init_records":len(old)-2,"added_records":4,
            "independent_record_validation":"pass"}

def independent_archive(ramdisk,expected):
    """Read actual LZ4/newc through the prior independently tested library."""
    lib=C.CDLL("libarchive.so.13")
    ptr=C.c_void_p
    for name,args,res in (
        ("archive_read_new",[],ptr),
        ("archive_read_support_filter_lz4",[ptr],C.c_int),
        ("archive_read_support_format_cpio",[ptr],C.c_int),
        ("archive_read_open_memory",[ptr,ptr,C.c_size_t],C.c_int),
        ("archive_read_next_header",[ptr,C.POINTER(ptr)],C.c_int),
        ("archive_entry_pathname",[ptr],C.c_char_p),
        ("archive_entry_mode",[ptr],C.c_uint),
        ("archive_read_data",[ptr,ptr,C.c_size_t],C.c_ssize_t),
        ("archive_read_free",[ptr],C.c_int),
    ):
        f=getattr(lib,name); f.argtypes=args; f.restype=res
    archive=lib.archive_read_new()
    require(bool(archive),"independent archive allocation")
    buf=C.create_string_buffer(ramdisk); chunk=C.create_string_buffer(65536)
    try:
        require(lib.archive_read_support_filter_lz4(archive)==0 and
                lib.archive_read_support_format_cpio(archive)==0 and
                lib.archive_read_open_memory(archive,buf,len(ramdisk))==0,
                "independent archive open")
        for name,fields,_,data,_ in expected[:-1]:
            e=ptr()
            require(lib.archive_read_next_header(archive,C.byref(e))==0 and
                    lib.archive_entry_pathname(e).decode("ascii").removeprefix("./")==name and
                    lib.archive_entry_mode(e)==fields[1],"independent archive member/mode")
            offset=0
            while True:
                size=lib.archive_read_data(archive,chunk,len(chunk))
                require(size>=0,"independent archive read")
                if size==0:
                    break
                require(offset+size<=len(data) and chunk.raw[:size]==data[offset:offset+size],
                        "independent archive payload")
                offset+=size
            require(offset==len(data),"independent archive payload length")
        e=ptr()
        require(lib.archive_read_next_header(archive,C.byref(e))==1,
                "independent archive unexpected member")
    finally:
        lib.archive_read_free(archive)

def verify_saved(data,stock,kernel,template,raw,init,modules,aosp):
    report=v.verify(data,stock,kernel,raw,aosp,
                    kernel_check=check_kernel,release=RELEASE)
    # Independent raw offsets, not the builder's split/layout calculation.
    ks,rs=struct.unpack_from("<II",data,8)
    ro=4096+((ks+4095)//4096)*4096
    end=ro+((rs+4095)//4096)*4096
    allowed=set(range(8,16))|set(range(1580,1584))
    require(len(data)==end and ks==len(kernel) and
            struct.unpack_from("<I",data,1580)[0]==0 and
            all(data[i]==stock[i] for i in range(4096) if i not in allowed) and
            data[4096:4096+ks]==kernel and not any(data[4096+ks:ro]) and
            not any(data[ro+rs:end]),"independent boot header/sections")
    actual=rd.decompress(data[ro:ro+rs])
    checks=verify_records(template,actual,init,modules)
    independent_archive(data[ro:ro+rs],independent_records(actual))
    checks["independent_libarchive"]="pass"
    report.pop("cmdline",None)
    return report,checks

def check_out(out,command):
    require(out.name==OUT,"descriptor output name")
    require(stat.S_ISDIR(out.parent.lstat().st_mode) and
            not out.parent.stat().st_mode&0o077,"private output parent")
    if command=="pack":
        require(not out.exists() and not out.is_symlink(),"fresh output required")
    else:
        require(stat.S_ISDIR(out.lstat().st_mode) and not out.stat().st_mode&0o077
                and {p.name for p in out.iterdir()}=={v.OUTPUT,"manifest.json"},
                "private saved directory contents")
        require(all(stat.S_ISREG(p.lstat().st_mode) and p.lstat().st_nlink==1
                    and not p.lstat().st_mode&0o077 for p in out.iterdir()),
                "private saved file type/mode")

def process(command,inputs,archive,producer_path,init_path,module_dir,aosp,out,
            binding,binding_sha,contract,qualification_report):
    require(command in ("pack","verify"),"operation")
    require(BINDING_SHA is not None, "TLMM consumer qualification pending")
    check_out(out,command)
    require(hashlib.sha1(("blob %d\0"%Path(prior.__file__).stat().st_size).encode()+Path(prior.__file__).read_bytes()).hexdigest()==
            "27f1219a740010241d81ccde859ef3ec908d14cf","prior combined wrapper identity")
    require(v.sha(Path(base.__file__).read_bytes())==BASE_SHA,"accepted wrapper identity")
    n.check_private(inputs,archive)
    prior_source=Path(previous.__file__).read_bytes()
    require(hashlib.sha1(("blob %d\0"%len(prior_source)).encode()+prior_source).hexdigest()==PREVIOUS_BLOB,
            "previous wrapper identity")
    q=validate_binding(read_private(binding,64<<10),binding_sha,read_private(contract,1<<20),
                       read_private(qualification_report,16<<20))
    init=read_private(init_path,16<<20)
    check_init(init,q)
    kernel=producer(producer_path)
    modules=modules_from(module_dir)
    reports,stock,_,template=v.audit(inputs)
    require(all(r["status"]=="matched" for r in reports.values()),"missing baseline")
    t=reports[v.TEST5]
    require(not t["stock_path_delta"] and not t["other_content_delta"],"stock/Test5 difference")
    base.ChosenDiscard.check_template(t)
    vendor=v.read(inputs/v.VENDOR)
    n.pinned_bytes(vendor,n.PRIVATE[v.VENDOR],"stock vendor partner")
    vr=reports[v.VENDOR]
    section=vr["sections"][0]
    rows=vr["ramdisk_table"]
    require(len(rows)==1 and rows[0]["type"]==1 and rows[0]["offset"]==0 and
            rows[0]["bytes"]==section["bytes"],"single complete PLATFORM fragment")
    check_base_paths(template,rd.decompress(vendor[section["offset"]:section["offset"]+section["bytes"]]))
    raw=build_raw(template,init,modules,q)
    verify_records(template,raw,init,modules)
    ramdisk=rd.compress(raw)
    data=v.header(stock,kernel,ramdisk)+v.padded(kernel,v.PAGE)+v.padded(ramdisk,v.PAGE)
    if command=="verify":
        data=v.read(out/v.OUTPUT)
    report,checks=verify_saved(data,stock,kernel,template,raw,init,modules,aosp)
    # Compare saved compressed fragment sizes with accepted model only.
    # Loader padding, bootconfig and actual physical range remain unknown.
    _,_,saved_ram,_=v.split(data)
    min_bytes=section["bytes"]+len(saved_ram)
    model=dict(generic_compressed_bytes=len(saved_ram),vendor_platform_bytes=section["bytes"],
        minimum_combined_bytes=min_bytes,model_range_bytes=[4<<20,128<<20],
        minimum_within_model_range=(4<<20)<=min_bytes<=(128<<20),
        actual_loaded_initrd_extent_known=False,loader_addresses_known=False,
        embedded_template_sha256=DTB[1],replay_template_equality="accepted_template_and_span_verified")
    identity=dict(kernel=KERNEL,release=RELEASE,producer=PRODUCER_ID,
                  producer_zip_sha256=PRODUCER[1],config_sha256=CONFIG,
                  dtb_sha256=DTB[1],image_sha256=IMAGE[1],
                  bound_handoff=BOUND_HANDOFF,bound_source=BOUND_SOURCE,
                  owner_binding_sha256=binding_sha,qualification=q,
                  repeat_build_identity="qualification-report-two-matching-builds",
                  module_archive_sha256=MODULE_ARCHIVE,
                  modules=[dict(name=k,bytes=p[0],sha256=p[1]) for k,p in MODULES.items()],
                  stock_archive_sha256=n.STOCK_ARCHIVE[1],
                  partners={k:dict(bytes=p[0],sha256=p[1]) for k,p in n.PRIVATE.items()},
                  old_packager_blob=BASE_BLOB,old_packager_sha256=BASE_SHA,
                  previous_descriptor_blob=PREVIOUS_BLOB)
    manifest=dict(status="PASS",private_in_house_only=True,private_unsigned=True,
                  runtime_validated=False,accepted_inputs=identity,output=report,placement_model=model,
                  independent_unpack="pass",**checks,
                  wrapper_sha256=v.sha(Path(__file__).read_bytes()))
    if command=="pack":
        old_umask=os.umask(0o077)
        try:
            out.mkdir(mode=0o700,exist_ok=False)
            with (out/v.OUTPUT).open("xb") as f:
                f.write(data)
            with (out/"manifest.json").open("x") as f:
                f.write(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
        finally:
            os.umask(old_umask)
        check_out(out,"verify")
        saved_report,saved_checks=verify_saved(v.read(out/v.OUTPUT),stock,kernel,template,
                                             raw,init,modules,aosp)
        require(saved_report==report and saved_checks==checks,"saved image verification")
    require(unique_json(v.read(out/"manifest.json",16<<20))==manifest,"saved manifest verification")
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("pack","verify"))
    for name in ("inputs","stock-archive","producer","init","modules","aosp","out",
                 "binding","contract","qualification-report"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--binding-sha256",required=True)
    a=p.parse_args()
    try:
        result=process(a.command,a.inputs,a.stock_archive,a.producer,a.init,
                       a.modules,a.aosp,a.out,a.binding,a.binding_sha256,a.contract,a.qualification_report)
    except Exception:
        print("HOLD: combined indicator qualification/pack/readback gate failed; do not use output.",file=sys.stderr)
        return 1
    # Keep raw member inventory in the private local manifest only.
    summary={k:result[k] for k in ("status","private_in_house_only","private_unsigned",
             "runtime_validated","independent_unpack",
             "independent_record_validation","independent_libarchive",
             "unchanged_non_init_records","added_records")}
    summary.update({k:result["output"][k] for k in ("bytes","sha256","sections")})
    summary.update(release=RELEASE,producer=PRODUCER_ID,owner_binding_sha256=a.binding_sha256,
                   placement_model=result["placement_model"])
    print(json.dumps(summary,sort_keys=True))
    return 0

if __name__=="__main__":
    sys.exit(main())
