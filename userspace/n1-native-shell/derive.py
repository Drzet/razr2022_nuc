#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Separate shell profile; reuse prior derivation, never alter its files."""
import importlib.util
from pathlib import Path
import hashlib

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"n1-native-acm"
spec=importlib.util.spec_from_file_location("previous",OLD/"derive.py")
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
rep=old.replace
PINS={
    "derive.py":"94260aea14fb7049b5e6ddd5012d3adaa95c0d9a9f34ec6d6c1746ac6a49da8a",
    "acm-linux.h":"e9b37368931d460422018e150e6bdd339d32850562b472a77b7b87a59039a692",
    "session.h":"bd682d75e16726f08597864b5d084b0caa534619efa2e0e73c27b8ece650bbd9",
    "stream.h":"4afd2391407fad652d1e36c306b68fbcd7c9fd64aedc01784a9afbf4c4e66a0c",
}
def derive():
    for name,h in PINS.items():
        if hashlib.sha256((OLD/name).read_bytes()).hexdigest()!=h:
            raise ValueError("prior ACM source mismatch "+name)
    d=old.derive()
    d["contract.h"]=rep(rep(rep(d["contract.h"],
        "ONELI_NATIVE_ACM_SESSION_V1","ONELI_NATIVE_RAM_SHELL_V1"),
        "N1_NATIVE_ACM_DESCRIPTOR_V1","N1_NATIVE_SHELL_DESCRIPTOR_V1"),
        "DESC_CLEAN_MS=177000","DESC_CLEAN_MS=597000")
    # Keep checked tty discovery/open and mailbox/recovery code verbatim.
    acm=(OLD/"acm-linux.h").read_text()
    head=acm[:acm.index("static bool acm_send(")]
    head=rep(head,'#include "stream.h"','#include "shell-policy.h"')
    head=rep(head,'#define ACM_MARKER "N1_NATIVE_ACM_SESSION_V1"',
        '#define ACM_MARKER "N1_NATIVE_RAM_SHELL_V1"')
    tty=acm[acm.index("static int acm_open("):acm.index("static bool acm_reply_live(")]
    d["acm-linux.h"]=head+tty+'#include "shell-linux.h"\n'
    # Exact previous admission, device-number parser and independent recovery.
    s=(OLD/"session.h").read_text()
    s=s[s.index("static bool acm_uint("):s.rindex("#endif")]
    stream=(OLD/"stream.h").read_text()
    timer=stream[stream.index("typedef int64_t (*acm_clock)"):stream.index("static bool acm_before_end(")]
    timer=timer[:timer.index("typedef bool (*acm_reply)")] + timer[timer.index("typedef bool (*acm_exit_check)"):]
    d["shell-policy.h"]='''/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ONELI_SHELL_POLICY
#define ONELI_SHELL_POLICY
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdatomic.h>
enum { ACM_SESSION_MS=570000, ACM_RECOVERY_MS=600000,
       ACM_EARLY_EXIT_MS=26000, ACM_LOG_MAX=65536 };
'''+s+timer+'#endif\n'
    # Parent's independent timer and fallback path unchanged.
    return d
if __name__=="__main__":
    for name,data in derive().items():
        with (HERE/name).open("x",encoding="ascii") as f:f.write(data)
    print("SHELL_DERIVATION_PASS")
