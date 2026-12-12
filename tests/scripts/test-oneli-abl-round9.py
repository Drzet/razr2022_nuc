#!/usr/bin/env python3
"""Offline mapped literal and bounded address reconstruction fixtures."""
import ast
import pathlib
import sys
from types import SimpleNamespace as N
source = pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'scripts/analyze-oneli-abl-fastboot-composition.py')
names = {'_literal_target','r9_mapped','r9_string','r9_refs'}
module = ast.parse(source.read_text())
module.body = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name in names]
assert {node.name for node in module.body} == names
ns = {}
exec(compile(module, str(source), 'exec'),ns)
raw=bytearray(b'\x00'*128)
raw[16:24]=b'/memory\0'; raw[40:44]=b'reg\0'; raw[50:54]=b'a\x01b\0'; raw[120:]=b'abcdefgh'
sec=N(VirtualAddress=0x1000, SizeOfRawData=128, Misc_VirtualSize=128, Characteristics=0x20000000,get_data=lambda: bytes(raw))
pe=N(sections=[sec]); string=lambda x:ns['r9_string'](pe,x)
assert string(0x1010)=='/memory' and string(0x1028)=='reg' and string(0x1032) is None
assert string(0x1078) is None and string(0xfff) is None and string(0x1080) is None
assert ns['r9_mapped'](pe,0x107f,2) is None and ns['r9_mapped'](pe,0x1000,257) is None
assert ns['r9_mapped'](pe,0x107f,2,True)==b'h'
I=lambda pc,m,o,w=():N(address=pc,mnemonic=m,op_str=o,w=w)
A=I(0x2000,'adrp','x1, #0x1000',['x1']); B=I(0x2004,'str','x2, [sp]'); C=I(0x2008,'add','x1, x1, #0x10',['x1'])
refs=lambda l:ns['r9_refs'](l,lambda i:i.w,string)
assert refs([A,B,C])==[dict(pc='0x2008',start='0x2000',rva='0x1010',text='/memory',kind='literal')]
assert refs([A,I(0x2004,'mov','w1, #1',['w1']),C])==[]
assert refs([A,I(0x2004,'bl','#0x3000'),C])==[]
assert refs([A,C])==[]
assert refs([A,I(0x2004,'cbz','x3, #0x2008'),C])==[]
assert refs([I(0x2000,'adr','x1, #0x1028',['x1'])])[0]['text']=='reg'
assert refs([A,B,I(0x2008,'add','x1, x1, #0x7f',['x1'])])==[]
assert refs([I(0x2000,'adr','x1, #0x1032',['x1'])])==[]
print('PASS: mapped executable-section literal, nonadjacent ADRP/ADD, direct ADR, clobber, control-flow, gap, malformed, unterminated and bounds fixtures')
