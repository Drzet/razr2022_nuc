#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Userspace emulator-only N1 preflight; reuse the accepted Boot GDB harness."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import socket
import struct
import subprocess as sp
import sys
import time
from types import SimpleNamespace

CASES = {
    "identity": (4, 0, 14, 379000),
    "ddr": (9, 3, 4, 119000),
    "mem": (9, 4, 5, 145000),
    "missing": (4, 0, 0, 15000),
    "inconsistent": (4, 0, 0, 15000),
    "release-mismatch": (4, 0, 15, 405000),
    "blocked": (4, 0, 0, 15000),
    "restart-fail": (4, 0, 14, 379000),
}
BOOT = "909615a15b59299a09bee650451f78308973cf97"
BOOT_BLOB = "6664ed1f15e1c93154710a225e5d356107fad3ab"
RELEASE = "7.3.0-rc6-g991ea663ec98"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_boot(root, size, case):
    path = root / "tests/boot-single/replay_n1_gdb.py"
    raw = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    assert blob == BOOT_BLOB, "accepted Boot harness changed"
    assert sp.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip() == BOOT
    # Execute immutable Boot source in memory with exactly one length
    # substitution for our new emulator-only initrd. Preserve every other
    # source/loader assertion. No edits to the Boot checkout.
    old = '==0x480bc600'
    source = raw.decode()
    assert source.count(old) == 1
    source = source.replace(old, "==EXPECTED_INITRD_END")
    spec = importlib.util.spec_from_file_location("n1_boot_reuse",path)
    module = importlib.util.module_from_spec(spec)
    module.EXPECTED_INITRD_END = 0x48000000 + size
    sys.path.insert(0,str(path.parent))
    exec(compile(source,str(path),"exec"),module.__dict__)
    module.CMD += " N1_QEMU_CASE=" + case
    return module


def inject(a):
    boot = load_boot(a.boot, a.size, a.case)
    raw = a.raw.read_bytes()
    if a.case in ("ddr","mem"):
        boot.inject(SimpleNamespace(raw=a.raw,input=a.input,loader=a.loader,
                    case="ddr-keys-fallback" if a.case=="ddr" else "mem-offline-fallback"))
    else:
        # Same verified real loader, no injected rejection predicate.
        data = boot.real_fdt(raw)
        nodes = boot.load(data)
        assert nodes["/"]["compatible"] == boot.string("linux,dummy-virt")
        assert nodes["/chosen"]["bootargs"] == boot.string(boot.CMD)
        assert struct.unpack(">Q",nodes["/chosen"]["linux,initrd-start"])[0] == 0x48000000
        assert struct.unpack(">Q",nodes["/chosen"]["linux,initrd-end"])[0] == boot.EXPECTED_INITRD_END
        a.input.write_bytes(data)
        a.loader.write_bytes(data)


