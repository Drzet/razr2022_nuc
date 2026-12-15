#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host-only fake clock/process/port tests; no actual USB or fastboot."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("single_trial", ROOT/"tools/oneli-single-trial.py")
m=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=m
spec.loader.exec_module(m)
P=dict(fastboot_id="aaaa:0001",stock_id="aaaa:0002",transfer_seconds=1,observe_seconds=2)
FB=m.Generation(P["fastboot_id"],1,2,100)
FB2=m.Generation(P["fastboot_id"],1,3,101)
STOCK=m.Generation(P["stock_id"],1,4,102)
OTHER=m.Generation("bbbb:0001",1,5,103)

class Proc:
    def __init__(self,ops,finish,rc):
        self.ops,self.finish,self.rc=ops,finish,rc
        self.stopped=False
    def poll(self):
        return -15 if self.stopped else self.rc if self.ops.t>=self.finish else None

class Fake:
    def __init__(self,samples,finish=.2,rc=0,secondary_failure=False):
        self.t=0
        self.samples=iter(samples)
        self.last=FB
        self.events=[]
        self.launches=0
        self.stops=0
        self.proc=Proc(self,finish,rc)
        self.secondary_failure=secondary_failure
        self.secondary_seen=False
    def clock(self):return self.t
    def sleep(self,n):self.t+=n
    def event(self,label,**kw):self.events.append((label,kw,self.t))
    def sample(self):
        self.last=next(self.samples,self.last)
        return self.last
    def launch(self,image):
        self.launches+=1
        return self.proc
    def stop(self,proc):
        self.stops+=1
        proc.stopped=True
    def secondary_status(self):
        if self.secondary_failure and not self.secondary_seen:
            self.secondary_seen=True
            self.event("secondary_exit",rc=1)

class Trial(unittest.TestCase):
    def run_case(self,samples,**kwargs):
        f=Fake(samples,**kwargs)
        q=m.run_trial(f,P,FB,Path("synthetic.img"))
        self.assertEqual(f.launches,1)
        self.assertFalse(q["automatic_retry"])
        self.assertFalse(q["stock_verified"])
        self.assertFalse(q["native_boot_verified"])
        self.assertEqual(f.events[-1][0],"capture_end")
        return f,q
    def test_normal(self):
        f,q=self.run_case([FB,FB,None,OTHER,STOCK,STOCK])
        self.assertEqual(q["outcome"],"stock_usb_candidate")
        self.assertEqual(q["transfer"],"success")
        self.assertTrue(q["departure_candidate"])
        self.assertEqual(f.stops,0)
    def test_return_fastboot(self):
        f,q=self.run_case([FB,FB2,FB2])
        self.assertEqual(q["outcome"],"fastboot_return_candidate")
        self.assertEqual(f.stops,0)
    def test_inventory_race_and_secondary_failure(self):
        f,q=self.run_case([FB,m.RACE,None,STOCK,m.RACE,STOCK,STOCK],
                          secondary_failure=True)
        self.assertEqual(q["inventory_races"],2)
        self.assertEqual(q["outcome"],"stock_usb_candidate")
        self.assertTrue(f.secondary_seen)
        self.assertLess(next(i for i,x in enumerate(f.events) if x[0]=="secondary_exit"),
                        next(i for i,x in enumerate(f.events) if x[0]=="return_candidate"))
    def test_race_alone_not_departure(self):
        f,q=self.run_case([FB,m.RACE,FB])
        self.assertEqual(q["outcome"],"timeout")
        self.assertFalse(q["departure_candidate"])
    def test_initial_fastboot_never_return(self):
        f,q=self.run_case([FB,FB,FB])
        self.assertEqual(q["outcome"],"timeout")
        self.assertFalse(q["departure_candidate"])
    def test_timeout(self):
        f,q=self.run_case([FB,None],finish=99)
        self.assertEqual(q["outcome"],"timeout")
        self.assertEqual(q["transfer"],"host_timeout")
        self.assertEqual(f.stops,1)
        self.assertGreaterEqual(f.t,3)
        self.assertLess(f.t,3.21)
    def test_transfer_failure_still_captures(self):
        f,q=self.run_case([FB,None,STOCK,STOCK],rc=1)
        self.assertEqual(q["transfer"],"failed")
        self.assertEqual(q["outcome"],"stock_usb_candidate")
    def test_return_before_transfer_exit(self):
        f,q=self.run_case([FB,FB2,FB2],finish=.8)
        self.assertEqual(q["outcome"],"fastboot_return_candidate")
        self.assertEqual(q["transfer"],"success")
        self.assertGreaterEqual(f.t,.8)
    def test_prelaunch_race_no_dispatch(self):
        f=Fake([m.RACE])
        q=m.run_trial(f,P,FB,Path("synthetic.img"))
        self.assertEqual(q["outcome"],"prelaunch_generation_changed")
        self.assertEqual(f.launches,0)
    def test_other_port_identity_not_success(self):
        f,q=self.run_case([FB,None,OTHER,OTHER])
        self.assertEqual(q["outcome"],"timeout")
    def test_interrupt_no_retry(self):
        f=Fake([FB],finish=99)
        with patch.object(f,"sleep",side_effect=KeyboardInterrupt):
            q=m.run_trial(f,P,FB,Path("synthetic.img"))
        self.assertEqual(q["outcome"],"operator_abort")
        self.assertEqual(f.launches,1)
        self.assertEqual(f.stops,1)

