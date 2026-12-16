#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""No physical USB access. Offline parity and injected-backend tests."""
import contextlib
import copy
import errno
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
        with self.assertRaises(o.Stop):o.preflight({**policy(),"release":"7.3.0-rc6-uartdiag-g839fbb81db10"})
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
    def assert_host_failure(self,result,phase,operation,category,number,action=None):
        self.assertEqual(result["reason"],"host_read_or_event_failure")
        self.assertFalse(result["native_positive"])
        self.assertFalse(result["stock_usb_candidate"])
        self.assertEqual(result["host_failure"],{"phase":phase,"operation":operation,
            "category":category,"errno":number,"errno_name":errno.errorcode.get(number),
            "usb_action":action})
        self.assertNotIn("PRIVATE_FAILURE",json.dumps(result))
        self.assertNotIn(C,json.dumps(result))
    def failed_fake(self,f,wait=None):
        with contextlib.redirect_stdout(io.StringIO()) as log:
            result=o.observe(policy(),lambda:f,f.clock,wait or f.wait)
        self.assertTrue(f.closed)
        self.assertIn('"ready": true',log.getvalue())
        self.assertNotIn("PRIVATE_FAILURE",log.getvalue())
        self.assertNotIn(C,log.getvalue())
        return result
    def test_departure_unbind_missing_sysfs(self):
        # Kernel device teardown can remove attrs before KOBJ_UNBIND.
        # Replay the exact original path, using real device() and fake Path I/O.
        for missing in ("resolve","devpath","idVendor","idProduct","busnum","devnum","speed","stat"):
            with self.subTest(missing=missing):
                f=Fake([(event("unbind",FB,101),None),(event("remove",FB,102),None)])
                f.device=o.Linux.device
                def resolve(p,strict):
                    if missing=="resolve":raise FileNotFoundError(errno.ENOENT,"PRIVATE_FAILURE",str(p))
                    return p
                attrs={"devpath":"2","idVendor":"1111","idProduct":"2222",
                       "busnum":"1","devnum":"2","speed":"480"}
                def read(p,**kwargs):
                    if p.name==missing:raise FileNotFoundError(errno.ENOENT,"PRIVATE_FAILURE",str(p))
                    return attrs[p.name]+"\n"
                def inode(p):
                    if missing=="stat":raise FileNotFoundError(errno.ENOENT,"PRIVATE_FAILURE",str(p))
                    return SimpleNamespace(st_ino=FB.inode)
                with patch.object(o.Path,"resolve",resolve),patch.object(o.Path,"read_text",read),patch.object(o.Path,"stat",inode):
                    result=self.failed_fake(f)
                self.assertTrue(result["departure_observed"])
                self.assertEqual(result["reason"],"observation_timeout")
                self.assertNotIn("host_failure",result)
                self.assertEqual(f.script,[])
                self.assertEqual(f.reads,[])
                self.assertFalse(result["native_positive"])
    def test_departure_bad_attribute_value(self):
        f=Fake([(event("unbind",FB,101),None),(event("remove",FB,102),None)])
        f.device=o.Linux.device
        attrs={"devpath":"2","idVendor":"1111","idProduct":"2222","busnum":"PRIVATE_FAILURE"}
        with patch.object(o.Path,"resolve",lambda p,strict:p),patch.object(o.Path,"read_text",lambda p,**kw:attrs[p.name]):
            result=self.failed_fake(f)
        self.assert_host_failure(result,"event_device","sysfs_parse_busnum","value_error",None,"unbind")
        self.assertFalse(result["departure_observed"])
    def test_departure_inventory_race_reporting(self):
        # Existing strict reconciliation remains: no accepted USB evidence on
        # a disappearing link/attribute even after processing the remove.
        f=Fake([(event("remove",FB,101),None)])
        baseline=f.inventory()
        b=object.__new__(o.Linux)
        b.isolation=Mock();b.seq=Mock(return_value=101)
        link=o.Path("/sys/bus/usb/devices/1-2")
        f.inventory=Mock(side_effect=[baseline])
        def inventory():
            if f.inventory.call_count==1:return baseline
            return b.inventory()
        f.inventory=Mock(side_effect=inventory)
        with patch.object(o.Path,"iterdir",return_value=iter([link])),patch.object(o.Path,"resolve",side_effect=FileNotFoundError(errno.ENOENT,"PRIVATE_FAILURE",str(link))):
            result=self.failed_fake(f)
        self.assert_host_failure(result,"event_inventory","inventory_link_resolve","os_error",errno.ENOENT,"remove")
        self.assertFalse(result["departure_observed"])
        self.assertEqual(f.reads,[])
    def test_wait_netlink_seq_reporting(self):
        f=Fake([])
        result=self.failed_fake(f,Mock(side_effect=OSError(errno.EINTR,"PRIVATE_FAILURE")))
        self.assert_host_failure(result,"waiting","event_wait","os_error",errno.EINTR)
        self.assertFalse(result["departure_observed"])
        f=Fake([(noise(101),None)])
        b=object.__new__(o.Linux);b.sock=Mock()
        b.sock.recvmsg.side_effect=OSError(errno.ENOBUFS,"PRIVATE_FAILURE")
        f.receive=b.receive
        result=self.failed_fake(f)
        self.assert_host_failure(result,"event_receive","netlink_receive","os_error",errno.ENOBUFS)
        self.assertFalse(result["departure_observed"])
        f=Fake([]);f.seq=o.Linux.seq
        with patch.object(o.Path,"read_text",return_value="PRIVATE_FAILURE"):
            result=self.failed_fake(f,lambda:False)
        self.assert_host_failure(result,"waiting","uevent_seqnum_parse","value_error",None)
        self.assertFalse(result["departure_observed"])
    def test_cleanup_preserves_primary_failure(self):
        f=Fake([(event("unbind",FB,101),None)])
        f.device=Mock(side_effect=PermissionError(errno.EACCES,"PRIVATE_FAILURE",P))
        def close():
            f.closed=True
            raise OSError(errno.EIO,"PRIVATE_FAILURE")
        f.close=close
        result=self.failed_fake(f)
        self.assert_host_failure(result,"event_device","device","os_error",errno.EACCES,"unbind")
        self.assertEqual(result["cleanup_failure"],{"phase":"cleanup","operation":"backend_close",
            "category":"os_error","errno":errno.EIO,"errno_name":"EIO","usb_action":None})
    def test_fastboot_unbind_then_complete_inventory(self):
        # Both present and already vanished sysfs at unbind; full inventory
        # may already be after remove. No inventory is consumed at unbind.
        for vanished in (False,True):
            f=Fake([(event("unbind",FB,101),None),(noise(102),None),
                    (event("remove",FB,103),None),(event("add",EX,104),EX),
                    (event("remove",EX,105),None),(event("add",ST,106),ST)])
            original=f.device
            f.device=Mock(side_effect=lambda path:(
                (_ for _ in ()).throw(FileNotFoundError(errno.ENOENT,"PRIVATE_FAILURE",path))
                if vanished and f.n==101 else original(path)))
            original_inventory=f.inventory
            def inventory():
                self.assertNotIn(f.n,(101,102))
                return original_inventory()
            f.inventory=Mock(side_effect=inventory)
            result=self.failed_fake(f)
            self.assertTrue(result["departure_observed"])
            self.assertTrue(result["native_positive"])
            self.assertTrue(result["stock_usb_candidate"])
            self.assertEqual(f.reads,[EX])
    def test_fastboot_teardown_invalid_transitions(self):
        unbind=(event("unbind",FB,101),None)
        remove=(event("remove",FB,102),None)
        wrong=device(ident="7777:8888")
        stale=device(ino=999)
        for script,reason in (
            ([unbind],"fastboot_remove_unconfirmed"),
            ([unbind,(event("unbind",FB,102),None)],"fastboot_teardown_ambiguous"),
            ([unbind,(event("bind",FB,102),None)],"fastboot_teardown_ambiguous"),
            ([unbind,(event("remove",wrong,102),None)],"event_generation_mismatch"),
            ([unbind,(event("add",OTHER,102),OTHER)],"fastboot_teardown_ambiguous"),
            ([unbind,(event("remove",HUB,102),None)],"fastboot_teardown_ambiguous"),
            ([unbind,(("bind",FB.path[4:]+"/1-2:1.0","usb","usb_interface",102,None),None)],"fastboot_teardown_ambiguous"),
            ([(event("unbind",wrong,101),None),remove],"event_generation_mismatch"),
            ([unbind,(event("remove",FB,103),None)],"event_sequence_gap_or_duplicate")):
            with self.subTest(reason=reason):
                f=Fake(script);result=self.failed_fake(f)
                self.assertEqual(result["reason"],reason)
                self.assertFalse(result["departure_observed"])
                self.assertFalse(result["native_positive"])
                self.assertEqual(f.reads,[])
        f=Fake([unbind,remove]);f.device=Mock(return_value=stale)
        result=self.failed_fake(f)
        self.assertEqual(result["reason"],"event_generation_mismatch")
        self.assertFalse(result["departure_observed"])
        f=Fake([unbind,remove]);f.device=Mock(side_effect=OSError(errno.EIO,"PRIVATE_FAILURE"))
        result=self.failed_fake(f)
        self.assert_host_failure(result,"event_device","device","os_error",errno.EIO,"unbind")
    def test_fastboot_remove_snapshot_races(self):
        baseline={FB.path:FB,HUB.path:HUB}
        # No accept on a stale snapshot, new generation ahead of event,
        # unrelated changes, or counter older than the authenticated remove.
        for q,snapshot,reason in (
            (102,baseline,"event_inventory_mismatch"),
            (103,{EX.path:EX,HUB.path:HUB},"event_inventory_mismatch"),
            (102,{HUB.path:HUB,OTHER.path:OTHER},"event_inventory_mismatch"),
            (101,{HUB.path:HUB},"event_inventory_sequence")):
            f=Fake([(event("unbind",FB,101),None),(event("remove",FB,102),None)])
            f.inventory=Mock(side_effect=[(100,baseline),(q,snapshot)])
            result=self.failed_fake(f)
            self.assertEqual(result["reason"],reason)
            self.assertFalse(result["departure_observed"])
            self.assertFalse(result["native_positive"])
            self.assertEqual(f.reads,[])
        # A higher counter with an identical USB inventory is fine ONLY
        # when every queued non-device event is subsequently reconciled.
        f=Fake([(event("unbind",FB,101),None),(event("remove",FB,102),None),
                (noise(103),None),(event("add",ST,104),ST)])
        original=f.inventory
        def ahead():
            q,devices=original()
            return (103 if q==102 else q),devices
        f.inventory=ahead
        result=self.failed_fake(f)
        self.assertTrue(result["departure_observed"])
        self.assertTrue(result["stock_usb_candidate"])
    def test_fastboot_stale_generation_and_nonfastboot_unbind(self):
        reused=device(ident=o.SHARED,addr=3,ino=FB.inode)
        f=Fake([(event("remove",FB,101),None),(event("add",reused,102),reused)])
        result=self.failed_fake(f)
        self.assertEqual(result["reason"],"stale_device_generation")
        self.assertFalse(result["native_positive"])
        self.assertEqual(f.reads,[])
        f=Fake([(event("unbind",OTHER,101),None)],{FB.path:FB,HUB.path:HUB,OTHER.path:OTHER})
        f.device=Mock(side_effect=FileNotFoundError(errno.ENOENT,"PRIVATE_FAILURE"))
        result=self.failed_fake(f)
        self.assert_host_failure(result,"event_device","device","os_error",errno.ENOENT,"unbind")
        self.assertFalse(result["departure_observed"])
    def test_fastboot_unbind_authentication(self):
        # Real receive/parser, mocked socket: no cached-state exception can
        # bypass credentials, truncation, or malformed packet checks.
        b=object.__new__(o.Linux);b.sock=Mock()
        raw=packet("unbind",FB,101)
        cred=(o.socket.SOL_SOCKET,o.socket.SCM_CREDENTIALS,o.struct.pack("3i",0,0,0))
        for data,anc,flags,addr,reason in (
            (raw,[],0,(0,1),"event_not_kernel"),
            (raw,[cred],0,(7,1),"event_not_kernel"),
            (raw,[cred],o.socket.MSG_TRUNC,(0,1),"event_truncated"),
            (raw.replace(b"PRODUCT=",b"BAD="),[cred],0,(0,1),"event_format")):
            b.sock.recvmsg.return_value=(data,anc,flags,addr)
            f=Fake([(noise(101),None)]);f.receive=b.receive;f.device=Mock()
            result=self.failed_fake(f)
            self.assertEqual(result["reason"],reason)
            self.assertFalse(result["departure_observed"]);f.device.assert_not_called()
    def test_authenticated_fastboot_unbind_remove_success(self):
        # Exercise the actual credential and packet parser for BOTH events.
        b=object.__new__(o.Linux);b.sock=Mock()
        cred=(o.socket.SOL_SOCKET,o.socket.SCM_CREDENTIALS,o.struct.pack("3i",0,0,0))
        b.sock.recvmsg.side_effect=[(packet(a,FB,n),[cred],0,(0,1))
            for a,n in (("unbind",101),("remove",102))]
        f=Fake([(event("unbind",FB,101),None),(event("remove",FB,102),None)])
        old_receive=f.receive
        def receive():
            e=b.receive();self.assertEqual(e,old_receive());return e
        f.receive=receive
        f.device=Mock(side_effect=FileNotFoundError(errno.ENOENT,"PRIVATE_FAILURE"))
        result=self.failed_fake(f)
        self.assertTrue(result["departure_observed"])
        self.assertFalse(result["native_positive"])
        self.assertEqual(result["reason"],"observation_timeout")
        self.assertEqual(b.sock.recvmsg.call_count,2)
        self.assertEqual(f.reads,[])
    def test_prelaunch_sequence_gap_independent_of_usb(self):
        for script,expected,observed in (
            ([(noise(102),None)],101,102),
            ([(noise(101),None),(noise(101),None)],102,101),
            ([(noise(102),None),(noise(101),None)],101,102)):
            f=Fake(script);f.device=Mock()
            result=self.failed_fake(f)
            self.assertEqual(result["reason"],"event_sequence_gap_or_duplicate")
            self.assertEqual(result["sequence_failure"],{"phase":"event_receive",
                "source":"packet","expected":expected,"observed":observed})
            self.assertFalse(result["departure_observed"]);f.device.assert_not_called()
            self.assertEqual(f.reads,[])
        f=Fake([]);f.seq=Mock(return_value=101)
        result=self.failed_fake(f,lambda:False)
        self.assertEqual(result["reason"],"event_sequence_gap_or_duplicate")
        self.assertEqual(result["sequence_failure"],{"phase":"waiting",
            "source":"counter_without_packet","expected":101,"observed":101})
        self.assertFalse(result["departure_observed"])
        # A pending packet may arrive within the existing wait; no missing
        # event is skipped and the exact next packet must still be seen.
        f=Fake([(noise(101),None),(event("remove",FB,102),None)])
        calls=iter((False,True,True,True))
        def wait():
            try:return next(calls)
            except StopIteration:return f.wait()
        original_seq=f.seq
        f.seq=lambda:101 if f.n==100 else original_seq()
        result=self.failed_fake(f,wait)
        self.assertTrue(result["departure_observed"])
        self.assertEqual(result["reason"],"observation_timeout")
    def test_host_only_netlink_sample(self):
        # No physical socket, sysfs inventory, device or descriptor read.
        for script,status in (([(noise(101),None)],"PASS"),([],"INCONCLUSIVE")):
            f=Fake(script)
            f.inventory=f.device=f.descriptors=Mock(side_effect=AssertionError("USB forbidden"))
            result=o.netlink_preflight(lambda:f,f.clock,f.wait)
            self.assertEqual(result["netlink_check"],status)
            self.assertFalse(result["ready"]);self.assertFalse(result["live_usb_checked"])
            self.assertIn("host_kernel_release",result);self.assertTrue(f.closed)
            f.inventory.assert_not_called()
        f=Fake([(noise(102),None)])
        with self.assertRaises(o.SequenceFailure) as e:o.netlink_preflight(lambda:f,f.clock,f.wait)
        self.assertEqual(e.exception.details(e.exception.phase),{"phase":"netlink_receive",
            "source":"packet","expected":101,"observed":102})
        self.assertTrue(f.closed)
        f=Fake([]);f.seq=Mock(side_effect=[100,101])
        with self.assertRaises(o.SequenceFailure) as e:o.netlink_preflight(lambda:f,f.clock,f.wait)
        self.assertEqual(e.exception.source,"counter_without_packet")
        with patch.object(sys,"argv",["observer","--check-netlink"]),\
             patch.object(o,"netlink_preflight",return_value={"netlink_check":"INCONCLUSIVE","ready":False}),\
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(o.main(),1)
            self.assertFalse(json.loads(output.getvalue())["ready"])
    def test_offline_check_never_opens_backend(self):
        for args in (["observer","--check-offline"],["observer","--check-offline","--preflight","private.json"]):
            with patch.object(sys,"argv",args),patch.object(o.Path,"read_text",return_value=json.dumps(policy())),\
                 patch.object(o,"observe",side_effect=AssertionError("observer forbidden")),\
                 patch.object(o.socket,"socket",side_effect=AssertionError("netlink forbidden")),\
                 patch.object(o.os,"open",side_effect=AssertionError("device open forbidden")),\
                 contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(o.main(),0)
            result=json.loads(output.getvalue())
            self.assertEqual(result["offline_check"],"PASS")
            self.assertFalse(result["ready"])
            self.assertFalse(result["live_usb_checked"])
            self.assertFalse(result["netlink_checked"])
            self.assertEqual(result["preflight_schema_checked"],len(args)>2)
    def test_operator_ack_before_observer(self):
        for reply in ("","no\n","READY?\n","READY\n"):
            with patch.object(sys,"argv",["observer","--observe","--preflight","private.json"]),\
                 patch.object(o.Path,"read_text",return_value=json.dumps(policy())),\
                 patch.object(sys,"stdin",io.StringIO(reply)),\
                 patch.object(o,"observe",return_value={"native_positive":False}) as obs,\
                 contextlib.redirect_stdout(io.StringIO()) as output,contextlib.redirect_stderr(io.StringIO()) as cue:
                self.assertEqual(o.main(),1)
            self.assertIn("Type READY",cue.getvalue())
            self.assertIn("Do not dispatch",cue.getvalue())
            if reply=="READY\n":obs.assert_called_once_with(policy())
            else:
                obs.assert_not_called()
                self.assertEqual(json.loads(output.getvalue())["reason"],"operator_not_ready")
    def test_launch_cue_in_ready(self):
        f=Fake([])
        with contextlib.redirect_stdout(io.StringIO()) as log:
            o.observe(policy(),lambda:f,f.clock,f.wait)
        ready=json.loads(log.getvalue().splitlines()[0])
        self.assertTrue(ready["ready"])
        self.assertIn("WATCH HANDSET NOW",ready["launch_cue"])
        self.assertIn("host_kernel_release",ready)
        self.assertIn("host_arch",ready)
    def test_no_live_cli_default(self):
        # No live call and no preflight means argument error, not a scan.
        with patch.object(sys,"argv",["observer"]),contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):o.main()
if __name__=="__main__":unittest.main(verbosity=2)