def serial_check(raw, case):
    s, r, slot, delay = CASES[case]
    log = raw.replace(b"\r",b"").decode("utf-8",errors="replace")
    def once(line):
        assert log.count(line)==1, (case,line)
    once("N1Q BEGIN case="+case+" ")
    once("N1Q RELEASE actual="+RELEASE+"\n")
    assert "Linux version "+RELEASE+" " in log
    once(f"oneli-fdt: v1 {s} 1")
    once(f"oneli-fdt-reason: v1 {s} 1 {r}")
    once("N1Q VIRT_GUARD PASS")
    assert "N1Q FAIL" not in log and "Kernel panic" not in log
    match = re.findall(r"N1Q PLAN slot=(\d+) delay_ms=(\d+) observed_ms=(-?\d+) report=(\d+)",log)
    assert len(match)==1
    got_slot,got_delay,observed,report = map(int,match[0])
    assert (got_slot,got_delay)==(slot,delay),(case,match)
    if case=="blocked":
        assert 10000<=observed<13000, (case,observed)
        once("N1Q FIXTURE blocked reason")
    else:
        assert 0<=observed<10000,(case,observed)
    def read(which, expected):
        chunks=re.findall(r"N1Q READ "+which+r" hex=([0-9a-f]+)",log)
        assert bytes.fromhex("".join(chunks))==expected,(case,which,chunks)
    read("status",b"" if case=="release-mismatch" else f"v1 {s} 1\n".encode())
    read("reason",b"" if case in ("release-mismatch","missing","blocked") else f"v1 {s} 1 {r}\n".encode())
    if case=="missing":once("N1Q FIXTURE missing reason")
    if case=="inconsistent":once("N1Q FIXTURE inconsistent reason 4->5")
    if case=="release-mismatch":once("N1Q FIXTURE release-mismatch")
    elapsed=None
    if case=="missing":
        m=re.findall(r"N1Q ELAPSED full_deadline_ms=(\d+)",log)
        assert len(m)==1
        elapsed=int(m[0]);assert delay<=elapsed<delay+3000
    else:once("N1Q DEADLINE_ONLY no_full_wait")
    once("N1Q RESTART_REQUEST attempt=1")
    retry=None
    if case=="restart-fail":
        once("N1Q RESTART_RETURN attempt=1 rc=-1 errno=1")
        once("N1Q RESTART_REQUEST attempt=2")
        once("N1Q RESTART_RETURN attempt=2 rc=-1 errno=1")
        once("N1Q HOLD_DECISION test_only_poweroff")
        m=re.findall(r"N1Q RETRY_ELAPSED ms=(\d+)",log)
        assert len(m)==1
        retry=int(m[0]);assert 15000<=retry<18000
        assert log.count("N1Q RESTART_REQUEST")==2 and "reboot: Power down" in log
    else:
        assert log.count("N1Q RESTART_REQUEST")==1 and "N1Q RESTART_RETURN" not in log
        assert "reboot: Restarting system" in log
    return dict(slot=slot,delay_ms=delay,observed_ms=observed,worker_report=report,
                full_elapsed_ms=elapsed,retry_elapsed_ms=retry,
                restart="two EPERM then hold decision; test-only poweroff" if retry is not None
                        else "actual QEMU restart request; -no-reboot exit",
                serial_sha256=sha(raw))


