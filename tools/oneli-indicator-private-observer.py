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
import errno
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
import sys
import time

PROFILE = "N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1"
RELEASE = "7.3.0-rc6-uartdiag-g839fbb81db10"
PRODUCT = "ONELI_NATIVE_PRIVATE_026dc943_V1"
SHARED = "1209:0001"
WARNING = "Shared private in-house test ID only; never distribute, sell or manufacture."
MATCHER_SHA = "f6cb9220615601a5b1eb00e8865ddc44d59137ba08c4e10ecd6c6479a75fdd23"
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
class SequenceFailure(Stop):
    def __init__(self,expected,observed,source):
        super().__init__("event_sequence_gap_or_duplicate")
        self.expected=expected;self.observed=observed;self.source=source
    def details(self,phase):
        return {"phase":phase,"source":self.source,"expected":self.expected,"observed":self.observed}
def require_sequence(last,n):
    if n!=last+1:raise SequenceFailure(last+1,n,"packet")
def check_pending(backend,last,wait):
    current=host_call("uevent_seqnum",backend.seq)
    if current!=last and (current<last or not host_call("event_wait",wait)):
        raise SequenceFailure(last+1,current,"counter_without_packet")
class HostFailure(Stop):
    """Sanitized failure. Never retain exception text, paths or raw packets."""
    def __init__(self,operation,error,reason="host_read_or_event_failure"):
        super().__init__(reason)
        self.operation=operation
        self.category=("os_error" if isinstance(error,OSError) else
                       "unicode_error" if isinstance(error,UnicodeError) else
                       "value_error" if isinstance(error,ValueError) else "runtime_error")
        number=getattr(error,"errno",None) if isinstance(error,OSError) else None
        self.number=number if type(number) is int and 0<number<=4095 else None
    def details(self,phase,action=None):
        return {"phase":phase,"operation":self.operation,"category":self.category,
                "errno":self.number,"errno_name":errno.errorcode.get(self.number),
                "usb_action":action}
