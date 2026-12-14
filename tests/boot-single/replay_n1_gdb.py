#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Retained N1 Image, verified real virt entry, bounded synthetic FDT injection.
Reuse the accepted direct_qemu loader/GDB method. No hardware or kernel build.
"""
import argparse, hashlib, json, re, shlex, shutil, socket, struct, subprocess as sp, sys, time
from pathlib import Path
from native_run import make_fdt, dt, cells, string

CASE={"ddr-keys-fallback":3,"mem-offline-fallback":4}
IMAGE="d7e1baaf4d700f3bde8a800831715713b0dd6a988562eb84130f48be6c36fd3f"
INITRD="609f48c4b22b7cbb785747ef73181af2f4e8dfc850b088d1fd492b3d753691a7"
INIT="96e3c26f1b8d78956da6f5e45a5dd582f17f8eab7e22d3c7d46e8e5ddf1db93e"
RELEASE="7.3.0-rc6-g991ea663ec98"
BLOCK=0x200000
SOURCE=0x48200000
ENTRY=0x40200000
CMD="console=ttyAMA0,115200 earlycon=pl011,0x9000000 rdinit=/init nokaslr panic=-1 loglevel=7"

def sha(b):return hashlib.sha256(b).hexdigest()
def load(raw):return {p:dict(n.props) for p,n in dt["parse_fdt"](raw).items()}
def real_fdt(raw):
    assert len(raw)==BLOCK
    magic,total,st,ss,rs,ver,last,boot,szs,szt=struct.unpack_from(">10I",raw)
    assert magic==0xd00dfeed and 40<=total<=BLOCK and ver==17 and last==16
    assert struct.unpack_from(">QQ",raw,rs)==(0,0),"unexpected loader reservations"
    return raw[:total]
def inject(a):
    raw=a.raw.read_bytes()
    source=real_fdt(raw)
    nodes=load(source)
    assert nodes["/"]["compatible"]==string("linux,dummy-virt")
    assert nodes["/"]["#address-cells"]==cells(2) and nodes["/"]["#size-cells"]==cells(2)
    assert nodes["/chosen"]["bootargs"]==string(CMD)
    assert struct.unpack(">Q",nodes["/chosen"]["linux,initrd-start"])[0]==0x48000000
    assert struct.unpack(">Q",nodes["/chosen"]["linux,initrd-end"])[0]==0x480bc600
    assert "/reserved-memory" not in nodes and "/ddr-regions" not in nodes and "/mem-offline" not in nodes
    assert "qcom,board-id" not in nodes["/"] and "qcom,msm-id" not in nodes["/"]
    # Copy the real, synthetic QEMU loader FDT, not a Motorola DT.
    nodes["/"]["compatible"]+=string("moto,oneli")
    nodes["/"]["qcom,board-id"]=cells(0x45,0xc000)
    nodes["/"]["qcom,msm-id"]=cells(530,0x10000)
    nodes["/reserved-memory"]={"#address-cells":cells(2),"#size-cells":cells(2),"ranges":b""}
    if a.case=="ddr-keys-fallback":nodes["/ddr-regions"]={"fixture":b""}
    else:nodes["/mem-offline"]={}
    out=make_fdt(nodes)
    assert len(out)<BLOCK and load(out)==nodes,"FDT round trip"
    a.input.write_bytes(out)
    a.loader.write_bytes(source)
def verify_serial(log,status,reason):
    raw=log.replace(b"\r",b"")
    witness=f"N1 PID1 status={status} valid=1 reason={reason} pstore=unavailable".encode()
    assert raw.count(witness)==1 and b"N1 PID1 FAIL" not in raw and b"Kernel panic" not in raw
    assert raw.count(f"oneli-fdt: v1 {status} 1".encode())==1
    assert raw.count(f"oneli-fdt-reason: v1 {status} 1 {reason}".encode())==1
    assert b"Linux version "+RELEASE.encode()+b" " in raw and b"reboot: Power down" in raw
    return witness.decode()

def verify_prior(prior,out):
    hashes=(prior/"qemu-input-sha256.txt").read_text().splitlines()
    assert [l.split()[0] for l in hashes]==[IMAGE,INIT,INITRD]
    entry=(prior/"early-debug/entry.log").read_text()
    assert "N1 ENTRY pc=40200000 x0=48200000 x1=0 x2=0 x3=0" in entry
    assert "N1 SELECT_RETURN pc=419f6d78 fdt=48200000" in entry
    assert "0x4254eff0:\t0x0000000000000004\t0x0000000000000001" in entry
    assert "0x4254f000:\t0x0000000000000000" in entry
    assert (prior/"early-debug/entry-result.txt").read_text().strip()=="0"
    assert re.search(r"^N1 DIAGNOSTIC serial bytes \d+ guest_rc 0$", (prior/"early-debug.log").read_text(),re.M)
    raw=(prior/"early-debug/serial.log").read_bytes()
    witness=verify_serial(raw,4,0)
    d=out/"identity-fallback";d.mkdir()
    for f in ("entry.log","serial.log","qemu-command.json"):
        shutil.copyfile(prior/"early-debug"/f,d/f)
    result={"case":"identity-fallback","status":4,"valid":1,"reason":0,"guest_rc":0,
            "serial_sha256":sha(raw),"evidence_run":49291262786,"reused_without_boot":True}
    print("PASS QEMU identity-fallback",witness,"reused 49291262786",flush=True)
    return result

def run(a):
    a.out.mkdir(parents=True,exist_ok=False)
    raw=a.image.read_bytes()
    assert sha(raw)==IMAGE and sha(a.initrd.read_bytes())==INITRD
    assert raw[56:60]==b"ARM\x64" and struct.unpack_from("<QQ",raw,8)==(0,37748736)
    syms={}
    for line in a.system_map.read_text().splitlines():
        v,t,n=line.split(maxsplit=2);syms[n]=int(v,16)
    physical=lambda n:ENTRY+syms[n]-syms["_text"]
    assert physical("__pi_oneli_fdt_reason")==0x4254f000
    assert physical("__pi_oneli_fdt_output_end")-16==0x4254eff0
    results=[verify_prior(a.prior,a.out)]
    (a.out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    for case,reason in CASE.items():
        d=a.out/case;d.mkdir()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        qemu=["qemu-system-aarch64","-machine","virt-8.2,dtb-randomness=off",
              "-cpu","cortex-a57","-m","1024","-smp","2","-accel","tcg","-nodefaults",
              "-nographic","-monitor","none","-serial","stdio","-no-reboot",
              "-kernel",str(a.image),"-initrd",str(a.initrd),"-append",CMD,
              "-S","-gdb",f"tcp:127.0.0.1:{port}"]
        (d/"qemu-command.json").write_text(json.dumps(qemu)+"\n")
        rawpath,inp,readback,loader=[d/x for x in ("raw.bin","input.dtb","readback.bin","loader.dtb")]
        cmd=shlex.join([sys.executable,str(Path(__file__).resolve()),"inject",case,str(rawpath),str(inp),str(loader)])
        script=d/"entry.gdb"
        script.write_text(f"""set pagination off
