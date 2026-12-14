#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline timing classification for N1_LOADER_STATUS_PROFILE_V1 only.

Caller must establish exact profile identity, release and calibrated path.
A timing match is not a direct read of a status or a hardware witness.
"""
PROFILE="N1_LOADER_STATUS_PROFILE_V1"
RELEASE="7.3.0-rc6-gf7de4e49f691"
OVERHEAD_MS=22688
WINDOW_MS=5000
RETRY_MS=15000
SLOTS=(
    (None,None,"observation failure"),
    (1,1,"SELECTED"),
    (2,0,"BOUNDS invalid"),
    (3,0,"MALFORMED invalid"),
    (2,1,"BOUNDS valid"),
    (3,1,"MALFORMED valid"),
    (4,1,"IDENTITY"),
    (5,1,"MEMORY"),
    (6,1,"CHOSEN"),
    (7,1,"PLACEMENT"),
    (8,1,"RESERVATION"),
    (9,1,"UNSUPPORTED (known reason, not distinguished)"),
    (10,1,"DYNAMIC"),
    (11,1,"SPACE"),
    (12,1,"TEMPLATE"),
    (None,None,"release or uname failure"),
)

def delay_ms(slot):
    if type(slot) is not int or not 0<=slot<16:
        raise ValueError("invalid slot")
    return 15000+26000*slot

def center_ms(slot):
    return delay_ms(slot)+OVERHEAD_MS

def classify(elapsed_ms,*,profile,release,matched_image,matched_path,
             clean_return,single_return,manual_or_reset_or_retry):
    # Identity/observation prerequisites are external; no default True.
    if (type(elapsed_ms) is not int or elapsed_ms<0 or profile!=PROFILE or
        release!=RELEASE or matched_image is not True or matched_path is not True or
        clean_return is not True or single_return is not True or
        manual_or_reset_or_retry is not False):
        return None
    # Any nominal retry window is inconclusive, even in a normal window.
    if any(abs(elapsed_ms-center_ms(s)-RETRY_MS)<=WINDOW_MS for s in range(16)):
        return None
    hits=[s for s in range(16) if abs(elapsed_ms-center_ms(s))<=WINDOW_MS]
    return hits[0] if len(hits)==1 else None

def table():
    return [{"slot":i,"status":s,"valid":v,"meaning":label,
             "delay_ms":delay_ms(i),"normal_center_ms":center_ms(i),
             "normal_window_ms":[center_ms(i)-WINDOW_MS,center_ms(i)+WINDOW_MS],
             "nominal_retry_center_ms":center_ms(i)+RETRY_MS,
             "nominal_retry_window_ms":[center_ms(i)+RETRY_MS-WINDOW_MS,
                                        center_ms(i)+RETRY_MS+WINDOW_MS]}
            for i,(s,v,label) in enumerate(SLOTS)]

def self_test():
    flags=dict(profile=PROFILE,release=RELEASE,matched_image=True,
               matched_path=True,clean_return=True,single_return=True,
               manual_or_reset_or_retry=False)
    rows=table()
    # Independent per-ms reference table; overlapping windows fail closed.
    stop=rows[-1]["nominal_retry_window_ms"][1]
    assert stop==447688
    oracle=[[] for _ in range(450001)]
    for row in rows:
        i=row["slot"]
        assert row["delay_ms"]==15000+26000*i
        assert row["normal_center_ms"]==37688+26000*i
        for key,value in (("normal_window_ms",i),("nominal_retry_window_ms",-1)):
            lo,hi=row[key]
            for t in range(lo,hi+1):
                oracle[t].append(value)
    for t,hits in enumerate(oracle):
        expected=hits[0] if len(hits)==1 and hits[0]>=0 else None
        assert classify(t,**flags)==expected,(t,hits)
    for key,bad in (("profile","N1_REASON_PROFILE"),("release","7.3.0-rc6-g991ea663ec98"),
                    ("matched_image",False),("matched_path",False),
                    ("clean_return",False),("single_return",False),
                    ("manual_or_reset_or_retry",True)):
        assert classify(center_ms(8),**dict(flags,**{key:bad})) is None,key
    assert classify(-1,**flags) is None
    assert classify(401938,**dict(flags,profile="legacy-reason")) is None
    assert classify(401938,**flags)==14 # hypothetical new profile only
    print("PASS decoder 450001 integer-ms values, all normal/retry windows and identity gates")
