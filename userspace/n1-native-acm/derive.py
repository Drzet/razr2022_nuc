#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Derive the separate ACM entry from immutable, already-qualified sources.
Only exact anchored edits to the new variant; never modify n1-indicator.
"""
import hashlib
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
OLD=ROOT/"userspace/n1-indicator"
NEW=Path(__file__).resolve().parent
BASE="51e1183bbf256dd0cb42e9ccdc7ed93d1300272c"
PINS={
    "init.c":"8c3506c1106228cd5bfbdd5d3046e98708a30a89733c9fdf720acd41269cd49c",
    "contract.h":"a83156359dad3fa57e8396874a295d13b3df041d6b2333866179fcb9a96d49cb",
    "kernel.release":"c865012d70037eb3eca586ca7b185f54c1ccc4e44c0fcd50abe0ead4e244dd98",
    "linux.h":"e427b831d9df3ed8e71637388f75318a8a2244be6afbc0dd53512016a115cdc8",
    "milestone.h":"6ddd35ad700c01110b6fc51de0ad31e80d8ab90969ada3b61084676b68872da5",
    "transport.h":"29f442f5132408f5f753f26e4826830eecda321408b8141c5eed7eb150271757",
}
def sha(data):return hashlib.sha256(data).hexdigest()
def replace(s,a,b):
    if s.count(a)!=1:raise ValueError("derivation anchor: "+a)
    return s.replace(a,b)
def derive():
    source={}
    for name,digest in PINS.items():
        data=(OLD/name).read_bytes()
        if sha(data)!=digest:raise ValueError("baseline pin "+name)
        source[name]=data.decode("ascii")
    c=source["contract.h"]
    # Same approved VID/PID and descriptor layout, distinct product/marker
    # distinguish this experiment from the retained 41-second image.
    for a,b in [
        ("DESCRIPTOR_LAB_APPROVED 0","DESCRIPTOR_LAB_APPROVED 1"),
        ('DESC_VID "0xffff"','DESC_VID "0x1209"'),
        ('DESC_PID "0xfffe"','DESC_PID "0x0001"'),
        ('DESC_PRODUCT "ONELI_NATIVE_INDICATOR_FIXTURE_V1"','DESC_PRODUCT "ONELI_NATIVE_ACM_SESSION_V1"'),
        ('DESC_MARKER "N1_INDICATOR_DESCRIPTOR_FIXTURE_V1"','DESC_MARKER "N1_NATIVE_ACM_DESCRIPTOR_V1"'),
        ("DESC_SEND_MS=20000, DESC_CLEAN_MS=38000","DESC_SEND_MS=20000, DESC_CLEAN_MS=177000"),
    ]:c=replace(c,a,b)
    source["contract.h"]=c
    t=source["transport.h"]
    t=replace(t,"bool pinned,mountpoint,mounted,gadget,strings,config,function,linked,bind_attempt;",
        "bool pinned,mountpoint,mounted,gadget,strings,config,function,linked,bind_attempt,exit_requested;")
    t=replace(t,"static bool desc_real_step(","#include \"acm-linux.h\"\nstatic bool desc_real_step(")
    t=replace(t,"case OBSERVE_UNTIL:return until_ms(start+DESC_SEND_MS);",
        "case OBSERVE_UNTIL:return c->exit_requested=acm_session(c,start);")
    t=replace(t,"    descriptor_cycle(&ops,&context,start);",
        """    descriptor_cycle(&ops,&context,start);
    /* Notify parent only after explicit exit and complete checked cleanup. */
    if(context.exit_requested&&acm_mail&&!context.bind_attempt&&!context.linked&&
       !context.function&&!context.config&&!context.strings&&!context.gadget&&
       !context.mounted&&!context.mountpoint)
        atomic_store_explicit(acm_mail,1,memory_order_release);""")
    t=replace(t,"deadline!=start+41000","deadline!=start+ACM_RECOVERY_MS")
    source["transport.h"]=t
    p=source["init.c"]
    p=replace(p,"static const char indicator_marker[]",
        "static const char acm_marker[] __attribute__((used,retain))=ACM_MARKER;\nstatic const char indicator_marker[]")
    p=replace(p,"    descriptor_launch(identity,report,start,deadline);",
        """    bool interactive=acm_native_admission(identity==SELECTED,report==SELECTED,start,now);
    if(interactive){
        acm_prepare();
        descriptor_launch(identity,report,start,start+ACM_RECOVERY_MS);
    }""")
    p=replace(p,"    if(deadline<0||!until_ms(deadline))resident_hold();\n    now=now_ms();\n    if(now<deadline)resident_hold();",
        """    if(interactive){
        if(!acm_wait(start))resident_hold();
    }else{
        if(deadline<0||!until_ms(deadline))resident_hold();
    }
    now=now_ms();
    if(interactive){
        if(!acm_recovery_due(start,now,acm_mail&&atomic_load_explicit(acm_mail,memory_order_acquire)))
            resident_hold();
    }else if(now<deadline)resident_hold();""")
    source["init.c"]=p
    return source

def main():
    for name,data in derive().items():
        path=NEW/name
        with path.open("x",encoding="ascii") as f:f.write(data)
    print("DERIVATION_PASS baseline "+BASE)
if __name__=="__main__":main()
