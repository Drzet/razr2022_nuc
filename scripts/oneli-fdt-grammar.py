#!/usr/bin/env python3
"""Sanitized grammar check of a saved FDT's /chosen MBM metadata.
Prints rule names and PASS/FAIL only; never prints property values."""
import re, struct, sys
b = open(sys.argv[1], 'rb').read()
_, _, ost, ostr = struct.unpack('>4I', b[:16])
def sname(o): e = b.index(b'\0', ostr + o); return b[ostr + o:e].decode('latin1')
props = {}; children = {}; p = ost; path = []
while True:
    t, = struct.unpack('>I', b[p:p + 4]); p += 4
    if t == 1:
        e = b.index(b'\0', p); path.append(b[p:e].decode('latin1')); p = (e + 4) & ~3
        if len(path) == 3 and path[1] == 'chosen': children.setdefault(path[2], 1)
    elif t == 2: path.pop()
    elif t == 3:
        ln, no = struct.unpack('>2I', b[p:p + 8]); p += 8; v = b[p:p + ln]; p = (p + ln + 3) & ~3
        props['/' + '/'.join(path[1:]) + ':' + sname(no)] = v
    elif t == 4: continue
    elif t == 9: break
res = []
def rule(name, ok): res.append((name, bool(ok)))
def cstr(v):
    """single NUL-terminated string with no interior NUL"""
    return len(v) >= 1 and v[-1] == 0 and 0 not in v[:-1]
def txt(v): return v[:-1].decode('latin1')
def check(path, rx, allow_empty=False):
    v = props.get(path)
    if v is None: rule(f'{path} present', False); return
    ok = cstr(v) and (re.fullmatch(rx, txt(v)) is not None or (allow_empty and len(v) == 1))
    rule(f'{path} grammar', ok)
C = '/chosen:'
# feature fields (producer unresolved)
for k in ('mmi,displayport', 'mmi,ecompass', 'mmi,fps', 'mmi,uwb'):
    check(C + k, r'true|false')
check(C + 'mmi,nfc', r'[a-z0-9_]{1,31}')
# MBM strings
check(C + 'mmi,msm_hw', r'[A-Z0-9_]{1,31} [0-9]{1,2}\.[0-9]{1,2}')
check(C + 'mmi,chipid', r'[0-9A-F]{16}')
check(C + 'mmi,battid', r'[A-Z0-9]{1,31}')
for k in ('mmi,panel_name', 'mmi,panel_name_s'):
    check(C + k, r'[A-Za-z0-9_]{1,63}')
check(C + 'stdout-path', r'/soc/qcom,qup_uart@[0-9a-f]+:[0-9]+n8')
# numeric fields: exact sizes
for k, n in (('mmi,powerup_reason', 4), ('mmi,mbmversion', 4), ('mmi,boot_seq', 4), ('linux,hwrev', 4),
             ('linux,seriallow', 4), ('linux,serialhigh', 4), ('mmi,prod_id', 4),
             ('mmi,display_auto_detect', 4), ('mmi,display_auto_detect_s', 4),
             ('mmi,panel_id', 8), ('mmi,panel_id_s', 8), ('mmi,panel_ver', 8), ('mmi,panel_ver_s', 8)):
    rule(f'{C}{k} size=={n}', len(props.get(C + k, b'')) == n)
# conditional fields expected absent on this capture
for k in ('mmi,factory-cable', 'mmi,bare_board', 'mmi,esd', 'mmi,battery'):
    rule(f'{C}{k} absent', C + k not in props)
# children: exactly the two known
rule('/chosen children == {mmi,storage, mmi,bl_sigs}', set(children) == {'mmi,storage', 'mmi,bl_sigs'})
S = '/chosen/mmi,storage:'
st = {k[len(S):] for k in props if k.startswith(S)}
rule('mmi,storage keys == {type,size,manufacturer,product,firmware}', st == {'type', 'size', 'manufacturer', 'product', 'firmware'})
check(S + 'type', r'UFS|EMMC|UKNOWN')
check(S + 'size', r'[0-9]{1,6}GB')
check(S + 'manufacturer', r'[A-Z0-9][A-Z0-9 ]{0,15}')
check(S + 'product', r'[A-Z0-9][A-Z0-9 ]{0,31}')
check(S + 'firmware', r'[0-9A-Fa-f]{1,8}')
G = '/chosen/mmi,bl_sigs:'
names = [k[len(G):] for k in props if k.startswith(G)]
n = len(names)
rule(f'mmi,bl_sigs names are chr(0x30+i) for i in 0..{n-1}', sorted(names) == [chr(0x30 + i) for i in range(n)])
rule('mmi,bl_sigs count in 1..75', 1 <= n <= 75)
rule('mmi,bl_sigs entry 0 empty string', props.get(G + '0') == b'\0')
sig = r'[a-z0-9_]{1,24}\.git=MBM-[0-9]+\.[0-9]+-[a-z0-9]+-[0-9a-f]{6,12}(-dirty)?-[0-9]{6}(-[A-Za-z0-9.\-]{1,48})?'
rule('mmi,bl_sigs entries 1.. single strings <=138 bytes',
     all(cstr(props[G + chr(0x30 + i)]) and len(props[G + chr(0x30 + i)]) <= 138 for i in range(1, n)))
rule('mmi,bl_sigs entries 1.. match <component>.git=MBM-x.y-<board>-<hash>[-dirty]-<yymmdd>[-<abl build>]',
     all(re.fullmatch(sig, txt(props[G + chr(0x30 + i)])) for i in range(1, n)))
rule('mmi,bl_sigs components unique', len({txt(props[G + chr(0x30 + i)]).split('.git=')[0] for i in range(1, n)}) == n - 1)
# bootconfig: newline-separated key=value lines
v = props.get(C + 'mmi,bootconfig', b'')
lines = txt(v).split('\n') if cstr(v) else None
rule('mmi,bootconfig single string, newline-separated androidboot.<key>=<value> lines',
     lines is not None and all(l == '' or re.fullmatch(r'androidboot\.[A-Za-z0-9_.\-]+ ?= ?[\x20-\x7e]*', l) for l in lines))
v = props.get(C + 'bootargs', b'')
rule('bootargs single printable string', cstr(v) and all(0x20 <= c < 0x7f for c in v[:-1]))
rule('bootargs first token is console=null', cstr(v) and txt(v).split(' ')[0] == 'console=null')
rule('rng-seed absent', C + 'rng-seed' not in props)
w = max(len(r[0]) for r in res)
for name, ok in res: print(f'{"PASS" if ok else "FAIL"}  {name}')
print(f'\n{sum(ok for _, ok in res)}/{len(res)} PASS, mmi,bl_sigs entries={n}')
