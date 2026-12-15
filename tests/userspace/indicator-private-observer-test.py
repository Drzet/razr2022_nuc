#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""No physical USB access. Offline parity and injected-backend tests."""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("observer",ROOT/"tools/oneli-indicator-private-observer.py")
o=importlib.util.module_from_spec(spec);sys.modules[spec.name]=o;spec.loader.exec_module(o)
C="/sys/devices/platform/fixture"
H=C+"/usb1"
P=H+"/1-2"
Q=H+"/1-3"
R=H
def device(path=P,chain="2",ident="1111:2222",addr=2,ino=100):
    return o.Device(path,C,H,chain,ident,1,addr,ino,480)
FB=device()
EX=device(ident=o.SHARED,addr=3,ino=101)
ST=device(ident="3333:4444",addr=4,ino=102)
OTHER=device(Q,"3","5555:6666",5,103)
HUB=device(R,"0","1d6b:0002",1,99)
def policy():
    return {**dict.fromkeys(o.FLAGS,True),"profile":o.PROFILE,"release":o.RELEASE,
            "image_sha256":"a"*64,"approval_sha256":"b"*64,"controller":C,
            "root_hub":H,"port_chain":"2","fastboot_id":FB.ident,"stock_id":ST.ident,
            "transfer_seconds":60,"observe_seconds":120}
def sample(n=0x82,i=0x81,z=1):
    return {"speed":480,"device":o.DEV,"config":o.config(True,n,i,z),
            "qualifier":o.QUAL,"other":o.config(False,n,i,z),"bos":o.BOS,
            "strings":dict(o.STRINGS)}
def event(action,d,seq):
    return action,d.path[4:],"usb","usb_device",seq,(d.bus,d.address,d.ident)
def packet(a,d,seq):
    fields=[a+"@"+d.path[4:],"ACTION="+a,"DEVPATH="+d.path[4:],"SUBSYSTEM=usb",
            "DEVTYPE=usb_device","SEQNUM="+str(seq),"BUSNUM=%03d"%d.bus,
            "DEVNUM=%03d"%d.address,"PRODUCT="+d.ident.replace(":","/")+"/100",
            "PRIVATE_UNUSED=never log this"]
    return ("\0".join(fields)+"\0").encode()
def noise(seq):return ("change","/devices/fixture","power_supply","",seq,None)
class Clock:
    t=0
    def __call__(self):return self.t
class Fake:
    """Events and inventory update only when fake receive is invoked."""
    def __init__(self,script,base=None):
        self.script=list(script);self.devs=dict(base or {FB.path:FB,HUB.path:HUB})
        self.n=100;self.clock=Clock();self.reads=[];self.closed=False
    def inventory(self):return self.n,dict(self.devs)
    def seq(self):return self.n
    def device(self,path):return self.devs[path]
    def wait(self):
        self.clock.t+=0.1 if self.script else 121
        return bool(self.script)
    def receive(self):
        if not self.script:return None
        e,d=self.script.pop(0);self.n=e[4]
        if e[0]=="remove":self.devs.pop("/sys"+e[1])
        if e[0]=="add":self.devs[d.path]=d
        return e
    def descriptors(self,d,deadline,expected):
        self.reads.append(d);assert d==EX and self.clock()<deadline and expected==self.devs
        return sample()
    def close(self):self.closed=True

