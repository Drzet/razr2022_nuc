#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Host-only first-failure instrumentation of the exact accepted C parser.

Generate a disposable header, retaining every predicate and evaluation order.
No kernel source modification, no production report implementation.
"""
import sys
from pathlib import Path

src=Path(sys.argv[1]).read_text()
out=Path(sys.argv[2])
def replace(a,b):
    global src
    assert src.count(a)==1, a
    src=src.replace(a,b,1)
def scoped(start,end,fn):
    global src
    a=src.index(start); b=src.index(end,a)
    src=src[:a]+fn(src[a:b])+src[b:]
def returns(s,ids):
    for i in ids:
        assert "return false;" in s
        s=s.replace("return false;",f"return (chosen_site={i}, false);",1)
    assert "return false;" not in s
    return s

replace("static bool bootargs(", "static unsigned chosen_site;\nstatic bool bootargs(")
scoped("static bool bootargs(","/* Motorola's private string",lambda s:returns(s,[4,5,6]))
def mmi(s):
    s=s.replace("return len==-FDT_ERR_NOTFOUND;","return len==-FDT_ERR_NOTFOUND ? true : (chosen_site=3, false);")
    return returns(s,[3,3])
scoped("static bool mmi_bootconfig(","static bool chosen_ok(",mmi)
def chosen(s):
    a='''if (n<0 || !unique_props(fw,n,64) || !no_children(fw,n) ||
	    !KEYS'''
    b='''if (n<0 || !unique_props(fw,n,64) || !no_children(fw,n))
		return (chosen_site=1, false);
	if (!KEYS'''
    assert s.count(a)==1
    s=s.replace(a,b)
    a='''"mmi,bootconfig") ||
	    !mmi_bootconfig(fw,n) || !bootargs(args,len,nokaslr))
		return false;'''
    b='''"mmi,bootconfig"))
		return (chosen_site=2, false);
	if (!mmi_bootconfig(fw,n) || !bootargs(args,len,nokaslr))
		return false;'''
    assert s.count(a)==1
    s=s.replace(a,b)
    # Inner helpers already recorded exact first failure. Do not overwrite.
    s=s.replace("!bootargs(args,len,nokaslr))\n\t\treturn false;", "!bootargs(args,len,nokaslr))\n\t\treturn (chosen_site, false);")
    # Do not emit a discarded-value warning: preserve original false return.
    s=s.replace("return (chosen_site, false);","return CHOSEN_HELPER_FALSE;")
    a='''if (!number(fw,n,"linux,initrd-start",&a) ||
	    !number(fw,n,"linux,initrd-end",&b) || b<=a ||
	    !region(a,b-a,p->limit,initrd))
		return false;'''
    b='''if (!number(fw,n,"linux,initrd-start",&a) ||
	    !number(fw,n,"linux,initrd-end",&b))
		return (chosen_site=12, false);
	if (b<=a || !region(a,b-a,p->limit,initrd))
		return (chosen_site=13, false);'''
    assert s.count(a)==1
    s=s.replace(a,b)
    s=returns(s,[7,8,9,10,11])
    s=s.replace("CHOSEN_HELPER_FALSE","false")
    a="return high-(low&~((1ULL<<30)-1)) <= (32ULL<<30);"
    assert s.count(a)==1
    return s.replace(a,"return high-(low&~((1ULL<<30)-1)) <= (32ULL<<30) ? true : (chosen_site=14, false);")
scoped("static bool chosen_ok(","static bool copy_prop(",chosen)
# Clear for every transaction, including earlier returns.
replace("struct result r={.status=ONELI_BOUNDS};","struct result r={.status=ONELI_BOUNDS};\n\tchosen_site=0;")
out.write_text(src)
probe=Path(sys.argv[3]).read_text()
a='printf("status=%u valid=%u\\n",r.status,r.valid);'
assert probe.count(a)==1
probe=probe.replace(a,'assert((r.status==ONELI_CHOSEN)==(chosen_site>=1 && chosen_site<=14));\n\tprintf("site=%u status=%u valid=%u\\n",chosen_site,r.status,r.valid);')
Path(sys.argv[4]).write_text(probe)