set confirm off
set architecture aarch64
set remotetimeout 10
set tcp auto-retry on
target remote 127.0.0.1:{port}
hbreak *{ENTRY:#x}
continue
printf "N1 ENTRY pc=%lx x0=%lx x1=%lx x2=%lx x3=%lx\\n",$pc,$x0,$x1,$x2,$x3
if $pc != {ENTRY:#x} || $x0 != {SOURCE:#x} || $x1 || $x2 || $x3
 quit 1
end
dump binary memory {rawpath} $x0 $x0+{BLOCK:#x}
shell {cmd}
restore {inp} binary $x0
dump binary memory {readback} $x0 $x0+{BLOCK:#x}
delete breakpoints
hbreak *{physical("__pi_oneli_fdt_test_select"):#x}
continue
printf "N1 SELECT pc=%lx fdt=%lx mapped_end=%lx\\n",$pc,$x0,$x1
if $x0 != {SOURCE:#x} || $x1 != {SOURCE+BLOCK:#x}
 quit 1
end
delete breakpoints
hbreak *$x30
continue
printf "N1 SELECT_RETURN pc=%lx fdt=%lx\\n",$pc,$x0
if $x0 != {SOURCE:#x}
 quit 1
end
set $s=*(unsigned long long*){physical("__pi_oneli_fdt_output_end")-16:#x}
set $v=*(unsigned long long*){physical("__pi_oneli_fdt_output_end")-8:#x}
set $r=*(unsigned long long*){physical("__pi_oneli_fdt_reason"):#x}
printf "N1 PI status=%lx valid=%lx reason=%lx\\n",$s,$v,$r
if $s != 9 || $v != 1 || $r != {reason}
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
                        sp.run(["gdb-multiarch","--batch","-nx","-x",str(script)],stdout=log,stderr=sp.STDOUT,check=True,timeout=45)
                    payload=inp.read_bytes()
                    original=rawpath.read_bytes()
                    actual=readback.read_bytes()
                    assert len(original)==len(actual)==BLOCK
                    assert actual[:len(payload)]==payload and actual[len(payload):]==original[len(payload):],"exact x0 readback"
                    assert loader.read_bytes()==real_fdt(original),"actual loader bytes"
                    rc=guest.wait(timeout=45)
                finally:
                    if guest.poll() is None:guest.kill();guest.wait()
        finally:
            # Only synthetic FDTs and logs, not raw RAM, are retained.
            for f in (rawpath,readback):f.unlink(missing_ok=True)
        assert rc==0
        serial=(d/"serial.log").read_bytes()
        gdb=(d/"gdb.log").read_text()
        assert f"N1 PI status=9 valid=1 reason={reason}" in gdb
        witness=verify_serial(serial,9,reason)
        result={"case":case,"status":9,"valid":1,"reason":reason,"guest_rc":rc,
                "entry":hex(ENTRY),"source":hex(SOURCE),"loader_sha256":sha(loader.read_bytes()),
                "input_sha256":sha(payload),"serial_sha256":sha(serial),"exact_x0_readback":True}
        results.append(result)
        (a.out/"results.json").write_text(json.dumps(results,indent=2)+"\n")
        print("PASS QEMU",case,witness,"input",result["input_sha256"],flush=True)
    assert len(results)==3
    print("PASS retained N1: all three real same-boot PID1 controls",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    i=sub.add_parser("inject")
    i.add_argument("case",choices=CASE)
    for x in ("raw","input","loader"):i.add_argument(x,type=Path)
    r=sub.add_parser("run")
    for x in ("image","initrd","system_map","prior","out"):r.add_argument(x,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    if a.cmd=="inject":inject(a)
    else:run(a)