def host_call(operation,fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except (OSError,ValueError) as e:raise HostFailure(operation,e) from None
def resolve_path(operation,p):
    try:return host_call(operation,p.resolve,strict=True)
    except RuntimeError as e:raise HostFailure(operation,e) from None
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
        self.host_failure=None;self.cleanup_failure=None;self.sequence_failure=None
        self.fb_unbound=False;self.pending_departure=None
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
        require_sequence(self.seq,seq)
        self.seq=seq
        if sub=="usb" and typ=="usb_interface" and a=="bind" and self.exp is not None:
            need(not path.startswith(self.exp.path[4:]+"/"),"experiment_interface_claimed")
        if self.fb_unbound and self.departure is None and sub=="usb" and typ=="usb_interface":
            if path.startswith(self.fb.path[4:]+"/"):
                need(a in ("unbind","remove"),"fastboot_teardown_ambiguous")
        if sub!="usb" or typ!="usb_device":return
        path="/sys"+path
        if self.departure is None and a=="unbind" and path==self.fb.path:
            need(not self.fb_unbound and self.devs.get(path)==self.fb,"fastboot_teardown_ambiguous")
            need(address==(self.fb.bus,self.fb.address,self.fb.ident),"event_generation_mismatch")
            need(device is None or device==self.fb,"event_generation_mismatch")
            # Provisional only. No removal, departure, descriptor or stock
            # evidence until matching remove and complete inventory agree.
            self.fb_unbound=True;return
        if self.fb_unbound and self.departure is None:
            need(a=="remove" and path==self.fb.path,"fastboot_teardown_ambiguous")
        if a=="remove":
            need(path in self.devs,"unknown_remove")
            old=self.devs.pop(path)
            need(address==(old.bus,old.address,old.ident),"event_generation_mismatch")
            need(old.port==target_port(self.p),"unexpected_usb_remove")
            if self.departure is None and old==self.fb:
                self.pending_departure=self.clock();return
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
                need(not (device.path==self.fb.path and device.inode==self.fb.inode),"stale_device_generation")
                need(self.exp is None and not self.positive and reader is not None,
                     "duplicate_descriptor")
                need(len(shared(self.devs))==1,"shared_id_collision")
                need(matches(reader(device)),"full_descriptor_mismatch")
                self.exp=device;self.positive=True;return
            need(device.ident==self.p["stock_id"] and
                 (self.exp is None or self.disconnected) and not shared(self.devs),
                 "unexpected_target_identity")
            need(not (device.path==self.fb.path and device.inode==self.fb.inode),"stale_device_generation")
            # Mere USB identity is NOT verified stock boot or reset cause.
            self.stock_candidate=True;self.end("stock_usb_candidate");return
        # Expected Linux device bind/unbind notifications are not new
        # enumerations. Require same current generation; all other actions stop.
        if a in ("bind","unbind","change"):
            need(path in self.devs and device==self.devs[path] and
                 address==(device.bus,device.address,device.ident),"unexpected_usb_change")
            return
        raise Stop("unexpected_usb_action")
    def confirm_departure(self):
        if self.pending_departure is not None:
            self.departure=self.pending_departure;self.pending_departure=None
    def outcome(self):
        result={"profile":PROFILE,"release":RELEASE,"native_positive":self.positive,
                "stock_usb_candidate":self.stock_candidate,"stock_verified":False,
                "timing":"INCONCLUSIVE","reason":self.reason,
                "manual_or_abort":self.reason=="operator_abort",
                "departure_observed":self.departure is not None,
                "private_use_warning":WARNING}
        if self.host_failure is not None:result["host_failure"]=self.host_failure
        if self.cleanup_failure is not None:result["cleanup_failure"]=self.cleanup_failure
        if self.sequence_failure is not None:result["sequence_failure"]=self.sequence_failure
        return result

def check_host_abi():
    need(platform.system()=="Linux" and platform.machine() in ("x86_64","aarch64")
         and ctypes.sizeof(Control)==24,"unsupported_host_abi")

class Linux:
    """Explicit live backend. Never constructed by the offline tests."""
    def __init__(self):
        check_host_abi()
        self.sock=host_call("netlink_socket",socket.socket,socket.AF_NETLINK,socket.SOCK_DGRAM,15)
        try:
            host_call("netlink_passcred",self.sock.setsockopt,socket.SOL_SOCKET,socket.SO_PASSCRED,1)
            host_call("netlink_rcvbuf",self.sock.setsockopt,socket.SOL_SOCKET,socket.SO_RCVBUF,4*1024*1024)
            host_call("netlink_bind",self.sock.bind,(0,1))
            host_call("netlink_nonblocking",self.sock.setblocking,False)
        except BaseException:
            try:self.sock.close()
            except OSError:pass # preserve primary setup failure
            raise
    def close(self):host_call("netlink_close",self.sock.close)
    @staticmethod
    def seq():
        value=host_call("uevent_seqnum_read",Path("/sys/kernel/uevent_seqnum").read_text)
        return host_call("uevent_seqnum_parse",int,value.strip())
    @staticmethod
    def device(path):
        p=Path(path)
        need(resolve_path("sysfs_device_resolve",p)==p and str(p).startswith("/sys/devices/"),"sysfs_path")
        def attr(k):
            return host_call("sysfs_read_"+k,(p/k).read_text,encoding="ascii").strip()
        chain=attr("devpath")
        # Root hubs inventory too, but not a candidate physical downstream port.
        root=p
        while not re.fullmatch(r"usb[1-9][0-9]*",root.name):
            need(root!=root.parent,"root_hub_missing");root=root.parent
        need(chain=="0" or CHAIN.fullmatch(chain),"sysfs_port")
        ident=attr("idVendor")+":"+attr("idProduct")
        need(ID.fullmatch(ident),"sysfs_identity")
        bus=host_call("sysfs_parse_busnum",int,attr("busnum"))
        address=host_call("sysfs_parse_devnum",int,attr("devnum"))
        speed_text=attr("speed")
        need(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",speed_text),"sysfs_speed")
        speed=host_call("sysfs_parse_speed",float,speed_text)
        need(1<=bus<=999 and 1<=address<=127,"sysfs_address")
        inode=host_call("sysfs_device_stat",p.stat).st_ino
        return Device(str(p),str(root.parent),str(root),chain,ident,bus,address,inode,speed)
    @staticmethod
    def isolation():
        # Presence alone is a stop, even if the driver is not currently
        # bound. This is a guard, not proof that all userspace probes are off.
        for p in ("/sys/bus/usb/drivers/cdc_acm","/sys/module/cdc_acm",
                  "/sys/bus/usb/drivers/usbserial_generic","/sys/module/usbserial"):
            try:os.lstat(p)
            except FileNotFoundError:continue
            except (OSError,ValueError) as e:raise HostFailure("serial_driver_lstat",e) from None
            raise Stop("serial_driver_present")
    def inventory(self):
        self.isolation()
        before=self.seq();out={}
        for link in host_call("inventory_list",lambda:list(Path("/sys/bus/usb/devices").iterdir())):
            # Kernel USB device names, never interface names; unknown entry
            # is an incomplete inventory, not a reason to silently skip it.
            if re.fullmatch(r"[0-9]+-[0-9]+(?:\.[0-9]+)*:[0-9]+\.[0-9]+",link.name):
                continue
            need(re.fullmatch(r"usb[1-9][0-9]*|[0-9]+-[0-9]+(?:\.[0-9]+)*",link.name),
                 "inventory_unknown_entry")
            path=str(resolve_path("inventory_link_resolve",link));d=self.device(path)
            need(path not in out,"inventory_duplicate");out[path]=d
        for d in shared(out):
            for entry in host_call("interface_list",lambda:list(Path(d.path).iterdir())):
                if re.fullmatch(re.escape(Path(d.path).name)+r":[0-9]+\.[0-9]+",entry.name):
                    try:os.lstat(entry/"driver")
                    except FileNotFoundError:continue
                    except (OSError,ValueError) as e:raise HostFailure("interface_driver_lstat",e) from None
                    raise Stop("experiment_interface_claimed")
        self.isolation()
        need(before==self.seq(),"inventory_race")
        need(len({(d.bus,d.address) for d in out.values()})==len(out),"inventory_duplicate_address")
        return before,out
    def receive(self):
        try:
            raw,anc,flags,addr=self.sock.recvmsg(65536,socket.CMSG_SPACE(12))
        except BlockingIOError:return None
        except (OSError,ValueError) as e:raise HostFailure("netlink_receive",e) from None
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
        fd=host_call("usbfs_open",os.open,path,os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
        try:
            st=host_call("usbfs_fstat",os.fstat,fd)
            need(stat.S_ISCHR(st.st_mode) and os.major(st.st_rdev)==189 and
                 os.minor(st.st_rdev)==(d.bus-1)*128+d.address-1,"usbfs_node")
            need(self.device(d.path)==d and self.seq()==before,"descriptor_race")
            libc=host_call("usbfs_libc",ctypes.CDLL,None,use_errno=True)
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
                n=host_call("usbfs_control",ioctl,fd,request,ctypes.byref(ctrl))
                if n<0:raise HostFailure("usbfs_control",OSError(ctypes.get_errno(),"transfer"),"descriptor_transfer")
                need(0<n<=255,"descriptor_transfer")
                need(self.seq()==before,"descriptor_race")
                return bytes(data[:n])
            result=read_descriptors(get,d.speed)
            need(time.monotonic()<deadline,"descriptor_deadline")
            after,check=self.inventory()
            need(after==before and check==snapshot,"descriptor_race")
            return result
        finally:
            pending=sys.exc_info()[0] is not None
            try:host_call("usbfs_close",os.close,fd)
            except HostFailure:
                if not pending:raise

def observe(p,backend_factory=Linux,clock=time.monotonic,wait=None):
    # Subscribe before inventory, reconcile all subsequent kernel sequence
    # numbers. Any gap/overflow, race or unidentified event invalidates evidence.
    p=preflight(p)
    backend=host_call("backend_open",backend_factory);trial=None;seen_new=False;last_old=0
    phase="baseline";action=None
    if wait is None:wait=lambda:bool(select.select([backend.sock],[],[],0.1)[0])
    try:
        seq,devs=host_call("inventory",backend.inventory)
        trial=Trial(p,devs,seq,clock)
        print(json.dumps({"ready":True,"profile":PROFILE,"release":RELEASE,
                          "warning":WARNING,"launch_cue":"WATCH HANDSET NOW; coordinator may dispatch only the reviewed single trial",
                          **host_provenance()}),flush=True)
        # Coordinator alone dispatches after ready. No device command here.
        while not trial.timeout():
            phase="waiting";action=None
            if not host_call("event_wait",wait):
                # A dropped final event is caught even without a next event.
                # A single pending-packet wait is unchanged; a gap never passes.
                check_pending(backend,trial.seq,wait)
                continue
            phase="event_receive"
            event=host_call("event_receive",backend.receive)
            if event is None:continue
            if trial.timeout():break
            a,path,sub,typ,n,address=event
            if n<=seq:
                need(not seen_new and n>last_old,"stale_event")
                last_old=n;continue # pre-snapshot queue only, covered by inventory
            seen_new=True
            require_sequence(trial.seq,n) # before any live device lookup
            phase="event_device"
            if sub=="usb" and typ=="usb_device":
                action=a if a in ("add","remove","bind","unbind","change") else "other"
            device=None
            fb_unbind=(sub=="usb" and typ=="usb_device" and a=="unbind" and
                       trial.departure is None and "/sys"+path==trial.fb.path)
            if fb_unbind:
                need(not trial.fb_unbound and trial.devs.get(trial.fb.path)==trial.fb,
                     "fastboot_teardown_ambiguous")
                need(address==(trial.fb.bus,trial.fb.address,trial.fb.ident),"event_generation_mismatch")
                try:device=host_call("device",backend.device,trial.fb.path)
                except HostFailure as e:
                    # Only the authenticated, cached Fastboot generation can
                    # lose attributes here. No generic I/O or permission bypass.
                    if not (e.number==errno.ENOENT and e.operation in (
                            "device","sysfs_device_resolve","sysfs_device_stat",
                            "sysfs_read_devpath","sysfs_read_idVendor","sysfs_read_idProduct",
                            "sysfs_read_busnum","sysfs_read_devnum","sysfs_read_speed")):raise
            elif sub=="usb" and typ=="usb_device" and a in ("add","bind","unbind","change"):
                need(not (trial.fb_unbound and trial.departure is None),"fastboot_teardown_ambiguous")
                device=host_call("device",backend.device,"/sys"+path)
                need(address==(device.bus,device.address,device.ident),"event_generation_mismatch")
            before_state=(trial.departure is not None,trial.positive,trial.disconnected,trial.stock_candidate)
            phase="event_process"
            trial.event(event,device,lambda d:host_call("descriptors",backend.descriptors,d,
                trial.departure+p["observe_seconds"],dict(trial.devs)))
            # Only the cached Fastboot unbind defers the full inventory to
            # its matching remove. The kernel can already have removed attrs
            # or the bus link when unbind is received. No other USB device
            # transition may intervene; no descriptors or ready evidence here.
            # At remove, and every other USB-device event, require complete
            # current inventory. A snapshot ahead/behind in USB generations
            # is ambiguous, never accepted or retried.
            if sub=="usb" and typ=="usb_device" and not fb_unbind:
                phase="event_inventory"
                q,actual=host_call("inventory",backend.inventory)
                need(actual==trial.devs,"event_inventory_mismatch")
                # Newer unrelated kernel events may be queued; they still
                # must arrive contiguously. USB generation changes fail above.
                need(q>=trial.seq,"event_inventory_sequence")
                trial.confirm_departure()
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
        phase="final_inventory";action=None
        need(not (trial.fb_unbound and trial.departure is None),"fastboot_remove_unconfirmed")
        if trial.stock_candidate:
            until=min(clock()+0.5,trial.departure+p["observe_seconds"])
            while clock()<until:
                phase="final_inventory"
                q,actual=host_call("inventory",backend.inventory)
                need(actual==trial.devs and q>=trial.seq,"final_event_ambiguity")
                if q==trial.seq:break
                phase="final_event_receive"
                event=host_call("event_receive",backend.receive)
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
        phase="final_inventory"
        q,actual=host_call("inventory",backend.inventory)
        need(actual==trial.devs and q==trial.seq,"final_event_ambiguity")
    except KeyboardInterrupt:
        if trial is None:raise Stop("operator_abort") from None
        # Preserve a previously matched descriptor only if no unseen
        # kernel event/inventory change exists at the abort boundary.
        try:
            q,actual=host_call("inventory",backend.inventory)
            clean=q==trial.seq and actual==trial.devs and not (trial.fb_unbound and trial.departure is None)
        except (OSError,ValueError,Stop) as e:
            clean=False
            if isinstance(e,HostFailure):trial.host_failure=e.details("abort_inventory")
        trial.end("operator_abort",invalidate=not clean)
    except (OSError,ValueError,Stop) as e:
        if not isinstance(e,Stop):e=HostFailure("observer_loop",e)
        if trial is None:
            if isinstance(e,HostFailure):e.phase=phase
            raise e from None
        if isinstance(e,HostFailure):trial.host_failure=e.details(phase,action)
        if isinstance(e,SequenceFailure):trial.sequence_failure=e.details(phase)
        trial.end(str(e),invalidate=True)
    finally:
        pending=sys.exc_info()[0] is not None
        try:host_call("backend_close",backend.close)
        except HostFailure as e:
            if not pending:
                if trial is None:raise
                if trial.host_failure is None and trial.reason=="stock_usb_candidate":
                    trial.host_failure=e.details("cleanup")
                    trial.end(str(e),invalidate=True)
                else:
                    trial.cleanup_failure=e.details("cleanup")
                    trial.end(trial.reason,invalidate=True)
    return trial.outcome()

def host_provenance():
    # Host kernel, not the handset kernel. No USB/sysfs inventory access.
    return {"host_kernel_release":platform.release(),"host_arch":platform.machine(),
            "host_python":platform.python_version()}

def netlink_preflight(backend_factory=Linux,clock=time.monotonic,wait=None):
    """Passive host-only sample. No USB inventory, device read or control.
    A quiet sample cannot demonstrate delivery; a gap is always a failure.
    """
    check_host_abi()
    backend=host_call("backend_open",backend_factory)
    if wait is None:wait=lambda:bool(select.select([backend.sock],[],[],0.1)[0])
    count=0;old=0;last_old=0;phase="netlink_baseline"
    try:
        baseline=last=host_call("uevent_seqnum",backend.seq)
        end=clock()+3
        while clock()<end:
            phase="netlink_wait"
            if not host_call("event_wait",wait):
                check_pending(backend,last,wait)
                continue
            phase="netlink_receive"
            event=host_call("event_receive",backend.receive)
            if event is None:continue
            n=event[4]
            if n<=baseline:
                need(not count and n>last_old,"stale_event")
                last_old=n;old+=1;continue
            require_sequence(last,n);last=n;count+=1
        phase="netlink_final"
        current=host_call("uevent_seqnum",backend.seq)
        if current!=last:raise SequenceFailure(last+1,current,"final_counter")
        return {"netlink_check":"PASS" if count else "INCONCLUSIVE",
                "post_baseline_events":count,"pre_baseline_events":old,
                "ready":False,"live_usb_checked":False,**host_provenance()}
    except (HostFailure,SequenceFailure) as e:
        e.phase=phase;raise
    finally:
        pending=sys.exc_info()[0] is not None
        try:host_call("backend_close",backend.close)
        except HostFailure:
            if not pending:raise

def unique_object(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"preflight_duplicate_key");out[k]=v
    return out

def load_preflight(path):
    raw=host_call("preflight_read",path.read_text)
    return preflight(host_call("preflight_json",json.loads,raw,object_pairs_hook=unique_object))
def operator_ready():
    print("Position yourself to watch the handset LED. Type READY only when watching and able to signal the coordinator. Do not dispatch until the observer prints ready:true and the launch cue.",file=sys.stderr,flush=True)
    reply=host_call("operator_ack_read",sys.stdin.readline)
    need(reply.rstrip("\r\n")=="READY","operator_not_ready")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--observe",action="store_true")
    mode.add_argument("--check-netlink",action="store_true",
                      help="passive host netlink sample; no USB inventory or controls")
    mode.add_argument("--check-offline",action="store_true",
                      help="check host ABI and optional preflight syntax, no USB or netlink access")
    parser.add_argument("--preflight",type=Path)
    args=parser.parse_args()
    if not (args.check_offline or args.check_netlink) and (not args.observe or args.preflight is None):
        parser.error("explicit --observe and private --preflight required, or --check-offline/--check-netlink")
    phase="offline_check" if args.check_offline else "netlink_check" if args.check_netlink else "preflight"
    try:
        p=load_preflight(args.preflight) if args.preflight is not None else None
        if args.check_offline:
            check_host_abi()
            print(json.dumps({"offline_check":"PASS","ready":False,"profile":PROFILE,"release":RELEASE,
                              "preflight_schema_checked":p is not None,"live_usb_checked":False,
                              "netlink_checked":False,"operator_acknowledged":False,**host_provenance()},sort_keys=True),flush=True)
            return 0
        if args.check_netlink:
            result=netlink_preflight()
            print(json.dumps(result,sort_keys=True),flush=True)
            return 0 if result["netlink_check"]=="PASS" else 1
        phase="operator_ack"
        operator_ready()
        phase="backend_open"
        result=observe(p)
    except (OSError,ValueError,Stop,KeyboardInterrupt) as e:
        if isinstance(e,(OSError,ValueError)):e=HostFailure("cli",e)
        result={"profile":PROFILE,"release":RELEASE,"native_positive":False,
                "stock_usb_candidate":False,"stock_verified":False,"departure_observed":False,
                "timing":"INCONCLUSIVE",
                "reason":str(e) if isinstance(e,Stop) else "operator_abort"}
        if isinstance(e,HostFailure):result["host_failure"]=e.details(getattr(e,"phase",phase))
        if isinstance(e,SequenceFailure):result["sequence_failure"]=e.details(getattr(e,"phase",phase))
        if args.check_netlink:result.update(netlink_check="FAIL",ready=False,live_usb_checked=False,**host_provenance())
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0 if result.get("native_positive") and result.get("stock_usb_candidate") else 1
if __name__=="__main__":raise SystemExit(main())
