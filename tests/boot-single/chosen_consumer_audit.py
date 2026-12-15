#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exact-source lexical inventory, not proof of absence of indirect consumers.

No private inputs, no firmware, no executable builds. Record source locations
and blob IDs, not matched source lines or arbitrary data.
"""
import json
from pathlib import Path
import re
import subprocess as sp

PINS={"kernel":"931a386b0fe03a7cf4120053cd7203ba1095709d",
      "vendor":"9511d6b2dc469e5bd836992e3bdd6d19ace112e0",
      "vendor-dt":"90fa7be1db5bd47202673d4431408659149a7359",
      "consumer":"f9015aac954ee1fbc63bbcffc342f5250960561a"}
# The masked second serial property is unresolved: do not invent a literal.
KEYS=("mmi,displayport","mmi,ecompass","mmi,fps","mmi,nfc","mmi,uwb",
      "mmi,battid","mmi,display_auto_detect","mmi,display_auto_detect_s",
      "mmi,panel_ver","mmi,panel_ver_s","mmi,panel_id","mmi,panel_id_s",
      "mmi,panel_name","mmi,panel_name_s","mmi,msm_hw","mmi,prod_id",
      "linux,serialno","linux,hwrev","mmi,chipid","mmi,boot_seq",
      "mmi,mbmversion","mmi,powerup_reason","mmi,storage","mmi,bl_sigs")
# Include prefix and identifier spellings (not a proposed wildcard allowlist).
PATTERNS={
 "literal":"|".join(KEYS),
 "prefix":r'("mmi,|"linux,serial|mmi[_](displayport|ecompass|fps|nfc|uwb|battid|display_auto_detect|panel_ver|panel_id|panel_name|msm_hw|prod_id|chipid|boot_seq|mbmversion|powerup_reason|storage|bl_sigs))',
 "chosen":r'(/chosen|of_chosen|early_init_dt_scan_chosen)',
}
SRC=("*.c","*.h","*.S","*.rs","*.dts","*.dtsi","*.yaml","*.yml","*Kconfig*","*Makefile*","*.py","*.sh")
def git(repo,*args):
    return sp.check_output(["git","-C",repo,*args],text=True).strip()
def grep(repo,pattern):
    scope=("userspace",) if repo=="consumer" else SRC
    p=sp.run(["git","-C",repo,"grep","-n","-I","-i","-E",pattern,"HEAD","--",*scope],
             text=True,capture_output=True)
    assert p.returncode in (0,1),(repo,p.returncode,p.stderr)
    assert not p.stderr,(repo,p.stderr)
    assert (p.returncode==0)==bool(p.stdout)
    rows=[]
    for line in p.stdout.splitlines():
        m=re.match(r"HEAD:(.+?):([0-9]+):(.*)$",line)
        assert m,(repo,line[:60])
        path,lineno,src=m.groups()
        rows.append((path,int(lineno),src))
    return p.returncode,rows

out=Path("evidence")
summary={}
for repo,ref in PINS.items():
    assert git(repo,"rev-parse","HEAD")==ref
    summary[repo]={"ref":ref,"groups":{}}
    blobs={}
    for name,pattern in PATTERNS.items():
        rc,rows=grep(repo,pattern)
        with (out/(repo+"-"+name+".tsv")).open("w") as f:
            f.write("path\tline\tblob\tmatched-schema-names\n")
            for path,lineno,src in rows:
                if path not in blobs:
                    blobs[path]=git(repo,"rev-parse","HEAD:"+path)
                tags=",".join(k for k in KEYS if k in src.lower())
                f.write(f"{path}\t{lineno}\t{blobs[path]}\t{tags}\n")
        summary[repo]["groups"][name]={"exit":rc,"lines":len(rows),"files":len({p for p,_,_ in rows})}
        print(f"PASS {repo} {name}: exit={rc} lines={len(rows)} files={len({p for p,_,_ in rows})}")
    summary[repo]["literal_names"]={}
    _,rows=grep(repo,PATTERNS["literal"])
    for key in KEYS:
        summary[repo]["literal_names"][key]=sorted({p for p,_,s in rows if key in s.lower()})
(out/"inventory.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
print("PASS exact revision lexical inventory; no consumer absence or schema acceptance inferred")
