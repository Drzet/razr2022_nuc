#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Bounded GDB entry/PI diagnosis for the retained N1 Image; no guest writes."""
import argparse, hashlib, json, re, socket, struct, subprocess as sp, time
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("image","initrd","system_map","out"):
        p.add_argument(n,type=lambda x:Path(x).resolve())
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    raw=a.image.read_bytes()
    assert raw[56:60]==b"ARM\x64"
    offset,size=struct.unpack_from("<QQ",raw,8)
    assert offset==0 and size==37748736
    syms={}
    for l in a.system_map.read_text().splitlines():
        v,t,n=l.split(maxsplit=2)
        syms[n]=int(v,16)
    entry=0x40000000+0x200000+offset # accepted virt direct-loader geometry; assert via GDB
    base=syms["_text"]
    physical=lambda n:entry+syms[n]-base
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    monitor=a.out/"monitor.sock"
    opts=["qemu-system-aarch64","-machine","virt-8.2,dtb-randomness=off",
          "-cpu","cortex-a57","-smp","2","-m","1024","-accel","tcg",
          "-nodefaults","-nographic","-monitor",f"unix:{monitor},server=on,wait=off",
          "-serial","stdio","-no-reboot","-kernel",str(a.image),"-initrd",str(a.initrd),
          "-append","console=ttyAMA0,115200 earlycon=pl011,0x9000000 rdinit=/init nokaslr panic=-1 loglevel=7",
          "-S","-gdb",f"tcp:127.0.0.1:{port}"]
    (a.out/"qemu-command.json").write_text(json.dumps(opts)+"\n")
    prefix=f"set pagination off\nset confirm off\nset architecture aarch64\nset remotetimeout 10\nset tcp auto-retry on\ntarget remote 127.0.0.1:{port}\n"
    entryscript=prefix+f"""hbreak *{entry:#x}
continue
printf "N1 ENTRY pc=%lx x0=%lx x1=%lx x2=%lx x3=%lx\\n",$pc,$x0,$x1,$x2,$x3
x/4wx $pc
x/10wx $x0
delete breakpoints
hbreak *{physical("primary_entry"):#x}
continue
printf "N1 PRIMARY pc=%lx\\n",$pc
delete breakpoints
hbreak *{physical("__pi_early_map_kernel"):#x}
continue
printf "N1 EARLY_MAP pc=%lx fdt=%lx\\n",$pc,$x1
delete breakpoints
hbreak *{physical("__pi_oneli_fdt_test_select"):#x}
continue
printf "N1 SELECT pc=%lx fdt=%lx mapped_end=%lx\\n",$pc,$x0,$x1
delete breakpoints
finish
printf "N1 SELECT_RETURN pc=%lx fdt=%lx\\n",$pc,$x0
x/2gx {physical("__pi_oneli_fdt_output_end")-16:#x}
x/gx {physical("__pi_oneli_fdt_reason"):#x}
detach
quit
"""
    # A raw Image has no unwind metadata in GDB. Instead use the return
    # address register at SELECT to set a temporary hardware breakpoint.
    entryscript=entryscript.replace("finish\n","hbreak *$x30\ncontinue\ndelete breakpoints\n")
    script=a.out/"entry.gdb";script.write_text(entryscript)
    def gdb(path,log,timeout):
        with log.open("wb") as f:
            try:
                r=sp.run(["gdb-multiarch","--batch","-nx","-x",str(path)],stdout=f,stderr=sp.STDOUT,timeout=timeout)
                return r.returncode
            except sp.TimeoutExpired:
                f.write(b"\nN1 GDB TIMEOUT\n");return 124
    def hmp(commands):
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
            s.settimeout(2);s.connect(str(monitor))
            chunks=[]
            try:chunks.append(s.recv(65536))
            except TimeoutError:pass
            for cmd in commands:
                s.sendall((cmd+"\n").encode())
                time.sleep(.4)
                while True:
                    try:
                        b=s.recv(65536)
                        if not b:break
                        chunks.append(b)
                        if b"(qemu)" in b:break
                    except TimeoutError:break
            return b"".join(chunks)
    with (a.out/"serial.log").open("wb") as log:
        guest=sp.Popen(opts,stdout=log,stderr=sp.STDOUT)
        try:
            time.sleep(1)
            rc=gdb(script,a.out/"entry.log",20)
            (a.out/"entry-result.txt").write_text(str(rc)+"\n")
            print((a.out/"entry.log").read_text(errors="replace"),flush=True)
            time.sleep(3)
            if guest.poll() is None:
                try:
                    data=hmp(["stop","info cpus","info registers -a"])
                    (a.out/"monitor.log").write_bytes(data)
                except (OSError,TimeoutError) as e:
                    (a.out/"monitor.log").write_text(str(e))
                snap=a.out/"snapshot.gdb"
                snap.write_text(prefix+"info registers\ninfo all-registers\nx/12i $pc\nthread apply all bt\nquit\n")
                gdb(snap,a.out/"snapshot.log",15)
            print("N1 DIAGNOSTIC serial bytes",(a.out/"serial.log").stat().st_size,"guest_rc",guest.poll(),flush=True)
        finally:
            if guest.poll() is None:guest.kill();guest.wait()
    # Diagnostic result only, not an acceptance test.
    assert (a.out/"entry.log").stat().st_size>0

if __name__=="__main__":main()
