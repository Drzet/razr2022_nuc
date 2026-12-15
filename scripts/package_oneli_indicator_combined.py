#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Combined native indicator, owner-local pack and independent verify.

Derived from immutable descriptor packager ce6ee82948b256dcf486fe1ae1fbd812804b070b.
No enabled binary identity is pre-authorized here. A separately reviewed
owner-local binding, private contract, strict qualification report and
two identical build outputs are mandatory. No device or USB operations.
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
RELEASE = "7.3.0-rc6-g026dc9430077"
KERNEL = "026dc9430077222e734a0edc551b72a85c892fc4"
PROJECT = "6e5dbaa0827c5cbeefa7c59e3c8205626a76b0f3"
PRODUCER_ID = 16903051178
PRODUCER = (84888420, "a382980750c6ecac670d2bc9b990456859ac14d5f6a3eb1b9b488f7a55d9346d")
PRODUCER_MEMBERS = 83
IMAGE = (37095936, "d49b4e4c956acc8ddea0bfca776eea068588537f88719821c6e6917e91aa3acb")
IMAGE_HEADER = (0, 37814272, 10)
DTB = (108746, "a1aa0efbb7502860d7b52b111cd960923ea6d02045ebef13491c0ee6458d8174")
DTB_OFFSET = 26116096
CONFIG = "fa8dec989096c3b630b7a16184f379eed128ea9d283b2ade7321dbc8dc6cfd01"
RELEASE_HASHES = MappingProxyType({
    "Image": IMAGE[1],
    "Module.symvers": "2b6d7c6e2b419ab4c503211d802fd978e35f9e48793d2851c4167e4234ae1481",
    "System.map": "59674d81c59bf699d4f697e4e22fdbd187b1c6adf19256c14aec0b55f1104282",
    "kernel.config": CONFIG,
    "kernel.release": "92f298b57a65585768c71d5c718e41ed0a27cad75e238771d36ea843ddc14a92",
    "modules.builtin": "9c34ce2ca118af31dc78096426348ae1a6c4fb2aa58948394ac72e4e5f6a58a9",
    "modules.builtin.modinfo": "82e47bfd647effc5b6aa170018b49abd267501143842ddd16154d23cb5ad2330",
    "modules.order": "24fcc6a9f6f92547123c1e6f1ac10a8b38235c4f3a77d57796ba1a3a4a49c4e2",
    "modules.tar.zst": "2918f30528fa75a788986b420561e1d8325973ba8aa10e2786ae531858ce59d7",
    "sm8475-motorola-oneli.dtb": DTB[1],
    "source-identity.txt": "b131d9175f09b270c5851ffdfadd642c3874d7a1f89fe17cf9fda7ac83b791c4",
})
BOUND_HANDOFF = "5c593dfaf177064a3f1cf0504336795e213e759b"
BOUND_SOURCE = "f1b7b8b6dabf8f0d4d21e80f15e29f3b7aa66126"
BOUND_CONTRACT_SHA = "766a715a25d50046c0d7c34fa5f597bfc2e7e8699edfcef3465eb984237473ee"
DISABLED_INIT = (707224, "75d2882a255bb8a9a40aceb305ba354f99d4225cddcc2499c003245b9eb15063")
IND_MARKER = b"N1_NATIVE_INDICATOR_026DC943_V1"
ROOT = "oneli-descriptor-modules"
CFG = "oneli-descriptor-cfg"
IND_SYS = "oneli-indicator-sys"
OUT = "oneli-chosen-indicator-combined"
MODULES = MappingProxyType({
    "libcomposite.ko": (90744, "49d7a52c89bda5bb68285a006ae91d160a0adb886a2d58eb5478f557f2085c42"),
    "u_serial.ko": (25480, "b10f1a2018e9d66ae8f40c930cc8b4a8f037b150fb69a2808128a59bae861d82"),
    "usb_f_acm.ko": (16512, "2f5b08c4a71b97c03e38655a0c8c017754cc4852144ad468c3c31159d4ae6843"),
})
MODULE_ARCHIVE = RELEASE_HASHES["modules.tar.zst"]
BASE_BLOB = "29f11a988b5583f52579077f11d01e4753276bc5"
BASE_SHA = "8cc7ec29f6fd8bc3ab01e68badaa9fa2215f2ece170ab1c3e9415920d495e07c"
PREVIOUS_BLOB = "b8317b18bfd0502a18eb15f4c430264e7ca02f80"
SCHEMA = "oneli-indicator-owner-binding-v1"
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

def validate_binding(raw,expected_sha,contract,report):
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
            q["init_sha256"] not in (DISABLED_INIT[1],previous.INIT[1]),"enabled init pin")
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
    return q

