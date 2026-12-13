"""Round 43 integration of actual accepted bytes with synthetic private inputs."""
import copy
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
from test_package_oneli_v4 import boot, elf, entry, RAW, KERNEL, independent_cpio, AOSP
from test_oneli_boot_v4_layout import sample_pair
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import package_oneli_native_r43 as r
v=r.v
rd=v.rd
PAYLOAD=Path(os.environ["ONELI_R43_PAYLOAD"])

class TestNative(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name)
        self.kernel=(PAYLOAD/"Image").read_bytes()
        self.init=(PAYLOAD/"init").read_bytes()
        self.native=r.Native(self.kernel,self.init)
        stock,vendor,_,_=sample_pair(self.root)
        stock.write_bytes(boot(b"stock",rd.compress(RAW),True))
        # Deliberately change a non-init metadata field in exact Test 5 fixture.
        raw=bytearray(RAW)
        raw[6:14]=b"00000042"
        self.template=bytes(raw)+bytes(-len(raw)%512)
        test5=self.root/v.TEST5
        test5.write_bytes(boot(KERNEL,rd.compress(self.template)))
        self.pins={p.name:v.sha(p.read_bytes()) for p in (stock,vendor,test5)}
        for obj,key,value in [(v,"PINS",self.pins),(v,"IMAGE",v.sha(KERNEL)),
            (r,"TEST5_SIZE",len(KERNEL)),(r,"TEST5_RAMDISK",len(rd.compress(self.template))),
            (r,"TEST5_OFFSET",12288),(r,"TEST5_INIT",v.sha(elf())),
            (r,"TEST5_MEMBERS",4),(r,"TEST5_METADATA",1)]:
            mock=patch.object(obj,key,value);mock.start();self.addCleanup(mock.stop)
    def test_exact_native_and_repeat(self):
        a,b=self.root/"a",self.root/"b"
        first=r.pack(self.root,a,PAYLOAD,Path(AOSP))
        self.assertEqual(first,r.pack(self.root,b,PAYLOAD,Path(AOSP)))
        self.assertEqual((a/v.OUTPUT).read_bytes(),(b/v.OUTPUT).read_bytes())
        self.assertEqual((a/"manifest.json").read_bytes(),(b/"manifest.json").read_bytes())
        with self.assertRaises(FileExistsError):r.pack(self.root,a,PAYLOAD,Path(AOSP))
        data=(a/v.OUTPUT).read_bytes()
        report,k,ram,raw=v.split(data)
        self.assertEqual(k,self.kernel)
        self.assertEqual(raw,rd.replace(self.template,self.init))
        old,_=rd.parse(self.template);new,_=rd.parse(raw)
        for name in old:
            if name!="init":
                self.assertEqual(self.template[old[name].start:old[name].body],raw[new[name].start:new[name].body])
                self.assertEqual(old[name].payload(self.template),new[name].payload(raw))
        self.assertEqual(first["template"],v.TEST5)
        self.assertEqual(first["output"]["release"],r.RELEASE)
        self.assertEqual(first["template_release"],v.RELEASE)
        self.assertNotIn("cmdline",first["output"])
        self.assertNotIn("cmdline",first["inputs"][v.VENDOR])
        self.assertEqual({n:v.sha((self.root/n).read_bytes()) for n in self.pins},self.pins)
        self.assertEqual(set(p.name for p in a.iterdir()),{v.OUTPUT,"manifest.json"})
    def test_swapped_and_wrong_release(self):
        for k,i in [(KERNEL,self.init),(self.init,self.kernel),(self.kernel,elf()),
                    (self.kernel+b"DTB",self.init),(self.kernel,self.init+b"x")]:
            with self.assertRaises(ValueError):r.Native(k,i)
        with patch.object(r,"RELEASE","wrong-release"):
            with self.assertRaisesRegex(ValueError,"release"):r.Native(self.kernel,self.init)
        with self.assertRaisesRegex(ValueError,"digest"):v.check_kernel(self.kernel)
    def test_template_guard(self):
        path=self.root/v.TEST5
        original=path.read_bytes()
        path.write_bytes(boot(self.kernel,rd.compress(self.template)))
        self.pins[v.TEST5]=v.sha(path.read_bytes())
        with self.assertRaisesRegex(ValueError,"digest"):
            r.pack(self.root,self.root/"out",PAYLOAD,Path(AOSP))
        path.write_bytes(original)
        self.pins[v.TEST5]=v.sha(original)
        with patch.object(r,"TEST5_METADATA",99):
            with self.assertRaisesRegex(ValueError,"metadata"):
                r.pack(self.root,self.root/"out",PAYLOAD,Path(AOSP))
        self.assertFalse((self.root/"out").exists())
    def test_candidate_negative_controls(self):
        raw=rd.replace(self.template,self.init)
        ram=rd.compress(raw)
        stock=(self.root/v.STOCK).read_bytes()
        good=v.header(stock,self.kernel,ram)+v.padded(self.kernel,v.PAGE)+v.padded(ram,v.PAGE)
        for data,why in [(good+bytes(4096),"trailer"),(good[:44]+b"z"+good[45:],"header"),
            (boot(self.kernel,rd.compress(raw.replace(b"fixture",b"altered"))),"header|content"),
            (v.header(stock,self.kernel,rd.compress(raw.replace(b"fixture",b"altered")))+
             v.padded(self.kernel,v.PAGE)+v.padded(rd.compress(raw.replace(b"fixture",b"altered")),v.PAGE),"content"),
            (good[:-1],"truncated"),(good[:-1]+b"x","padding")]:
            with self.subTest(why=why),self.assertRaisesRegex(ValueError,why):
                v.verify(data,stock,self.kernel,raw,Path(AOSP),kernel_check=self.native.check_kernel,release=r.RELEASE)
    def test_native_cannot_select_stock_reconstruction(self):
        import argparse
        args=argparse.Namespace(command="pack",image=PAYLOAD/"Image")
        with self.assertRaisesRegex(ValueError,"exact Test 5"):
            v.process(args,native=self.native)
if __name__=="__main__":unittest.main()
