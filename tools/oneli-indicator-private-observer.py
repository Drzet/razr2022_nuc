#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Private in-house test observer, not a boot/recovery tool.

1209:0001 is shared, not unique. Never distribute, sell, manufacture or use
outside private testing. No command dispatch, stock string reads, USB claims,
class/vendor requests, tty or configuration changes. Default is offline help;
explicit --observe and reviewed private preflight required for physical use.
"""
import argparse
import ctypes
from dataclasses import dataclass
import json
import os
from pathlib import Path
import platform
import re
import select
import socket
import stat
import struct
import time

PROFILE = "N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1"
RELEASE = "7.3.0-rc6-g026dc9430077"
PRODUCT = "ONELI_NATIVE_PRIVATE_026dc943_V1"
SHARED = "1209:0001"
WARNING = "Shared private in-house test ID only; never distribute, sell or manufacture."
MATCHER_SHA = "e791eac2c4b9a8ffc8225051eca26dfc531a34a8c3bed3b5a66fb7ebb3ab6318"
DEV = bytes.fromhex("12 01 01 02 ef 02 01 40 09 12 01 00 00 01 01 02 03 01")
QUAL = bytes.fromhex("0a 06 01 02 ef 02 01 40 01 00")
BOS = bytes.fromhex("05 0f 0c 00 01 07 10 02 06 00 00 00")
def string(s):
    b = s.encode("utf-16le")
    return bytes((len(b)+2, 3))+b
STRINGS = {0:bytes.fromhex("04 03 09 04"), 1:string(""), 2:string(PRODUCT),
           3:string(""), 4:string("CDC Abstract Control Model (ACM)"),
           5:string("CDC ACM Data"), 6:string("CDC Serial")}
def config(hs,n,i,o):
    return bytes([9,2 if hs else 7,75,0,2,1,0,0x80,1,
        8,11,0,2,2,2,1,6,9,4,0,0,1,2,2,1,4,
        5,0x24,0,0x10,1,5,0x24,1,0,1,4,0x24,2,2,5,0x24,6,0,1,
        7,5,n,3,10,0,9 if hs else 32,9,4,1,0,2,10,0,0,5,
        7,5,i,2,0 if hs else 64,2 if hs else 0,0,
        7,5,o,2,0 if hs else 64,2 if hs else 0,0])
def matches(d):
    if type(d) is not dict or set(d)!={"speed","device","config","qualifier","other","bos","strings"}:
        return False
    if (d["speed"]!=480 or d["device"]!=DEV or d["qualifier"]!=QUAL
        or d["bos"]!=BOS or d["strings"]!=STRINGS
        or type(d["config"]) is not bytes or len(d["config"])!=75):
        return False
    n,i,o=(d["config"][j] for j in (47,63,70))
    return (0x81<=n<=0x8f and 0x81<=i<=0x8f and 1<=o<=15 and n!=i
            and d["config"]==config(True,n,i,o) and d["other"]==config(False,n,i,o))

class Stop(Exception):
    """Only fixed public reason codes may be emitted."""
def need(ok, reason):
    if not ok: raise Stop(reason)
HEX = re.compile(r"[0-9a-f]{64}\Z")
ID = re.compile(r"[0-9a-f]{4}:[0-9a-f]{4}\Z")
CHAIN = re.compile(r"[1-9][0-9]*(?:\.[1-9][0-9]*)*\Z")
FLAGS = ("private_only","license_confirmed","exact_enabled_image","stock_a",
         "recovery_ready","operator_present","isolated_port","no_serial_probe",
         "power_reviewed","single_trial_authorized")
def preflight(p):
    fields=set(FLAGS)|{"profile","release","image_sha256","approval_sha256",
         "controller","root_hub","port_chain","fastboot_id","stock_id",
         "transfer_seconds","observe_seconds"}
    need(type(p) is dict and set(p)==fields,"preflight_schema")
    need(all(p[k] is True for k in FLAGS),"preflight_attestation")
    need(p["profile"]==PROFILE and p["release"]==RELEASE,"preflight_identity")
    need(all(type(p[k]) is str and HEX.fullmatch(p[k]) for k in
             ("image_sha256","approval_sha256")),"preflight_hash")
    need(all(type(p[k]) is str and ID.fullmatch(p[k]) for k in
             ("fastboot_id","stock_id")),"preflight_ids")
    need(len({SHARED,p["fastboot_id"],p["stock_id"]})==3,"preflight_ids")
    need(type(p["controller"]) is str and p["controller"].startswith("/sys/devices/")
         and type(p["root_hub"]) is str and
         re.fullmatch(re.escape(p["controller"])+r"/usb[1-9][0-9]*",p["root_hub"])
         and type(p["port_chain"]) is str and CHAIN.fullmatch(p["port_chain"]),
         "preflight_port")
    need(type(p["transfer_seconds"]) is int and 1<=p["transfer_seconds"]<=60
         and type(p["observe_seconds"]) is int and 1<=p["observe_seconds"]<=120,
         "preflight_limits")
    return p

@dataclass(frozen=True)
class Device:
    path:str
    controller:str
    root:str
    chain:str
    ident:str
    bus:int
    address:int
    inode:int
    speed:float
    @property
    def port(self): return (self.controller,self.root,self.chain)

def target_port(p):return (p["controller"],p["root_hub"],p["port_chain"])
def shared(devs):return [d for d in devs.values() if d.ident==SHARED]
def initial(p,devs):
    need(not shared(devs),"preflight_collision")
    targets=[d for d in devs.values() if d.port==target_port(p)]
    need(len(targets)==1 and targets[0].ident==p["fastboot_id"],"preflight_fastboot")
    return targets[0]

# Linux usbfs ABI: asm-generic _IOWR('U',0,struct usbdevfs_ctrltransfer).
# Only supported host architectures below. This is the ONLY ioctl call.
class Control(ctypes.Structure):
    _fields_=[("requesttype",ctypes.c_uint8),("request",ctypes.c_uint8),
              ("value",ctypes.c_uint16),("index",ctypes.c_uint16),
              ("length",ctypes.c_uint16),("timeout",ctypes.c_uint32),
              ("data",ctypes.c_void_p)]
def read_descriptors(get, speed):
    need(speed==480,"speed_mismatch")
    # Verify device and product first. No string request to stock/Fastboot.
    d={"speed":speed,"device":get(1,0,0)}
    need(d["device"]==DEV,"device_descriptor_mismatch")
    lang=get(3,0,0); product=get(3,2,0x409)
    need(lang==STRINGS[0] and product==STRINGS[2],"product_mismatch")
    d.update(config=get(2,0,0),qualifier=get(6,0,0),other=get(7,0,0),bos=get(15,0,0))
    d["strings"]={0:lang,2:product}
    # Index 3 is the experiment's required empty descriptor, not a stock
    # serial query. Only after exact experiment device+product checks.
    for idx in (1,3,4,5,6):d["strings"][idx]=get(3,idx,0x409)
    need(matches(d),"full_descriptor_mismatch")
    return d

# Event stream parser: kernel netlink group 1, credentials checked by caller.
def parse_event(raw):
    need(raw.endswith(b"\0") and len(raw)<=65536,"event_format")
    parts=raw[:-1].split(b"\0")
    need(len(parts)>=2,"event_format")
    vals={}
    for item in parts[1:]:
        k,sep,v=item.partition(b"=")
        need(sep and k and k not in vals,"event_format")
        vals[k]=v
    try:
        a=vals[b"ACTION"].decode("ascii")
        path=vals[b"DEVPATH"].decode("ascii")
        subsystem=vals[b"SUBSYSTEM"].decode("ascii")
        typ=vals.get(b"DEVTYPE",b"").decode("ascii")
        seq=int(vals[b"SEQNUM"])
        need(parts[0]==(a+"@"+path).encode("ascii") and path.startswith("/")
             and all(x not in ("",".","..") for x in path[1:].split("/"))
             and (subsystem!="usb" or path.startswith("/devices/")),"event_format")
        need(seq>0 and vals[b"SEQNUM"]==str(seq).encode(),"event_sequence")
        address=None
        if subsystem=="usb" and typ=="usb_device":
            bus,dev=int(vals[b"BUSNUM"]),int(vals[b"DEVNUM"])
            parts_id=vals[b"PRODUCT"].decode("ascii").split("/")
            need(len(parts_id)==3 and all(re.fullmatch(r"[0-9a-fA-F]{1,4}",x) for x in parts_id)
                 and 1<=bus<=999 and 1<=dev<=127,"event_usb_identity")
            address=(bus,dev,"%04x:%04x"%(int(parts_id[0],16),int(parts_id[1],16)))
        return a,path,subsystem,typ,seq,address
    except (KeyError,ValueError,UnicodeError):
        raise Stop("event_format") from None

class Trial:
    def __init__(self,p,baseline,seq,clock):
        self.p=p;self.devs=dict(baseline);self.fb=initial(p,baseline)
        self.seq=seq;self.clock=clock;self.start=clock();self.departure=None
        self.exp=None;self.positive=False;self.disconnected=False
        self.stock_candidate=False;self.stopped=False;self.reason="running"
    def end(self,reason,invalidate=False):
        if invalidate:self.positive=False
        if invalidate:self.stock_candidate=False
        self.reason=reason;self.stopped=True
    def timeout(self):
        now=self.clock()
        if self.departure is None and now-self.start>=self.p["transfer_seconds"]:
            self.end("departure_timeout")
        elif self.departure is not None and now-self.departure>=self.p["observe_seconds"]:
            self.end("observation_timeout")
        return self.stopped
    def event(self,event,device=None,reader=None):
        need(not self.stopped,"event_after_stop")
        a,path,sub,typ,seq,address=event
        need(seq==self.seq+1,"event_sequence_gap_or_duplicate")
        self.seq=seq
        if sub=="usb" and typ=="usb_interface" and a=="bind" and self.exp is not None:
            need(not path.startswith(self.exp.path[4:]+"/"),"experiment_interface_claimed")
        if sub!="usb" or typ!="usb_device":return
        path="/sys"+path
        if a=="remove":
            need(path in self.devs,"unknown_remove")
            old=self.devs.pop(path)
            need(address==(old.bus,old.address,old.ident),"event_generation_mismatch")
            need(old.port==target_port(self.p),"unexpected_usb_remove")
            if self.departure is None and old==self.fb:
                self.departure=self.clock();return
            need(self.positive and old==self.exp and not self.disconnected,
                 "unexpected_target_remove")
            self.disconnected=True;return
        if a=="add":
            need(path not in self.devs and device is not None and device.path==path,
                 "duplicate_or_stale_add")
            need(address==(device.bus,device.address,device.ident),"event_generation_mismatch")
            self.devs[path]=device
            need(len(shared(self.devs))<=1,"shared_id_collision")
            need(device.port==target_port(self.p) and self.departure is not None,
                 "unexpected_usb_add")
            if device.ident==SHARED:
                need(self.exp is None and not self.positive and reader is not None,
                     "duplicate_descriptor")
                need(len(shared(self.devs))==1,"shared_id_collision")
                need(matches(reader(device)),"full_descriptor_mismatch")
                self.exp=device;self.positive=True;return
            need(device.ident==self.p["stock_id"] and
                 (self.exp is None or self.disconnected) and not shared(self.devs),
                 "unexpected_target_identity")
            # Mere USB identity is NOT verified stock boot or reset cause.
            self.stock_candidate=True;self.end("stock_usb_candidate");return
        # Expected Linux device bind/unbind notifications are not new
        # enumerations. Require same current generation; all other actions stop.
        if a in ("bind","unbind","change"):
            need(path in self.devs and device==self.devs[path] and
                 address==(device.bus,device.address,device.ident),"unexpected_usb_change")
            return
        raise Stop("unexpected_usb_action")
    def outcome(self):
        return {"profile":PROFILE,"release":RELEASE,"native_positive":self.positive,
                "stock_usb_candidate":self.stock_candidate,"stock_verified":False,
                "timing":"INCONCLUSIVE","reason":self.reason,
                "manual_or_abort":self.reason=="operator_abort",
                "departure_observed":self.departure is not None,
                "private_use_warning":WARNING}

class Linux:
    """Explicit live backend. Never constructed by the offline tests."""
    def __init__(self):
        need(platform.system()=="Linux" and platform.machine() in ("x86_64","aarch64")
             and ctypes.sizeof(Control)==24,"unsupported_host_abi")
        self.sock=socket.socket(socket.AF_NETLINK,socket.SOCK_DGRAM,15)
        try:
            self.sock.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
            self.sock.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,4*1024*1024)
            self.sock.bind((0,1));self.sock.setblocking(False)
        except BaseException:
            self.sock.close();raise
    def close(self):self.sock.close()
    @staticmethod
    def seq():return int(Path("/sys/kernel/uevent_seqnum").read_text().strip())
    @staticmethod
    def device(path):
        p=Path(path)
        need(p.resolve(strict=True)==p and str(p).startswith("/sys/devices/"),"sysfs_path")
        def attr(k):return (p/k).read_text(encoding="ascii").strip()
        chain=attr("devpath")
        # Root hubs inventory too, but not a candidate physical downstream port.
        root=p
        while not re.fullmatch(r"usb[1-9][0-9]*",root.name):
            need(root!=root.parent,"root_hub_missing");root=root.parent
        need(chain=="0" or CHAIN.fullmatch(chain),"sysfs_port")
        ident=attr("idVendor")+":"+attr("idProduct")
        need(ID.fullmatch(ident),"sysfs_identity")
        bus,address=int(attr("busnum")),int(attr("devnum"))
        speed_text=attr("speed")
        need(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",speed_text),"sysfs_speed")
        speed=float(speed_text)
        need(1<=bus<=999 and 1<=address<=127,"sysfs_address")
        return Device(str(p),str(root.parent),str(root),chain,ident,bus,address,p.stat().st_ino,speed)
    @staticmethod
    def isolation():
        # Presence alone is a stop, even if the driver is not currently
        # bound. This is a guard, not proof that all userspace probes are off.
        for p in ("/sys/bus/usb/drivers/cdc_acm","/sys/module/cdc_acm",
                  "/sys/bus/usb/drivers/usbserial_generic","/sys/module/usbserial"):
            try:os.lstat(p)
            except FileNotFoundError:continue
            raise Stop("serial_driver_present")
    def inventory(self):
        self.isolation()
        before=self.seq();out={}
        for link in Path("/sys/bus/usb/devices").iterdir():
            # Kernel USB device names, never interface names; unknown entry
            # is an incomplete inventory, not a reason to silently skip it.
            if re.fullmatch(r"[0-9]+-[0-9]+(?:\.[0-9]+)*:[0-9]+\.[0-9]+",link.name):
                continue
            need(re.fullmatch(r"usb[1-9][0-9]*|[0-9]+-[0-9]+(?:\.[0-9]+)*",link.name),
                 "inventory_unknown_entry")
            path=str(link.resolve(strict=True));d=self.device(path)
            need(path not in out,"inventory_duplicate");out[path]=d
        for d in shared(out):
            for entry in Path(d.path).iterdir():
                if re.fullmatch(re.escape(Path(d.path).name)+r":[0-9]+\.[0-9]+",entry.name):
                    try:os.lstat(entry/"driver")
                    except FileNotFoundError:continue
                    raise Stop("experiment_interface_claimed")
        self.isolation()
        need(before==self.seq(),"inventory_race")
        need(len({(d.bus,d.address) for d in out.values()})==len(out),"inventory_duplicate_address")
        return before,out
    def receive(self):
        try:
            raw,anc,flags,addr=self.sock.recvmsg(65536,socket.CMSG_SPACE(12))
        except BlockingIOError:return None
        need(not flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC),"event_truncated")
        credentials=[struct.unpack("3i",data) for level,typ,data in anc
            if level==socket.SOL_SOCKET and typ==socket.SCM_CREDENTIALS and len(data)==12]
        need(addr==(0,1) and credentials==[(0,0,0)],"event_not_kernel")
        return parse_event(raw)
    def descriptors(self,d,deadline,expected):
        need(d.ident==SHARED and d.speed==480,"descriptor_identity")
        before,snapshot=self.inventory()
        need(snapshot==expected and snapshot.get(d.path)==d and shared(snapshot)==[d],"descriptor_inventory")
        # Pin the actual enumeration with open fd + inode, and check the
        # complete inventory/sequence again afterwards. No stock usbfs open.
        path="/dev/bus/usb/%03d/%03d"%(d.bus,d.address)
        fd=os.open(path,os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
        try:
            st=os.fstat(fd)
            need(stat.S_ISCHR(st.st_mode) and os.major(st.st_rdev)==189 and
                 os.minor(st.st_rdev)==(d.bus-1)*128+d.address-1,"usbfs_node")
            need(self.device(d.path)==d and self.seq()==before,"descriptor_race")
            libc=ctypes.CDLL(None,use_errno=True)
            ioctl=libc.ioctl;ioctl.argtypes=(ctypes.c_int,ctypes.c_ulong,ctypes.POINTER(Control))
            ioctl.restype=ctypes.c_int
            request=(3<<30)|(ctypes.sizeof(Control)<<16)|(ord("U")<<8)
            def get(typ,index,lang):
                need((typ in (1,2,6,7,15) and index==lang==0) or
                     (typ==3 and ((index==0 and lang==0) or (1<=index<=6 and lang==0x409))),
                     "request_not_allowed")
                need(self.seq()==before,"descriptor_race")
                remaining=int((deadline-time.monotonic())*1000)
                need(remaining>0,"descriptor_deadline")
                data=(ctypes.c_ubyte*255)()
                ctrl=Control(0x80,6,(typ<<8)|index,lang,255,min(remaining,500),
                             ctypes.cast(data,ctypes.c_void_p))
                n=ioctl(fd,request,ctypes.byref(ctrl))
                need(0<n<=255,"descriptor_transfer")
                need(self.seq()==before,"descriptor_race")
                return bytes(data[:n])
            result=read_descriptors(get,d.speed)
            need(time.monotonic()<deadline,"descriptor_deadline")
            after,check=self.inventory()
            need(after==before and check==snapshot,"descriptor_race")
            return result
        finally:os.close(fd)

def observe(p,backend_factory=Linux,clock=time.monotonic,wait=None):
    # Subscribe before inventory, reconcile all subsequent kernel sequence
    # numbers. Any gap/overflow, race or unidentified event invalidates evidence.
    p=preflight(p)
    backend=backend_factory();trial=None;seen_new=False;last_old=0
    if wait is None:wait=lambda:bool(select.select([backend.sock],[],[],0.1)[0])
    try:
        seq,devs=backend.inventory()
        trial=Trial(p,devs,seq,clock)
        print(json.dumps({"ready":True,"profile":PROFILE,"release":RELEASE,
                          "warning":WARNING}),flush=True)
        # Coordinator alone dispatches after ready. No device command here.
        while not trial.timeout():
            if not wait():
                # A dropped final event is caught even without a next event.
                if backend.seq()!=trial.seq:
                    # Allow a single pending packet race; next iteration
                    # must see it, otherwise abort, never infer from silence.
                    if not wait():
                        raise Stop("event_sequence_gap_or_duplicate")
                continue
            event=backend.receive()
            if event is None:continue
            if trial.timeout():break
            a,path,sub,typ,n,address=event
            if n<=seq:
                need(not seen_new and n>last_old,"stale_event")
                last_old=n;continue # pre-snapshot queue only, covered by inventory
            seen_new=True
            device=None
            if sub=="usb" and typ=="usb_device" and a in ("add","bind","unbind","change"):
                device=backend.device("/sys"+path)
                need(address==(device.bus,device.address,device.ident),"event_generation_mismatch")
            before_state=(trial.departure is not None,trial.positive,trial.disconnected,trial.stock_candidate)
            trial.event(event,device,lambda d:backend.descriptors(d,
                trial.departure+p["observe_seconds"],dict(trial.devs)))
            # On every processed USB-device event reconcile full inventory.
            # If later events raced the snapshot, stop rather than assign
            # a historical event to a newer device. No retry or rescan.
            if sub=="usb" and typ=="usb_device":
                q,actual=backend.inventory()
                need(actual==trial.devs,"event_inventory_mismatch")
                # Newer unrelated kernel events may be queued; they still
                # must arrive contiguously. USB generation changes fail above.
                need(q>=trial.seq,"event_inventory_sequence")
            after_state=(trial.departure is not None,trial.positive,trial.disconnected,trial.stock_candidate)
            for old,new,label in zip(before_state,after_state,("departure","descriptor_match","descriptor_disconnect","stock_usb_candidate")):
                if new and not old:
                    print(json.dumps({"event":label,"provisional":True,"receipt_ms":int((clock()-trial.start)*1000),
                                      "timing":"INCONCLUSIVE"}),flush=True)
            if trial.stopped:break
        # After a stock candidate, ordinary interface/bind notifications
        # can still be queued. Drain only already pending events, with no
        # extra observation window and no descriptor reads. Any new USB
        # device generation invalidates the result.
        if trial.stock_candidate:
            until=min(clock()+0.5,trial.departure+p["observe_seconds"])
            while clock()<until:
                q,actual=backend.inventory()
                need(actual==trial.devs and q>=trial.seq,"final_event_ambiguity")
                if q==trial.seq:break
                event=backend.receive()
                if event is None:raise Stop("final_event_ambiguity")
                a,path,sub,typ,n,address=event
                need(n==trial.seq+1,"final_event_ambiguity")
                if sub=="usb" and typ=="usb_interface" and a=="bind" and trial.exp is not None:
                    need(not path.startswith(trial.exp.path[4:]+"/"),"experiment_interface_claimed")
                if sub=="usb" and typ=="usb_device":
                    d=trial.devs.get("/sys"+path)
                    need(a in ("bind","unbind","change") and d is not None and
                         address==(d.bus,d.address,d.ident),"final_event_ambiguity")
                trial.seq=n
        q,actual=backend.inventory()
        need(actual==trial.devs and q==trial.seq,"final_event_ambiguity")
    except KeyboardInterrupt:
        if trial is None:raise Stop("operator_abort") from None
        # Preserve a previously matched descriptor only if no unseen
        # kernel event/inventory change exists at the abort boundary.
        try:
            q,actual=backend.inventory()
            clean=q==trial.seq and actual==trial.devs
        except (OSError,ValueError,Stop):clean=False
        trial.end("operator_abort",invalidate=not clean)
    except (OSError,ValueError,Stop) as e:
        reason=str(e) if isinstance(e,Stop) else "host_read_or_event_failure"
        if trial is None:raise Stop(reason) from None
        trial.end(reason,invalidate=True)
    finally:backend.close()
    return trial.outcome()

def unique_object(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"preflight_duplicate_key");out[k]=v
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observe",action="store_true")
    parser.add_argument("--preflight",type=Path)
    args=parser.parse_args()
    if not args.observe or args.preflight is None:parser.error("explicit --observe and private --preflight required")
    try:
        # No USB access until explicit preflight validates. File is private
        # owner/coordinator attestation, not proof of physical preparation.
        p=preflight(json.loads(args.preflight.read_text(),object_pairs_hook=unique_object))
        result=observe(p)
    except (OSError,ValueError,Stop,KeyboardInterrupt) as e:
        result={"profile":PROFILE,"release":RELEASE,"native_positive":False,
                "stock_verified":False,"timing":"INCONCLUSIVE",
                "reason":str(e) if isinstance(e,Stop) else "preflight_or_host_failure"}
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0 if result.get("native_positive") and result.get("stock_usb_candidate") else 1
if __name__=="__main__":raise SystemExit(main())
