# SPDX-License-Identifier: GPL-2.0-or-later
"""Synthetic metadata only: finite reviewed names/lengths, no device values."""
from native_run import CH, string, cells
STORAGE=CH+"/mmi,storage"
SIGS=CH+"/mmi,bl_sigs"
WORDS=("mmi,display_auto_detect_s","mmi,display_auto_detect","mmi,prod_id",
       "linux,serialhigh","linux,seriallow","linux,hwrev","mmi,boot_seq",
       "mmi,mbmversion","mmi,powerup_reason")
LONGS=("mmi,panel_ver_s","mmi,panel_id_s","mmi,panel_ver","mmi,panel_id")
STRINGS={"mmi,displayport":5,"mmi,ecompass":5,"mmi,fps":5,"mmi,nfc":7,
         "mmi,uwb":6,"mmi,battid":11,"mmi,chipid":17,"mmi,panel_name_s":20,
         "mmi,panel_name":39,"mmi,msm_hw":14}
FIXED=set(list(STRINGS)[:5])
TAGS="0123456789:;<=>?@A"
OBS=(1,53,54,47,67,39,46,38,39,42,44,42,45,40,39,39,47,38)
def txt(n):
    assert n>=1
    return b"x"*(n-1)+b"\0"
def root():
    return {**{k:b"A\0B\0" for k in WORDS},
            **{k:b"A\0B\0C\0D\0" for k in LONGS},
            **{k:txt(v) for k,v in STRINGS.items()}}
def storage(maximum=False):
    return {"type":string("UFS"),"size":string("4294967295GB" if maximum else "123GB"),
            "manufacturer":txt(9),"product":txt(17),"firmware":txt(5)}
def tags(maximum=False,count=18):
    return {k:txt(1 if i==0 else 138 if maximum else OBS[i])
            for i,k in enumerate(TAGS[:count])}
def full(n,maximum=False):
    n[CH].update(root())
    n[STORAGE]=storage(maximum)
    n[SIGS]=tags(maximum)
def project(n):
    for k in (*WORDS,*LONGS,*STRINGS):
        n[CH].pop(k,None)
    for p in (STORAGE,SIGS):
        n.pop(p,None)
    return n
def values(n):
    return sum(len(n[CH][k]) for k in root() if k in n[CH])+sum(len(v) for p in (STORAGE,SIGS) for v in n.get(p,{}).values())
