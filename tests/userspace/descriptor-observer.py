#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline observer over synthetic events, not a USB/boot command runner."""
from dataclasses import dataclass

PROFILE="N1_DISCARD_DESCRIPTOR_FIXTURE_V1"
RELEASE="7.3.0-rc6-g781ee925acae"
FIXED=dict(vid=0xffff,pid=0xfffe,product="ONELI_NATIVE_DESCRIPTOR_V1",
           serial=None,bcd_device=0x0100,device_class=(0xef,2,1),
           configurations=1,interfaces=((2,2,1),(10,0,0)))
# Fixture IDs only; a real approved VID/PID must be separately bound.
@dataclass
class Trial:
    port:str
    profile:str=PROFILE
    release:str=RELEASE
    used:bool=False
    departed:bool=False
    positive:bool=False
    returned:bool=False
    stopped:bool=False
    manual:bool=False
    def begin(self,*,exact_image,stock_a,recovery_ready,operator_present):
        if self.used or self.stopped or self.profile!=PROFILE or self.release!=RELEASE:
            return False
        if not all(x is True for x in (exact_image,stock_a,recovery_ready,operator_present)):
            self.stopped=True;return False
        self.used=True;return True
    def event(self,kind,*,port=None,fresh=False,descriptor=None,stock_verified=False):
        if kind=="manual":
            self.manual=True;self.stopped=True;return
        if self.stopped or not self.used:return
        if kind in ("timeout","unexpected","failed-return"):
            self.stopped=True;return
        if port!=self.port or not fresh:
            self.stopped=True;return
        if kind=="departure" and not self.departed:
            self.departed=True;return
        if kind=="descriptor" and self.departed and not self.positive and not self.returned:
            if descriptor==FIXED:
                self.positive=True;return
        if kind=="stock-return" and self.departed and not self.returned:
            self.returned=stock_verified is True
            self.stopped=True;return
        self.stopped=True
    def outcome(self):
        # A positive native descriptor is not causal reset evidence. Even
        # automatic return is not timing calibration in this experiment.
        return dict(native_positive=self.positive,verified_stock_return=self.returned,
                    manual_recovery=self.manual,timing="INCONCLUSIVE",stop=self.stopped)

def selftest():
    flags=dict(exact_image=True,stock_a=True,recovery_ready=True,operator_present=True)
    def trial():
        t=Trial("fixture-port");assert t.begin(**flags);assert not t.begin(**flags)
        return t
    def depart(t):t.event("departure",port=t.port,fresh=True)
    def descriptor(t,d=FIXED,fresh=True,port=None):
        t.event("descriptor",port=port or t.port,fresh=fresh,descriptor=d)
    t=trial();depart(t);descriptor(t);assert t.positive
    t.event("stock-return",port=t.port,fresh=True,stock_verified=True)
    assert t.outcome()==dict(native_positive=True,verified_stock_return=True,manual_recovery=False,timing="INCONCLUSIVE",stop=True)
    t=trial();depart(t);descriptor(t);t.event("manual");assert t.positive and t.manual and t.stopped
    t=trial();depart(t);t.event("timeout");assert not t.positive and t.stopped
    t=trial();depart(t);t.event("stock-return",port=t.port,fresh=True,stock_verified=True)
    assert not t.positive and t.stopped # never infer fallback
    t=trial();depart(t);descriptor(t);descriptor(t);assert t.positive and t.stopped
    t=trial();descriptor(t);assert not t.positive and t.stopped
    for key in FIXED:
        t=trial();depart(t);descriptor(t,dict(FIXED,**{key:"wrong"}))
        assert not t.positive and t.stopped,key
    for fresh,port in ((False,None),(True,"other")):
        t=trial();depart(t);descriptor(t,fresh=fresh,port=port);assert not t.positive and t.stopped
    for key in flags:
        t=Trial("fixture-port");assert not t.begin(**dict(flags,**{key:False}));assert t.stopped
    for kind in ("unexpected","failed-return"):
        t=trial();depart(t);t.event(kind);assert t.stopped
    t=trial();depart(t);descriptor(t);t.event("stock-return",port=t.port,fresh=True,stock_verified=False)
    assert t.positive and not t.returned and t.stopped
    assert Trial("fixture-port",profile="legacy").begin(**flags) is False
    assert Trial("fixture-port",release="old").begin(**flags) is False
    print("PASS simulated host matching, duplicate dispatch denial, silence/ambiguity/manual recovery inconclusive")
if __name__=="__main__":selftest()
