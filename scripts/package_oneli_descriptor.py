#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Private in-house descriptor experiment only (shared test PID 1209:0001).

Never distribute an enabled executable/image. No device, USB or mount access.
Reuse the accepted discard producer, stock partners and Test 5 archive.
"""
import argparse
import ctypes as C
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

n, v, rd, require = base.n1, base.v, base.rd, base.require
INIT = (708120, "a5af1ea8b5ba6b0b5c9ee3bb729a45823bd7c343f9498cc9deee06d61370df08")
SOURCE = "d48a228a71eee4b4fba7d5d5b5ef68c2ce129b72"
IDENTITY_REVIEW = "641b919ede2034fb606f72d5aeb76b62d76397c4"
MARKER = b"N1_DISCARD_DESCRIPTOR_PRIVATE_1209_0001_V1"
PRODUCT = b"ONELI_NATIVE_PRIVATE_781ee925_V1\n\0"
ROOT = "oneli-descriptor-modules"
CFG = "oneli-descriptor-cfg"
OUT = "oneli-chosen-discard-descriptor"
MODULES = MappingProxyType({
    "libcomposite.ko": (90744, "113ca7936b73e4afe69dd1a3864974e08b56c7c15b94d42df0b22eb0bdec3e49"),
    "u_serial.ko": (25480, "44ec5c9258299f8be161857972444a68ab4a0dba78cc001d86e52afde6275756"),
    "usb_f_acm.ko": (16512, "767bc0ce3c14af8cae6587f996f88e4c46c5cd92a0a6b1233bb09a8acfeabe10"),
})
MODULE_ARCHIVE = "442ecb39544549a376b4323162f6a16268e897fc151d1fe0157b7771ce33d105"
BASE_BLOB = "29f11a988b5583f52579077f11d01e4753276bc5"
BASE_SHA = "8cc7ec29f6fd8bc3ab01e68badaa9fa2215f2ece170ab1c3e9415920d495e07c"

def check_init(data):
    n.pinned_bytes(data, INIT, "qualified enabled descriptor init")
    rd.static_init(data)
    require(all(x in data for x in (
        base.RELEASE.encode()+b"\0", b"oneli_fdt_status\0",
        b"oneli_fdt_reason\0", b"oneli_fdt_site\0",
        PRODUCT, b"0x1209\n\0", b"0x0001\n\0", ROOT.encode()+b"\0",
        *[x.encode()+b"\0" for x in MODULES],
        *[p[1].encode()+b"\0" for p in MODULES.values()],
    )), "descriptor release/identity/module markers")
    require(data.count(MARKER)==1 and data.count(MARKER+b"\0")==1,
            "exclusive descriptor marker")
    require(not any(x in data for x in (
        b"N1_DISCARD_DESCRIPTOR_FIXTURE_V1", b"ONELI_NATIVE_DESCRIPTOR_V1",
        b"0xffff\n\0", b"0xfffe\n\0", b"/bin/sh", *base.MARKERS,
        n.RELEASE.encode(), base.old_loader.RELEASE.encode(),
        base.old_site.RELEASE.encode(), base.old_status.MARKER,
        *base.old_loader.MARKERS, *base.old_site.MARKERS,
        b"N1_QEMU_CASE", b"n1-qemu-mismatched-release", b"N1Q FIXTURE",
    )), "stale or forbidden init marker")
    offset = struct.unpack_from("<Q", data, 32)[0]
    stride,count = struct.unpack_from("<HH", data, 54)
    for i in range(count):
        tag,flags = struct.unpack_from("<II", data, offset+i*stride)
        require(not ((tag==1 and flags&3==3) or
                     (tag==0x6474e551 and flags&1)), "writable executable load/stack")

def check_module(name,data):
    n.pinned_bytes(data, MODULES[name], "descriptor module "+name)
    require(data[:7]==b"\x7fELF\x02\x01\x01" and
            struct.unpack_from("<HH",data,16)==(1,183), "module ELF64 AArch64 ET_REL")
    tokens=data.split(b"\0")
    deps={"libcomposite.ko":"","u_serial.ko":"libcomposite",
          "usb_f_acm.ko":"u_serial,libcomposite"}
    require(all(x in tokens for x in (
        ("name="+name[:-3]).encode(),
        ("vermagic="+base.RELEASE+" SMP preempt mod_unload aarch64").encode(),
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
    return any(name==p or name.startswith(p+"/") for p in (ROOT,CFG))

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

def build_raw(template,init,modules):
    check_init(init)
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
                    kernel_check=base.ChosenDiscard.check_kernel,release=base.RELEASE)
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

def process(command,inputs,archive,producer,init_path,module_dir,aosp,out):
    require(command in ("pack","verify"),"operation")
    check_out(out,command)
    require(v.sha(Path(base.__file__).read_bytes())==BASE_SHA,"accepted wrapper identity")
    n.check_private(inputs,archive)
    kernel=base.producer(producer)
    init=v.read(init_path,16<<20)
    check_init(init)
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
    raw=build_raw(template,init,modules)
    verify_records(template,raw,init,modules)
    ramdisk=rd.compress(raw)
    data=v.header(stock,kernel,ramdisk)+v.padded(kernel,v.PAGE)+v.padded(ramdisk,v.PAGE)
    if command=="verify":
        data=v.read(out/v.OUTPUT)
    report,checks=verify_saved(data,stock,kernel,template,raw,init,modules,aosp)
    identity=dict(kernel=base.KERNEL,release=base.RELEASE,producer=base.PRODUCER_ID,
                  producer_zip_sha256=base.PRODUCER[1],config_sha256=base.CONFIG,
                  dtb_sha256=base.DTB[1],image_sha256=base.IMAGE[1],
                  descriptor_source=SOURCE,identity_review=IDENTITY_REVIEW,
                  init_bytes=INIT[0],init_sha256=INIT[1],marker=MARKER.decode(),
                  module_archive_sha256=MODULE_ARCHIVE,
                  modules=[dict(name=k,bytes=p[0],sha256=p[1]) for k,p in MODULES.items()],
                  stock_archive_sha256=n.STOCK_ARCHIVE[1],
                  partners={k:dict(bytes=p[0],sha256=p[1]) for k,p in n.PRIVATE.items()},
                  old_packager_blob=BASE_BLOB,old_packager_sha256=BASE_SHA)
    manifest=dict(status="PASS",private_in_house_only=True,private_unsigned=True,
                  runtime_validated=False,accepted_inputs=identity,output=report,
                  independent_unpack="pass",**checks,
                  wrapper_sha256=v.sha(Path(__file__).read_bytes()))
    if command=="pack":
        previous=os.umask(0o077)
        try:
            out.mkdir(mode=0o700,exist_ok=False)
            with (out/v.OUTPUT).open("xb") as f:
                f.write(data)
            with (out/"manifest.json").open("x") as f:
                f.write(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
        finally:
            os.umask(previous)
        check_out(out,"verify")
        saved_report,saved_checks=verify_saved(v.read(out/v.OUTPUT),stock,kernel,template,
                                             raw,init,modules,aosp)
        require(saved_report==report and saved_checks==checks,"saved image verification")
    require(json.loads(v.read(out/"manifest.json",16<<20))==manifest,"saved manifest verification")
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("pack","verify"))
    for name in ("inputs","stock-archive","producer","init","modules","aosp","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    try:
        result=process(a.command,a.inputs,a.stock_archive,a.producer,a.init,a.modules,a.aosp,a.out)
    except Exception:
        print("HOLD: descriptor local pack/readback gate failed; do not use output.",file=sys.stderr)
        return 1
    # Keep raw member inventory in the private local manifest only.
    summary={k:result[k] for k in ("status","private_in_house_only","private_unsigned",
             "runtime_validated","accepted_inputs","independent_unpack",
             "independent_record_validation","independent_libarchive",
             "unchanged_non_init_records","added_records")}
    summary.update({k:result["output"][k] for k in ("bytes","sha256","sections")})
    print(json.dumps(summary,sort_keys=True))
    return 0

if __name__=="__main__":
    sys.exit(main())
