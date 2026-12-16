#!/usr/bin/env python3
"""Synthetic v4 layout tests only; no real boot image or device."""
import hashlib
import struct
from unittest.mock import patch
import oneli_uart_clock_power as d
def fixture(cmd=b"",signature=0):
    k=b"Linux version "+d.RELEASE.encode()+b" "+b"synthetic"
    r=b"fixture ramdisk"
    header=bytearray(4096);header[:8]=b"ANDROID!"
    struct.pack_into("<III",header,8,len(k),len(r),0)
    struct.pack_into("<I",header,20,1584);struct.pack_into("<I",header,40,4)
    header[44:1580]=cmd.ljust(1536,b"\0")
    struct.pack_into("<I",header,1580,signature)
    pad=lambda b:b.ljust((len(b)+4095)//4096*4096,b"\0")
    return bytes(header)+pad(k)+pad(r)+pad(b"x"*signature),k
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("unexpected acceptance")
def main():
    raw,k=fixture()
    with patch.multiple(d,IMAGE_BYTES=len(k),IMAGE_SHA=d.sha(k)):
        for cmd in (b"",b"rdinit=/init",b"console=ttyMSM0,115200n8 loglevel=7"):
            raw,k=fixture(cmd);out=d.derive(raw,d.sha(raw))
            assert d.check(raw,out,d.sha(raw))["status"]=="PASS_HEADER_ONLY"
            assert raw[:44]==out[:44] and raw[1580:]==out[1580:]
        for cmd in (b"earlycon",b"earlycon=foo",b"clk_ignore_unused",b"pd_ignore_unused",b"clk_ignore_unused=1",b"x -- y",b'x="quoted"',b"x"*1535,b"x\0hidden"):
            raw,k=fixture(cmd);reject(lambda:d.derive(raw,d.sha(raw)))
        raw,k=fixture(signature=1);reject(lambda:d.derive(raw,d.sha(raw)))
        raw,k=fixture();reject(lambda:d.derive(raw,"0"*64))
        bad=bytearray(raw);bad[4096]^=1;reject(lambda:d.derive(bytes(bad),d.sha(bad)))
        out=d.derive(raw,d.sha(raw));bad=bytearray(out);bad[-4096]^=1
        reject(lambda:d.check(raw,bytes(bad),d.sha(raw)))
        reject(lambda:d.check(raw,raw,d.sha(raw)))
    print("PASS 3 standard command-line additions and 14 rejection cases; no hardware or loader test")
if __name__=="__main__":main()