class Inputs(unittest.TestCase):
    def test_exact_fastboot(self):
        r={"product":"(bootloader) product: test\nFinished. Total time: 0.001s\n",
           "current-slot":"current-slot: a\n","is-userspace":"is-userspace: no\n"}
        m.verify_fastboot_output("test-serial\tfastboot\n","test-serial","test",r)
        for bad in ("", "test-serial fastboot\nother fastboot\n","other fastboot\n"):
            with self.assertRaises(m.Hold):m.verify_fastboot_output(bad,"test-serial","test",r)
        for key,value in (("product","other"),("current-slot","b"),("is-userspace","yes")):
            with self.assertRaises(m.Hold):
                m.verify_fastboot_output("test-serial fastboot\n","test-serial","test",
                                         dict(r,**{key:key+": "+value+"\n"}))
    def test_image_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/"img";dst=root/"snap"
            src.write_bytes(b"fixture")
            m.stage_image(src,dst,hashlib.sha256(b"fixture").hexdigest())
            self.assertEqual(dst.read_bytes(),b"fixture")
            self.assertEqual(dst.stat().st_mode&0o777,0o400)
            with self.assertRaises(m.Hold):
                m.stage_image(src,root/"bad","0"*64)
            link=root/"link";link.symlink_to(src)
            with self.assertRaises(OSError):
                m.stage_image(link,root/"bad-link","0"*64)
    def test_journal_anchor(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"journal"
            row={"__CURSOR":"a","_BOOT_ID":"b"}
            p.write_text(json.dumps(row)+"\n"+json.dumps(dict(row,__CURSOR="c"))+"\n")
            self.assertTrue(m.journal_anchor(p,"a","b"))
            self.assertFalse(m.journal_anchor(p,"c","b"))
            self.assertFalse(m.journal_anchor(p,"a","x"))
            p.write_text(json.dumps(row)+"\n"+json.dumps(dict(row,_BOOT_ID="c"))+"\n")
            self.assertFalse(m.journal_anchor(p,"a","b"))
            p.write_text("")
            self.assertFalse(m.journal_anchor(p,"a","b"))
    def test_nested_port_sample_and_race(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"usb1";target=root/"1-2"/"1-2.3"
            target.mkdir(parents=True)
            port=Path(d)/"port";port.symlink_to(target)
            for k,v in {"idVendor":"aaaa","idProduct":"0001","busnum":"1",
                        "devnum":"2","devpath":"2.3"}.items():
                (target/k).write_text(v+"\n")
            live=object.__new__(m.Live)
            live.root=root;live.port=port;live.p={"port_chain":"2.3"}
            self.assertEqual(live.sample().ident,"aaaa:0001")
            (target/"devnum").unlink()
            self.assertIs(live.sample(),m.RACE)
            port.unlink()
            self.assertIsNone(live.sample())
    def test_release_gate_closed(self):
        o=m.load_observer()
        p={"release":o.RELEASE,"image_sha256":"a"*64}
        with patch.object(m,"load_observer",return_value=o),patch.object(o,"load_preflight",return_value=p):
            with self.assertRaisesRegex(m.Hold,"ramoops_release_not_qualified"):
                m.load_policy(Path("unused"))
            with patch.object(m,"RUN_RELEASE",o.RELEASE),patch.object(o,"load_preflight",return_value=dict(p,image_sha256=m.OLD_IMAGE)):
                with self.assertRaisesRegex(m.Hold,"prior_image_prohibited"):
                    m.load_policy(Path("unused"))

if __name__=="__main__":
    unittest.main(verbosity=2)