class ObserverTest(unittest.TestCase):
    def setUp(self):
        # Prevent accidental live backend use or direct USB open in tests.
        self.guard=patch.object(o.Linux,"__init__",side_effect=AssertionError("live backend forbidden"))
        self.guard.start();self.addCleanup(self.guard.stop)
    def test_pinned_matcher_parity(self):
        import hashlib
        js=(ROOT/"docs/boot/evidence/indicator-private-matcher.mjs").read_text()
        self.assertEqual(hashlib.sha256(js.encode()).hexdigest(),o.MATCHER_SHA)
        # Run original 467 cases, then expose its exact matcher for differential
        # tests; replace only the terminal return, never its matcher logic.
        anchor='  return {profile:PROFILE,release:RELEASE,product:PRODUCT,warning:WARNING,assertions:count,'
        self.assertEqual(js.count(anchor),1)
        js=js[:js.index(anchor)]+'''  if(count!==467)throw Error("original count");
          return JSON.parse(require("fs").readFileSync(0,"utf8")).map(matches);
        }
        console.log(JSON.stringify(privateDescriptorReview()));
        '''
        cases=[sample(),sample(0x8f,0x83,7),sample(0x81,0x81,1)]
        for key in ("device","config","qualifier","other","bos"):
            for i in range(len(sample()[key])):
                d=sample();b=bytearray(d[key]);b[i]^=1;d[key]=bytes(b);cases.append(d)
            d=sample();d[key]=d[key][:-1];cases.append(d)
            d=sample();d[key]+=b"\0";cases.append(d)
        for key,b in o.STRINGS.items():
            for i in range(len(b)):
                d=sample();v=bytearray(b);v[i]^=1;d["strings"][key]=bytes(v);cases.append(d)
            d=sample();del d["strings"][key];cases.append(d)
        cases.extend([{**sample(),"speed":12},{**sample(),"extra":1}])
        def jsonable(x):
            if isinstance(x,bytes):return list(x)
            if isinstance(x,dict):return {k:jsonable(v) for k,v in x.items()}
            return x
        actual=json.loads(subprocess.check_output(["node","-e",js],
             input=json.dumps([jsonable(d) for d in cases]),text=True,timeout=20))
        self.assertEqual(actual,[o.matches(d) for d in cases])
        self.assertEqual(sum(actual),2)
        print("PASS pinned 467 checks; differential cases="+str(len(cases)))
    def test_release_isolation(self):
        for profile in ("N1_DISCARD_DESCRIPTOR_PRIVATE_1209_0001_V1",
                        "N1_INDICATOR_DESCRIPTOR_FIXTURE_V1"):
            with self.assertRaises(o.Stop):o.preflight({**policy(),"profile":profile})
        with self.assertRaises(o.Stop):o.preflight({**policy(),"release":"7.3.0-rc6-g781ee925acae"})
        for product in ("ONELI_NATIVE_PRIVATE_781ee925_V1","ONELI_NATIVE_INDICATOR_FIXTURE_V1"):
            d=sample();d["strings"][2]=o.string(product)
            self.assertFalse(o.matches(d))
            calls=[]
            def get(*args):
                calls.append(args)
                return {(1,0,0):o.DEV,(3,0,0):o.STRINGS[0],(3,2,0x409):o.string(product)}[args]
            with self.assertRaisesRegex(o.Stop,"product_mismatch"):o.read_descriptors(get,480)
            self.assertEqual(calls,[(1,0,0),(3,0,0),(3,2,0x409)])
    def test_preflight(self):
        self.assertEqual(o.preflight(policy()),policy())
        for key in o.FLAGS:
            with self.subTest(key=key),self.assertRaises(o.Stop):o.preflight({**policy(),key:False})
        for change in ({"profile":"old"},{"image_sha256":"x"},{"approval_sha256":None},
                       {"stock_id":o.SHARED},{"fastboot_id":ST.ident},{"port_chain":"0"},
                       {"root_hub":"/sys/devices/other/usb1"},{"transfer_seconds":61},
                       {"observe_seconds":True},{"observe_seconds":121},{"extra":1}):
            with self.subTest(change=change),self.assertRaises(o.Stop):o.preflight({**policy(),**change})
        with self.assertRaises(o.Stop):o.initial(policy(),{FB.path:FB,Q:device(Q,"3",o.SHARED,5)})
        with self.assertRaises(o.Stop):o.initial(policy(),{ST.path:ST})
    def test_packet(self):
        raw=packet("add",EX,101)
        self.assertEqual(o.parse_event(raw),event("add",EX,101))
        for bad in (raw[:-1],raw.replace(b"ACTION=add",b"ACTION=remove"),
                    raw.replace(b"SEQNUM=101",b"SEQNUM=0101"),
                    raw.replace(b"PRODUCT=",b"NO_PRODUCT="),
                    raw.replace(b"BUSNUM=001",b"BUSNUM=000"),
                    raw+b"SEQNUM=1\0",raw.replace(b"DEVPATH=/devices",b"DEVPATH=/../devices")):
            with self.assertRaises(o.Stop):o.parse_event(bad)
    def test_descriptor_requests(self):
        d=sample();calls=[]
        mapping={(1,0,0):d["device"],(2,0,0):d["config"],(6,0,0):d["qualifier"],
                 (7,0,0):d["other"],(15,0,0):d["bos"]}
        mapping.update({(3,i,0 if i==0 else 0x409):b for i,b in d["strings"].items()})
        def get(*args):calls.append(args);return mapping[args]
        self.assertEqual(o.read_descriptors(get,480),d)
        self.assertEqual(len(calls),12);self.assertEqual(set(calls),set(mapping))
        self.assertEqual(calls[:3],[(1,0,0),(3,0,0),(3,2,0x409)])
        for key in mapping:
            old=mapping[key];mapping[key]=old[:-1];calls.clear()
            with self.assertRaises(o.Stop):o.read_descriptors(get,480)
            if key in ((1,0,0),(3,2,0x409),(3,0,0)):self.assertNotIn((3,3,0x409),calls)
            mapping[key]=old
        calls.clear()
        with self.assertRaises(o.Stop):o.read_descriptors(get,12)
        self.assertEqual(calls,[])
    def run_fake(self,script,base=None):
        f=Fake(script,base)
        with contextlib.redirect_stdout(io.StringIO()) as log:
            result=o.observe(policy(),lambda:f,f.clock,f.wait)
        self.assertTrue(f.closed)
        self.assertNotIn(C,json.dumps(result));self.assertNotIn(FB.ident,json.dumps(result))
        self.assertEqual(result["timing"],"INCONCLUSIVE");self.assertFalse(result["stock_verified"])
        self.assertIn('"ready": true',log.getvalue())
        return result,f
    def test_good(self):
        script=[(event("remove",FB,101),None),(noise(102),None),
                (event("add",EX,103),EX),(event("bind",EX,104),None),
                (event("remove",EX,105),None),(event("add",ST,106),ST)]
        result,f=self.run_fake(script)
        self.assertTrue(result["native_positive"]);self.assertTrue(result["stock_usb_candidate"])
        self.assertEqual(f.reads,[EX])
    def test_silence_and_stock(self):
        result,f=self.run_fake([(event("remove",FB,101),None),(event("add",ST,102),ST)])
        self.assertFalse(result["native_positive"]);self.assertTrue(result["stock_usb_candidate"])
        self.assertEqual(f.reads,[])
        result,f=self.run_fake([])
        self.assertEqual(result["reason"],"departure_timeout");self.assertEqual(f.reads,[])
        result,f=self.run_fake([(event("remove",FB,101),None)])
        self.assertEqual(result["reason"],"observation_timeout")
    def test_rejects(self):
        depart=(event("remove",FB,101),None);add=(event("add",EX,102),EX)
        other_shared=device(Q,"3",o.SHARED,5)
        wrong=device(ident="7777:8888",addr=3,ino=101)
        for script,reason,reads in [
            ([(event("remove",FB,102),None)],"event_sequence_gap_or_duplicate",0),
            ([depart,(event("add",other_shared,102),other_shared)],"unexpected_usb_add",0),
            ([depart,(event("add",wrong,102),wrong)],"unexpected_target_identity",0),
            ([depart,(event("add",EX,102),wrong)],"event_generation_mismatch",0),
            ([depart,add,(event("add",other_shared,103),other_shared)],"shared_id_collision",1),
            ([depart,add,(event("add",EX,103),EX)],"duplicate_or_stale_add",1),
            ([depart,add,(noise(101),None)],"event_sequence_gap_or_duplicate",1),
            ([depart,add,(event("remove",EX,103),None),(event("add",EX,104),EX)],"duplicate_descriptor",1),
            ([depart,(event("add",FB,102),FB)],"unexpected_target_identity",0),
            ([depart,add,(event("add",OTHER,103),OTHER)],"unexpected_usb_add",1)]:
            with self.subTest(reason=reason):
                result,f=self.run_fake(script)
                self.assertFalse(result["native_positive"]);self.assertEqual(result["reason"],reason)
                self.assertEqual(len(f.reads),reads)
    def test_manual(self):
        f=Fake([(event("remove",FB,101),None),(event("add",EX,102),EX)])
        def wait():
            if not f.script:raise KeyboardInterrupt
            return f.wait()
        with contextlib.redirect_stdout(io.StringIO()):
            result=o.observe(policy(),lambda:f,f.clock,wait)
        self.assertTrue(result["native_positive"]);self.assertTrue(result["manual_or_abort"])
    def test_kernel_credential_gate(self):
        # Construct no socket. Only the receive method is exercised.
        b=object.__new__(o.Linux);b.sock=Mock()
        raw=packet("add",EX,101)
        cred=(o.socket.SOL_SOCKET,o.socket.SCM_CREDENTIALS,o.struct.pack("3i",0,0,0))
        b.sock.recvmsg.return_value=(raw,[cred],0,(0,1))
        self.assertEqual(b.receive(),event("add",EX,101))
        for anc,flags,addr in [([],0,(0,1)),([cred],0,(7,1)),
             ([cred],o.socket.MSG_TRUNC,(0,1)),([cred],o.socket.MSG_CTRUNC,(0,1)),
             ([cred,cred],0,(0,1)),([cred],0,(0,2)),
             ([(cred[0],cred[1],o.struct.pack("3i",0,1000,1000))],0,(0,1))]:
            b.sock.recvmsg.return_value=(raw,anc,flags,addr)
            with self.assertRaises(o.Stop):b.receive()
        b.sock.recvmsg.side_effect=BlockingIOError
        self.assertIsNone(b.receive())
    def test_usbfs_control_only(self):
        b=object.__new__(o.Linux)
        snapshot={EX.path:EX,HUB.path:HUB}
        b.inventory=Mock(return_value=(200,snapshot))
        b.device=Mock(return_value=EX);b.seq=Mock(return_value=200)
        d=sample();mapping={(1,0,0):d["device"],(2,0,0):d["config"],
            (6,0,0):d["qualifier"],(7,0,0):d["other"],(15,0,0):d["bos"]}
        mapping.update({(3,i,0 if i==0 else 0x409):v for i,v in d["strings"].items()})
        calls=[]
        def ioctl(fd,request,ptr):
            c=o.ctypes.cast(ptr,o.ctypes.POINTER(o.Control)).contents
            self.assertEqual((fd,request),(77,0xc0185500))
            self.assertEqual((c.requesttype,c.request,c.length),(0x80,6,255))
            self.assertGreater(c.timeout,0);self.assertLessEqual(c.timeout,500)
            key=(c.value>>8,c.value&255,c.index);calls.append(key)
            value=mapping[key]
            o.ctypes.memmove(c.data,value,len(value));return len(value)
        lib=SimpleNamespace(ioctl=Mock(side_effect=ioctl))
        fake_stat=SimpleNamespace(st_mode=o.stat.S_IFCHR,st_rdev=o.os.makedev(189,2))
        with patch.object(o.os,"open",return_value=77) as op,patch.object(o.os,"close") as close,\
             patch.object(o.os,"fstat",return_value=fake_stat),patch.object(o.ctypes,"CDLL",return_value=lib),\
             patch.object(o.time,"monotonic",return_value=0):
            self.assertEqual(b.descriptors(EX,10,snapshot),d)
            op.assert_called_once_with("/dev/bus/usb/001/003",
                o.os.O_RDWR|o.os.O_CLOEXEC|o.os.O_NOFOLLOW|o.os.O_NONBLOCK)
            close.assert_called_once_with(77);self.assertEqual(len(calls),12)
            self.assertEqual(set(calls),set(mapping))
            op.reset_mock();calls.clear()
            for candidate in (FB,ST):
                with self.assertRaises(o.Stop):b.descriptors(candidate,10,snapshot)
            with self.assertRaises(o.Stop):b.descriptors(EX,10,{**snapshot,OTHER.path:OTHER})
            op.assert_not_called();self.assertEqual(calls,[])
            b.seq.side_effect=[200,200,201]
            with self.assertRaises(o.Stop):b.descriptors(EX,10,snapshot)
            self.assertEqual(len(calls),1)
    def test_interface_claim_and_duplicate_json(self):
        result,f=self.run_fake([(event("remove",FB,101),None),(event("add",EX,102),EX),
            (("bind",EX.path[4:]+"/1-2:1.0","usb","usb_interface",103,None),None)])
        self.assertFalse(result["native_positive"])
        self.assertEqual(result["reason"],"experiment_interface_claimed")
        with self.assertRaises(o.Stop):json.loads('{"x":1,"x":2}',object_pairs_hook=o.unique_object)
    def test_no_live_cli_default(self):
        # No live call and no preflight means argument error, not a scan.
        with patch.object(sys,"argv",["observer"]),contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):o.main()
if __name__=="__main__":unittest.main(verbosity=2)