def check_kernel(kernel):
    n.pinned_bytes(kernel,IMAGE,"indicator Image")
    require(kernel[56:60]==b"ARM\x64" and struct.unpack_from("<QQQ",kernel,8)==IMAGE_HEADER,
            "indicator ARM64 Image header")
    require(b"Linux version "+RELEASE.encode()+b" " in kernel,"indicator kernel release")
    dtb=kernel[DTB_OFFSET:DTB_OFFSET+DTB[0]]
    n.pinned_bytes(dtb,DTB,"indicator embedded DTB")
    require(kernel.count(dtb)==1,"embedded DTB multiplicity")

def producer(path):
    n.pinned_file(path,PRODUCER,"indicator producer ZIP")
    with base.r43.check_archive(path,PRODUCER[1],PRODUCER_MEMBERS) as z:
        raw=base.r43.manifest(z,"release/SHA256SUMS","release/",11)
        rows=raw.decode("ascii").splitlines()
        got={line.split()[1].removeprefix("./"):line.split()[0] for line in rows}
        require(got==RELEASE_HASHES,"exact indicator release manifest")
        logs=z.read("evidence/log-hashes.txt").decode("ascii").splitlines()
        require(len(logs)==15 and len({l.split()[1] for l in logs})==15,
                "producer log manifest count")
        for line in logs:
            digest,name=line.split()
            require(name.startswith("evidence/") and ".." not in Path(name).parts and
                    v.sha(z.read(name))==digest,"producer evidence hash")
        require(z.read("release/kernel.release")== (RELEASE+"\n").encode() and
                z.read("evidence/kernel-sha.txt")== (KERNEL+"\n").encode() and
                z.read("evidence/project-sha.txt")== (PROJECT+"\n").encode(),
                "producer source/release")
        kernel=z.read("release/Image")
        check_kernel(kernel)
        dtb=z.read("release/sm8475-motorola-oneli.dtb")
        require(kernel[DTB_OFFSET:DTB_OFFSET+DTB[0]]==dtb,"producer embedded template")
        return kernel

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

def process(command,inputs,archive,producer_path,init_path,repeat_path,module_dir,aosp,out,
            binding,binding_sha,contract,qualification_report):
    require(command in ("pack","verify"),"operation")
    check_out(out,command)
    require(v.sha(Path(base.__file__).read_bytes())==BASE_SHA,"accepted wrapper identity")
    n.check_private(inputs,archive)
    prior_source=Path(previous.__file__).read_bytes()
    require(hashlib.sha1(("blob %d\0"%len(prior_source)).encode()+prior_source).hexdigest()==PREVIOUS_BLOB,
            "previous wrapper identity")
    q=validate_binding(read_private(binding,64<<10),binding_sha,read_private(contract,1<<20),
                       read_private(qualification_report,16<<20))
    init=read_private(init_path,16<<20)
    repeat=read_private(repeat_path,16<<20)
    a,b=init_path.stat(),repeat_path.stat()
    require((a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino) and init==repeat,"independent repeat build bytes")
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
    identity=dict(kernel=KERNEL,release=RELEASE,producer=PRODUCER_ID,
                  producer_zip_sha256=PRODUCER[1],config_sha256=CONFIG,
                  dtb_sha256=DTB[1],image_sha256=IMAGE[1],
                  bound_handoff=BOUND_HANDOFF,bound_source=BOUND_SOURCE,
                  owner_binding_sha256=binding_sha,qualification=q,
                  repeat_build_identity="pass",
                  module_archive_sha256=MODULE_ARCHIVE,
                  modules=[dict(name=k,bytes=p[0],sha256=p[1]) for k,p in MODULES.items()],
                  stock_archive_sha256=n.STOCK_ARCHIVE[1],
                  partners={k:dict(bytes=p[0],sha256=p[1]) for k,p in n.PRIVATE.items()},
                  old_packager_blob=BASE_BLOB,old_packager_sha256=BASE_SHA,
                  previous_descriptor_blob=PREVIOUS_BLOB)
    manifest=dict(status="PASS",private_in_house_only=True,private_unsigned=True,
                  runtime_validated=False,accepted_inputs=identity,output=report,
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
    for name in ("inputs","stock-archive","producer","init","init-repeat","modules","aosp","out",
                 "binding","contract","qualification-report"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--binding-sha256",required=True)
    a=p.parse_args()
    try:
        result=process(a.command,a.inputs,a.stock_archive,a.producer,a.init,a.init_repeat,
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
    summary.update(release=RELEASE,producer=PRODUCER_ID,owner_binding_sha256=a.binding_sha256)
    print(json.dumps(summary,sort_keys=True))
    return 0

if __name__=="__main__":
    sys.exit(main())
