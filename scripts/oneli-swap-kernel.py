#!/usr/bin/env python3
"""Replace the kernel in an Android boot image v3/v4, keeping header fields,
cmdline, ramdisk and signature unchanged. Usage: old.img new-Image out.img"""
import hashlib, struct, sys
PAGE = 4096
old, kern, out = sys.argv[1:4]
b = open(old, 'rb').read()
assert b[:8] == b'ANDROID!', 'not a boot image'
ks, rs, osv, hs = struct.unpack_from('<4I', b, 8)
ver = struct.unpack_from('<I', b, 40)[0]
assert ver in (3, 4), f'header version {ver}'
sig = struct.unpack_from('<I', b, 1580)[0] if ver == 4 else 0
pad = lambda n: (n + PAGE - 1) // PAGE * PAGE
k_off = PAGE; r_off = k_off + pad(ks); s_off = r_off + pad(rs)
ramdisk = b[r_off:r_off + rs]; signature = b[s_off:s_off + sig]
assert len(ramdisk) == rs and len(signature) == sig
k = open(kern, 'rb').read()
assert k[56:60] == b'ARMd', 'new kernel is not a raw arm64 Image'
hdr = bytearray(b[:PAGE]); struct.pack_into('<I', hdr, 8, len(k))
body = bytes(hdr) + k + bytes(pad(len(k)) - len(k)) + ramdisk + bytes(pad(rs) - rs)
if sig: body += signature + bytes(pad(sig) - sig)
open(out, 'wb').write(body)
# verify by re-reading
c = open(out, 'rb').read(); nks = struct.unpack_from('<I', c, 8)[0]
nk = c[PAGE:PAGE + nks]; nr = c[PAGE + pad(nks):PAGE + pad(nks) + rs]
assert nk == k and nr == ramdisk and c[12:PAGE] == b[12:PAGE]
print(f'header v{ver}, kernel {ks} -> {nks}, ramdisk {rs} unchanged, sig {sig}')
print('new kernel sha256', hashlib.sha256(nk).hexdigest())
print('out', out, len(c), 'bytes, sha256', hashlib.sha256(c).hexdigest())
