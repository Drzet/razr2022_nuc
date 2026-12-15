#!/usr/bin/env python3
"""Init-only CHOSEN site packaging. Synthetic nonbootable data only."""
import json
from pathlib import Path
import struct
import tempfile
import subprocess
import sys
from unittest.mock import patch
import package_oneli_led_chosen_site as t
import oneli_led_chosen_site_timing as decode
from test_indicator_combined_packaging import synthetic_producer,pin,enc,private,REL
from test_chosen_discard_packaging import DT,HEAD,OFF
from test_n1_packaging_method import AOSP,archive_read,records,elf,ent,boot,pad,vendor
led,n,v,rd,r=t.led,t.n,t.v,t.rd,t.base.r43

def inert(tokens):
    b=bytearray(elf(1024,b""))
    struct.pack_into("<Q",b,24,0x100b0)
    struct.pack_into("<H",b,56,2)
    struct.pack_into("<II6Q",b,120,0x6474e551,6,0,0,0,0,0,16)
    b[180:180+len(tokens)]=tokens
    return bytes(b)

def main():
    assert led.RELEASE=="7.3.0-rc6-g026dc9430077" and led.PRODUCER_ID==16903051178
    assert led.KERNEL=="026dc9430077222e734a0edc551b72a85c892fc4"
    count=0
    def reject(label,why,fn):
        nonlocal count
        try:fn()
        except (ValueError,OSError) as e:assert why in str(e),(label,str(e))
        else:raise AssertionError(label)
        count+=1;print("PASS reject",label)
    with tempfile.TemporaryDirectory(prefix="synthetic-led-timing-") as td:
        root=Path(td);k=bytearray(8201)
        struct.pack_into("<QQQ",k,8,*HEAD);k[56:60]=b"ARM\x64"
        rel=b"Linux version "+REL.encode()+b" fixture";k[64:64+len(rel)]=rel;k[OFF:OFF+len(DT)]=DT
        kernel=bytes(k);prod=root/"producer.zip";zp,hashes=synthetic_producer(prod,kernel)
        old=elf(127,b"old")
        tk=(b"Linux version "+v.RELEASE.encode()+b" fixture").ljust(8193,b"\0")
        def rows(i):return [ent("etc",mode=0o40755,ino=i)]+[ent(f"etc/f{x}",bytes([x])*(x+1),ino=i+x+1) for x in range(18)]
        a,z=rows(2),rows(100);trailer=ent("TRAILER!!!",mode=0)
        stockraw=b"".join(a[:7])+ent("init",old,0o100755)+b"".join(a[7:])+trailer
        template=pad(ent(".",mode=0o40755)+b"".join(z[:7])+ent("init",old,0o100755)+b"".join(z[7:])+trailer,512)
        tr=rd.compress(template)
        originals={v.STOCK:boot(b"not a kernel",rd.compress(stockraw),b"S"*4096),v.VENDOR:vendor(),
                   v.TEST5:boot(tk,tr),"dtbo.img":b"synthetic"}
        for name,data in originals.items():(root/name).write_bytes(data)
        stock=root/"stock.zip";stock.write_bytes(b"synthetic")
        priv={name:pin(data) for name,data in originals.items()}
        for d in ("one","two","reject"):(root/d).mkdir(mode=0o700)
        ip,bp,rp=(root/x for x in ("init","binding.json","report.json"))
        fixed=dict(t.FIXED,release=REL,producer_sha256=zp[1])
        common=REL.encode()+b"\0oneli_fdt_status\0oneli_fdt_reason\0oneli_fdt_site\0"
        def target(key,folder="one"):return root/folder/("oneli-led-chosen-site-"+key)
        with patch.multiple(led,RELEASE=REL,PRODUCER=zp,RELEASE_HASHES=hashes,
                            IMAGE=pin(kernel),IMAGE_HEADER=HEAD,DTB=pin(DT),DTB_OFFSET=OFF,
                            CONFIG=hashes["kernel.config"]), \
             patch.multiple(t,RELEASE=REL,FIXED=fixed), patch.object(t.timing,"RELEASE",REL), \
             patch.multiple(n,PRIVATE=priv,STOCK_ARCHIVE=pin(stock.read_bytes())), \
             patch.multiple(v,PINS={name:priv[name][1] for name in v.PINS},IMAGE=pin(tk)[1]), \
             patch.multiple(r,TEST5_SIZE=len(tk),TEST5_RAMDISK=len(tr),TEST5_OFFSET=4096+len(pad(tk)),
                            TEST5_INIT=pin(old)[1],TEST5_MEMBERS=21,TEST5_METADATA=19):
            def set_binding(key,init,updates=None):
                rr=dict(schema="oneli-led-chosen-site-qualification-v1",status="PASS",entry=key,
                    kernel=led.KERNEL,release=REL,source_commit="1"*40,source_pins=dict(t.SOURCE_PINS),
                    release_header_sha256=t.HEADER,init_bytes=len(init),init_sha256=pin(init)[1],
                    repeat_builds=2,static_elf="PASS",strict_imports="PASS",negative_symbols="PASS",
                    stack_guards="PASS",exclusive_markers="PASS",
                    wrapped_cases=dict.fromkeys(("host","sanitizer","arm64"),121),
                    standalone_executed=False,led_activation=False,gadget_activation=False)
                rr.update(updates or {})
                private(rp,enc(rr));q=dict(fixed,entry=key,source_commit="1"*40,qualification_handoff="2"*40,
                    init_bytes=len(init),init_sha256=pin(init)[1],qualification_report_sha256=pin(rp.read_bytes())[1])
                private(bp,enc(q));private(ip,init)
                return q
            def run(command,key,folder="one",digest=None):
                return t.process(command,key,root,stock,prod,ip,AOSP,target(key,folder),bp,
                    digest or pin(bp.read_bytes())[1],rp)
            for key,marker in t.MARKERS.items():
                init=inert(common+marker+b"\0");q=set_binding(key,init)
                result=run("pack",key);assert result==run("verify",key)==run("pack",key,"two")
                saved=target(key)/v.OUTPUT;data=saved.read_bytes()
                assert data==(target(key,"two")/v.OUTPUT).read_bytes()
                _,actual,ram,raw=v.split(data)
                assert actual==kernel and raw==rd.replace(template,init)
                assert archive_read(ram)==[(x[0],x[2]) for x in records(raw)[:-1]]
                assert result["unchanged_non_init_records"]==20 and result["added_records"]==0
                assert not result["runtime_validated"] and not result["experimental_activation"]
                assert all(result[x]=="pass" for x in ("independent_unpack","independent_record_validation","independent_libarchive"))
                print("PASS",key,"init-only pack/repeat/saved verify; 20 unchanged records and zero additions")
                reject("unapproved binding "+key,"approved binding digest",lambda:run("pack",key,"reject","0"*64))
                for field,value in (("led_activation",True),("gadget_activation",True),("standalone_executed",True),
                                    ("repeat_builds",1),("strict_imports","FAIL"),("source_pins",{})):
                    set_binding(key,init,{field:value})
                    reject(field+" "+key,"qualification source/static/inactive",lambda:run("pack",key,"reject"))
                for cases in ({"host":1},dict(host=118,sanitizer=118,arm64=118),dict(host=121,sanitizer=121,arm64=120)):
                    set_binding(key,init,{"wrapped_cases":cases})
                    reject("fixture coverage "+str(cases),"release-bound wrapped controls",lambda:run("pack",key,"reject"))
                for token in (b"flash_strobe",b"oneli-descriptor-modules",b"usb_f_acm.ko",t.base.RELEASE.encode(),
                              b"N1_INDICATOR_DESCRIPTOR_PRIVATE",b"N1_CHOSEN_DISCARD_PROFILE_V1",b"N1_CHOSEN_CONTROL_41_SECONDS_V1"):
                    set_binding(key,inert(common+marker+b"\0"+token+b"\0"))
                    reject("experimental/stale "+token.decode()+" "+key,"stale or experimental backend marker",
                           lambda:run("pack",key,"reject"))
                other=b"N1_CHOSEN_DISCARD_PROFILE_V1"
                set_binding(key,inert(common+other+b"\0"))
                reject("other entry "+key,"exclusive timing marker",lambda:run("pack",key,"reject"))
                set_binding(key,init)
                private(ip,init[:-1]+b"x")
                reject("changed init "+key,"qualified timing init",lambda:run("pack",key,"reject"))
                private(ip,init)
                saved.write_bytes(data[:44]+b"X"+data[45:])
                reject("saved header "+key,"header",lambda:run("verify",key))
                saved.write_bytes(data)
                mf=target(key)/"manifest.json";orig=mf.read_bytes();mf.write_text("{}")
                reject("saved manifest "+key,"saved manifest",lambda:run("verify",key));mf.write_bytes(orig)
                altered=pad(b"".join(x[3] for x in records(raw)[:-1])+ent("oneli-descriptor-modules",mode=0o40700)+trailer,512)
                reject("extra module dir "+key,"init-only archive count/order",lambda:t.verify_records(template,altered,init))
                assert run("verify",key)==result
            assert all((root/name).read_bytes()==data for name,data in originals.items())
            assert not list((root/"reject").iterdir())
    print("PASS",count,"site packaging rejection controls; synthetic only")
    # Every ms through observation horizon, independently constructed interval oracle.
    for overhead in decode.ASSUMPTIONS.values():
        oracle={}
        for slot in range(16):
            for shift,kind in ((0,"non_site_window" if slot in (0,15) else "conditional_normal_site_window"),(15000,"retry_window_inconclusive")):
                center=15000+26000*slot+overhead+shift
                for ms in range(center-5000,center+5001):
                    assert ms not in oracle
                    oracle[ms]=(kind,slot,slot if shift==0 and 1<=slot<=14 else None)
        for ms in range(450001):
            got=decode.classify(ms,overhead)
            assert (got["match"],got.get("slot"),got["site"])==oracle.get(ms,("no_match",None,None)),ms
    assert decode.compare(245692,False)["status"]=="invalid_observation"
    both=decode.compare(245692,True)
    assert both["site"] is None and both["calibrated"] is False and all(r["site"]==8 for r in both["comparisons"].values())
    assert decode.compare(240600,True)["agreement"] is False
    print("PASS 900002 provisional decoder comparisons plus invalid observation/conditional disagreement gates")
if __name__=="__main__":main()
