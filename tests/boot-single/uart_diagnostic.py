#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only ordinary GENI console and release checks; no device access."""
import json
from pathlib import Path
import re
import struct
import sys
from native_run import dt, string, num

RELEASE="7.3.0-rc6-uartdiag-g839fbb81db10"
BASE="7.3.0-rc6-g839fbb81db10"
UART="/soc@0/geniqup@9c0000/serial@99c000"
REQUIRED=("PRINTK","SERIAL_CORE","SERIAL_CORE_CONSOLE","SERIAL_EARLYCON",
          "QCOM_GENI_SE","SERIAL_QCOM_GENI","SERIAL_QCOM_GENI_CONSOLE",
          "ARM64_ONELI_FDT_TEST","PSTORE","PSTORE_RAM","PSTORE_CONSOLE")
def config(path):
    values={}
    for line in path.read_text().splitlines():
        if line.startswith("CONFIG_"):
            k,v=line.split("=",1);values[k[7:]]=v
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            values[line.split()[1][7:]]="n"
    return values
def required(c):
    assert all(c.get(k)=="y" for k in REQUIRED),{k:c.get(k) for k in REQUIRED}
    assert all(c.get(k,"n")=="n" for k in ("CMDLINE_FORCE","CMDLINE_EXTEND","BOOT_CONFIG"))
    assert c.get("PANIC_TIMEOUT")=="0" and c.get("CMDLINE")=='""'
def linked(root,expected):
    c=config(root/"kernel.config");required(c)
    assert (root/"kernel.release").read_text()==expected+"\n"
    assert "kernel/drivers/tty/serial/qcom_geni_serial.ko" in (root/"modules.builtin").read_text().splitlines()
    rows=[(int(a,16),t,n) for a,t,n in (l.split() for l in (root/"System.map").read_text().splitlines() if len(l.split())==3)]
    def one(name,types=None):
        v=[a for a,t,n in rows if n==name and (types is None or t in types)]
        assert len(v)==1,(name,v)
        return v[0]
    names=("qcom_geni_serial_init","qcom_geni_serial_probe","qcom_geni_console_setup",
           "qcom_geni_serial_earlycon_setup","qcom_geni_serial_earlycon_write")
    for n in names:one(n,"tT")
    entry=[(a,n) for a,t,n in rows if re.fullmatch(r"__initcall__.*_qcom_geni_serial_init6",n)]
    assert len(entry)==1,entry
    a,n=entry[0];text=one("_text");img=(root/"Image").read_bytes()
    assert one("__initcall6_start")<=a<one("__initcall7_start")
    assert 0<=a-text<=len(img)-4
    assert a+struct.unpack_from("<i",img,a-text)[0]==one("qcom_geni_serial_init","tT")
    assert b"Linux version "+expected.encode()+b" " in img
    nodes={k:dict(v.props) for k,v in dt["parse_fdt"]((root/"sm8475-motorola-oneli.dtb").read_bytes()).items()}
    assert nodes["/aliases"]["serial0"]==string(UART)
    assert nodes["/chosen"]["stdout-path"]==string("serial0:115200n8")
    assert nodes[UART]["compatible"]==string("qcom,geni-debug-uart")
    assert nodes[UART]["reg"]==num(0x99c000,0x4000)
    for p in (UART,UART.rsplit("/",1)[0]):
        assert nodes[p].get("status",string("okay")) in (string("okay"),string("ok"))
    assert nodes[UART]["pinctrl-0"] and nodes[UART]["clocks"]
    print(json.dumps(dict(release=expected,config={k:c.get(k,"n") for k in REQUIRED+("PRINTK_TIME","CONSOLE_LOGLEVEL_DEFAULT","LOCALVERSION","LOCALVERSION_AUTO","PANIC_TIMEOUT","CMDLINE")},
                          symbols=names,initcall=n,console="ttyMSM0",alias="serial0",geni_debug_uart=UART,
                          physical_console_validated=False),sort_keys=True))
def main():
    mode=sys.argv[1]
    if mode=="baseline":linked(Path(sys.argv[2]),BASE)
    elif mode=="linked":linked(Path(sys.argv[2]),RELEASE)
    elif mode=="config":
        a,b=map(lambda p:config(Path(p)),sys.argv[2:]);required(a);required(b)
        assert a.get("LOCALVERSION")=='""' and a.get("LOCALVERSION_AUTO")=="y"
        changed={k for k in a.keys()|b.keys() if a.get(k,"n")!=b.get(k,"n")}
        assert changed<= {"LOCALVERSION","PRINTK_TIME","CONSOLE_LOGLEVEL_DEFAULT"},changed
        assert b["LOCALVERSION"]=='"-uartdiag"' and b["PRINTK_TIME"]=="y" and b["CONSOLE_LOGLEVEL_DEFAULT"]=="8"
        assert changed-{"LOCALVERSION"},"baseline already has requested logging; reuse rather than rebuild"
        print("PASS only logging defaults and release suffix changed",sorted(changed))
    elif mode=="serial":
        raw=Path(sys.argv[2]).read_bytes().replace(b"\r",b"")
        release=Path(sys.argv[3]).read_text().strip().encode()
        assert release==RELEASE.encode() and b"Linux version "+release+b" " in raw
        assert b"N1 PID1 status=4 valid=1 reason=0 site=0 pstore=unavailable" in raw
        assert b"N1 PID1 FAIL" not in raw and b"Kernel panic" not in raw
        assert b"reboot: Power down" in raw
        assert re.search(rb"bootconsole \[.*\] enabled",raw) and b"console [ttyAMA0] enabled" in raw
        assert re.search(rb"(?m)^\[\s*\d+\.\d+\]",raw)
        print("PASS exact release, timestamped early/normal PL011 console and fallback PID1; GENI hardware not emulated")
    else:raise ValueError("unknown operation")
if __name__=="__main__":main()