def run(a):
    a.out.mkdir(parents=True,exist_ok=False)
    size=a.initrd.stat().st_size
    assert 0<size<0x200000
    boot=load_boot(a.boot,size,"identity")
    image=a.image.read_bytes()
    assert sha(image)==boot.IMAGE and image[56:60]==b"ARM\x64"
    assert struct.unpack_from("<QQ",image,8)==(0,37748736)
    syms={}
    for line in a.system_map.read_text().splitlines():
        v,t,n=line.split(maxsplit=2);syms[n]=int(v,16)
    physical=lambda n:boot.ENTRY+syms[n]-syms["_text"]
    assert physical("__pi_oneli_fdt_reason")==0x4254f000
    assert physical("__pi_oneli_fdt_output_end")-16==0x4254eff0
    results=[]
    for case,(status,reason,_,_) in CASES.items():
        boot=load_boot(a.boot,size,case)
        d=a.out/case;d.mkdir()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        qemu=["qemu-system-aarch64","-machine","virt-8.2,dtb-randomness=off",
              "-cpu","cortex-a57","-m","1024","-smp","2","-accel","tcg","-nodefaults",
              "-nographic","-monitor","none","-serial","stdio","-no-reboot",
              "-kernel",str(a.image),"-initrd",str(a.initrd),"-append",boot.CMD,
              "-S","-gdb",f"tcp:127.0.0.1:{port}"]
        (d/"qemu-command.json").write_text(json.dumps(qemu)+"\n")
        rawpath,inp,readback,loader=[d/x for x in ("raw.bin","input.dtb","readback.bin","loader.dtb")]
        cmd=shlex.join([sys.executable,str(Path(__file__).resolve()),"inject",str(a.boot),
                        case,str(size),str(rawpath),str(inp),str(loader)])
        script=d/"entry.gdb"
        # Retain Boot's early entry/geometry, x0 readback, select and return
        # witnesses. Identity cases do not restore/modify loader bytes.
        restore=f"restore {inp} binary $x0\n" if case in ("ddr","mem") else ""
        script.write_text(f"""set pagination off
set confirm off
set architecture aarch64
set remotetimeout 10
set tcp auto-retry on
target remote 127.0.0.1:{port}
hbreak *{boot.ENTRY:#x}
continue
printf "N1 ENTRY pc=%lx x0=%lx x1=%lx x2=%lx x3=%lx\\n",$pc,$x0,$x1,$x2,$x3
if $pc != {boot.ENTRY:#x} || $x0 != {boot.SOURCE:#x} || $x1 || $x2 || $x3
 quit 1
end
dump binary memory {rawpath} $x0 $x0+{boot.BLOCK:#x}
shell {cmd}
{restore}dump binary memory {readback} $x0 $x0+{boot.BLOCK:#x}
delete breakpoints
hbreak *{physical("__pi_oneli_fdt_test_select"):#x}
continue
printf "N1 SELECT pc=%lx fdt=%lx mapped_end=%lx\\n",$pc,$x0,$x1
if $x0 != {boot.SOURCE:#x} || $x1 != {boot.SOURCE+boot.BLOCK:#x}
 quit 1
end
delete breakpoints
hbreak *$x30
continue
printf "N1 SELECT_RETURN pc=%lx fdt=%lx\\n",$pc,$x0
if $x0 != {boot.SOURCE:#x}
 quit 1
end
set $s=*(unsigned long long*){physical("__pi_oneli_fdt_output_end")-16:#x}
set $v=*(unsigned long long*){physical("__pi_oneli_fdt_output_end")-8:#x}
set $r=*(unsigned long long*){physical("__pi_oneli_fdt_reason"):#x}
printf "N1 PI status=%lx valid=%lx reason=%lx\\n",$s,$v,$r
if $s != {status} || $v != 1 || $r != {reason}
 quit 1
end
delete breakpoints
detach
quit
""")
        try:
            with (d/"serial.log").open("wb") as serial:
                guest=sp.Popen(qemu,stdout=serial,stderr=sp.STDOUT)
                try:
                    time.sleep(1)
                    with (d/"gdb.log").open("wb") as log:
                        sp.run(["gdb-multiarch","--batch","-nx","-x",str(script)],
                               stdout=log,stderr=sp.STDOUT,check=True,timeout=45)
                    original=rawpath.read_bytes();actual=readback.read_bytes()
                    payload=inp.read_bytes()
                    assert len(original)==len(actual)==boot.BLOCK
                    assert actual[:len(payload)]==payload and actual[len(payload):]==original[len(payload):]
                    assert loader.read_bytes()==boot.real_fdt(original)
                    if not restore:assert actual==original
                    rc=guest.wait(timeout=65)
                finally:
                    if guest.poll() is None:guest.kill();guest.wait()
        finally:
            for f in (rawpath,readback):f.unlink(missing_ok=True)
        assert rc==0,(case,rc)
        gdb=(d/"gdb.log").read_text()
        assert f"N1 PI status={status} valid=1 reason={reason}" in gdb
        row=dict(case=case,producer_status=status,producer_valid=1,producer_reason=reason,
                 guest_rc=rc,exact_x0_readback=True,loader_sha256=sha(loader.read_bytes()),
                 input_sha256=sha(payload))
        row.update(serial_check((d/"serial.log").read_bytes(),case))
        results.append(row)
        (a.out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
        print("PASS N1Q",json.dumps(row,sort_keys=True),flush=True)
    assert len(results)==len(CASES)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    i=sub.add_parser("inject");i.add_argument("boot",type=Path)
    i.add_argument("case",choices=CASES);i.add_argument("size",type=int)
    for x in ("raw","input","loader"):i.add_argument(x,type=Path)
    r=sub.add_parser("run")
    for x in ("boot","image","initrd","system_map","out"):
        r.add_argument(x,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    if a.cmd=="inject":inject(a)
    else:run(a)
