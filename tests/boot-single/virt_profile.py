#!/usr/bin/env python3
"""Round 38: real QEMU direct boot, controlled firmware input, serial verification."""
import argparse
import hashlib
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

from run import dt, check, intervals

ROOT = Path(__file__).resolve().parent
RAM = 0x40000000
RAM_END = 0xc0000000
BLOCK = 0x200000
PAGE = 4096
MACHINE = ["-machine", "virt-8.2,dtb-randomness=off", "-cpu", "cortex-a57",
           "-m", "2048", "-smp", "2", "-accel", "tcg", "-nodefaults",
           "-nographic", "-monitor", "none", "-serial", "stdio", "-no-reboot"]
ONE = "console=ttyAMA0 rdinit=/init test=one rodata=off"
TWO = "console=ttyAMA0 rdinit=/init test=two"
LOADER = "console=ttyAMA0 rdinit=/init test=loader"
RM = "/reserved-memory"
MEM = "/memory@40000000"


def call(*args, **kw):
    return sp.run([str(x) for x in args], check=True, **kw)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def nodes(path):
    return dt["parse_fdt"](path.read_bytes())


def u64(raw):
    check(len(raw) == 8, "one u64")
    return struct.unpack(">Q", raw)[0]


def align(value, size):
    return (value + size - 1) & ~(size - 1)


def placement(image, initrd):
    # QEMU v8.2.0 hw/arm/boot.c load_aarch64_image and
    # arm_setup_direct_kernel_boot. The real entry/x0 are checked by GDB.
    h = image.read_bytes()[:64]
    check(h[56:60] == b"ARM\x64", "ARM64 Image header")
    off, size = struct.unpack_from("<QQ", h, 8)
    check(size and size % PAGE == 0 and size >= image.stat().st_size, "runtime extent")
    entry = RAM + off + (BLOCK if off < PAGE else 0)
    start = align(max(RAM + 128*1024*1024, entry + size), PAGE)
    end = start + initrd.stat().st_size
    source = align(end, BLOCK)
    check(entry >= RAM and entry+size <= start < end <= source and
          end % PAGE == 0 and source + BLOCK <= 0x80000000, "backing placement")
    return dict(entry=entry, image_size=size, initrd_start=start, initrd_end=end, source=source)


def check_loader(path, p):
    t = nodes(path)
    check(intervals(t[MEM].props["reg"]) == [(RAM, RAM_END)], "QEMU actual RAM")
    ch = t["/chosen"].props
    check(u64(ch["linux,initrd-start"]) == p["initrd_start"] and
          u64(ch["linux,initrd-end"]) == p["initrd_end"], "actual initrd bounds")
    check(ch["bootargs"] == LOADER.encode()+b"\0", "loader marker")
    check("kaslr-seed" not in ch and "rng-seed" not in ch, "randomness disabled")
    return t


def pack(src, dst):
    call("dtc", "-q", "-I", "dtb", "-O", "dtb", "-o", dst, src)


def create(path, node):
    call("fdtput", "-c", path, node)


def put(path, node, key, *cells, typ="x"):
    call("fdtput", "-t", typ, path, node, key, *cells)


def excluded(path):
    return (path == "/chosen" or path.startswith("/memory@") or
            path == RM or path.startswith(RM+"/") or path == "/test-consumer")


def topology(t):
    # Independent byte-level walk inherited from Round 34/36, compared to
    # the late guest's libfdt traversal. Do not hash or print seed values.
    def record(p, k, v):
        h = 14695981039346656037
        for b in p.encode()+b"\0"+k.encode()+b"\0"+v:
            h = ((h ^ b) * 1099511628211) & ((1<<64)-1)
        return h
    h = n = m = 0
    for p, node in t.items():
        if excluded(p):
            continue
        n += 1
        h ^= record(p, "", b"")
        for k, v in node.props.items():
            if k in ("kaslr-seed", "rng-seed"):
                continue
            m += 1
            h ^= record(p, k, v)
    return dict(nodes=n, props=m, hash=f"{h:016x}")


def prepare(work, image, initrd, build, evidence):
    work.mkdir(parents=True, exist_ok=True)
    p = placement(image, initrd)
    dump = work/"loader.dtb"
    cmd = ["qemu-system-aarch64", *MACHINE, "-kernel", str(image), "-initrd", str(initrd),
           "-append", LOADER]
    cmd[2] += f",dumpdtb={dump}"
    (evidence/"dump-command.txt").write_text(shlex.join(cmd)+"\n")
    call(*cmd, timeout=30)
    t = check_loader(dump, p)
    check(RM not in t and "/test-consumer" not in t, "template fixture namespace")
    check(not any(dt["onecell"](n, "phandle") in (0x1000, 0x1001) for n in t.values()),
          "test phandle collision")
    template = work/"template-unpacked.dtb"
    template.write_bytes(dump.read_bytes())
    create(template, RM)
    put(template, RM, "#address-cells", "2")
    put(template, RM, "#size-cells", "2")
    put(template, RM, "ranges")
    adsp = RM+"/memory@85700000"
    create(template, adsp)
    put(template, adsp, "reg", "0", "85700000", "0", "2800000")
    put(template, adsp, "no-map")
    put(template, adsp, "phandle", "1000")
    create(template, "/test-consumer")
    put(template, "/test-consumer", "memory-region", "1000")
    pack(template, work/"template.dtb")
    check(topology(nodes(work/"template.dtb")) == topology(t), "emulator topology")
    # Two synthetic banks carve one intentional 2 MiB gap from real virt RAM.
    # All other ranges are test allocations within the verified RAM extent,
    # not assertions about Oneli's hardware.
    dts = f"""/dts-v1/;
/memreserve/ 0xb0600000 0x200000;
/ {{
 #address-cells = <2>; #size-cells = <2>;
 memory {{ device_type = "memory"; reg = <0 0x40000000 0 0x40000000 0 0x80200000 0 0x3fe00000>; }};
 chosen {{
  bootargs = "{ONE}";
  linux,initrd-start = /bits/ 64 <{p['initrd_start']:#x}>;
  linux,initrd-end = /bits/ 64 <{p['initrd_end']:#x}>;
  linux,usable-memory-range = <0 0x40000000 0 0x40000000 0 0x80200000 0 0x3fe00000>;
  kaslr-seed = /bits/ 64 <0x123456789abcdef0>;
  test,adsp-region = <0x1001>;
 }};
 reserved-memory {{
  #address-cells = <2>; #size-cells = <2>; ranges;
  adsp_region@85700000 {{ reg = <0 0x85700000 0 0x2800000>; no-map; phandle = <0x1001>; }};
  secure@a1200000 {{ reg = <0 0xa1200000 0 0x200000>; no-map; }};
  fixed@b0200000 {{ reg = <0 0xb0200000 0 0x200000>; }};
  test-pool {{ size = /bits/ 64 <0x200000>; alignment = /bits/ 64 <0x200000>;
              alloc-ranges = <0 0xb0000000 0 0x800000>; }};
 }};
 vendor-only {{ compatible = "test,discard"; }};
}};
"""
    (work/"source.dts").write_text(dts)
    call("dtc", "-q", "-I", "dts", "-O", "dtb", "-o", work/"source.dtb", work/"source.dts")
    fallback = work/"fallback-unpacked.dtb"
    fallback.write_bytes(dump.read_bytes())
    put(fallback, "/chosen", "bootargs", TWO, typ="s")
    put(fallback, "/chosen", "kaslr-seed", "12345678", "9abcdef0")
    pack(fallback, work/"fallback.dtb")
    check(topology(nodes(work/"fallback.dtb")) == topology(t), "fallback topology")
    pi = build/"arch/arm64/kernel/pi"
    pi.mkdir(parents=True, exist_ok=True)
    (pi/"oneli-fdt-virt.dtb").write_bytes((work/"template.dtb").read_bytes())
    length = (work/"source.dtb").stat().st_size
    check(40 < length <= PAGE and (work/"fallback.dtb").stat().st_size != length, "fixture extent")
    (pi/"oneli-fdt-virt-size.h").write_text(f"#define FDT_TEST_BYTES {length}\n")
    p.update(topology=topology(t), template_sha=sha(work/"template.dtb"),
             source_sha=sha(work/"source.dtb"), fallback_sha=sha(work/"fallback.dtb"),
             source_size=length, fallback_size=(work/"fallback.dtb").stat().st_size)
    (work/"preflight.json").write_text(json.dumps(p, indent=2)+"\n")
    (evidence/"preflight.json").write_text(json.dumps(p, indent=2)+"\n")
    print("PASS real emulator template and placement preflight", flush=True)


def verify_host(work, output):
    t, o = nodes(work/"template.dtb"), nodes(output)
    additions = {RM+"/secure@a1200000", RM+"/fixed@b0200000",
                 RM+"/header@b0600000", RM+"/test-pool"}
    check(set(o)-set(t) == additions and set(t) <= set(o), "host topology additions")
    for p, n in t.items():
        if p not in (MEM, "/chosen"):
            check(o[p].props == n.props, "changed template node "+p)
    check(intervals(o[MEM].props["reg"]) ==
          [(RAM, 0x80000000), (0x80200000, RAM_END)], "selected banks")
    check(o["/chosen"].props["test,adsp-region"] == t[RM+"/memory@85700000"].props["phandle"],
          "remapped reference")
    raw = output.read_bytes()
    offset = struct.unpack_from(">I", raw, 16)[0]
    check(struct.unpack_from(">QQQQ", raw, offset) == (0xb0600000, BLOCK, 0, 0),
          "header exclusion")
    check(intervals(o[RM+"/header@b0600000"].props["reg"]) == [(0xb0600000, 0xb0800000)],
          "header mirror")
    print("PASS independent profile output oracle")


def inject(work, case, raw, target):
    p = json.loads((work/"preflight.json").read_text())
    actual = check_loader(raw, p)
    prior = nodes(work/"loader.dtb")
    check(set(actual) == set(prior) and all(actual[k].props == prior[k].props for k in actual),
          "actual running machine differs from preflight")
    src = work/("source.dtb" if case == "one" else "fallback.dtb")
    data = src.read_bytes()
    # Readable extent is the real RAM backing dumped by GDB. The selected
    # fixture occupies its start. QEMU randomness is disabled, so replacing
    # the prefix leaves no other original seed copy in that backing.
    check(len(data) <= raw.stat().st_size == BLOCK, "backing extent")
    target.write_bytes(data)


def values(log, marker):
    line, = re.findall(r"^.*"+re.escape(marker)+r" ([^\r\n]+)$", log, re.M)
    return dict(x.split("=", 1) for x in line.split())


def merged_ranges(log):
    spans = []
    for base, size in re.findall(r"R38 BANK base=([0-9a-f]+) size=([0-9a-f]+) flags=[0-9a-f]+", log):
        a, n = int(base, 16), int(size, 16)
        spans.append((a, a+n))
    result = []
    for a, b in sorted(spans):
        if result and result[-1][1] == a:
            result[-1] = (result[-1][0], b)
        else:
            result.append((a,b))
    return result


def verify_serial(log, case, p, output):
    pi = values(log, "R38 PI")
    original, selected, saved, fixed, out = [int(pi[k], 16) for k in
                                               ("original","selected","saved","fixed","output")]
    check(original == p["source"] and out == output and selected == saved == fixed and
          pi["match"] == "1" and pi["consumed"] == "1", "actual pointer/seed continuity")
    m = values(log, "R38 MEM")
    if case == "one":
        check(selected == out != original and pi["bytes"] == str(p["source_size"]) and
              pi["early"] == pi["feature"] == pi["retired"] == "1" and pi["unchanged"] == "0",
              "selected early witness")
        check(m["gap"] == m["secure"] == m["adsp"] == "0" and
              m["header"] == m["fixed"] == m["reserved"] == "1" and
              int(m["pool"], 16) in (0xb0000000, 0xb0400000) and int(m["size"], 16) == BLOCK,
              "actual excluded/allocated memory")
        expected = [(RAM, 0x80000000), (0x80200000, RAM_END)]
        boot = ONE
    else:
        check(selected == original != out and pi["bytes"] == str(p["fallback_size"]) and
              pi["early"] == "2" and pi["feature"] == pi["retired"] == "0" and
              pi["unchanged"] == "1", "fallback early witness")
        check(m["gap"] == m["secure"] == m["adsp"] == "1" and
              m["pool"] == m["size"] == "0", "fallback memory")
        expected = [(RAM, RAM_END)]
        boot = TWO
    check(merged_ranges(log) == expected, "actual memblock banks")
    late = values(log, "R38 LATE")
    check(late["seed_zero"] == "1" and tuple(int(x,16) for x in late["initrd"].split(":")) ==
          (p["initrd_start"], p["initrd_end"]), "late initrd/seed")
    check("R38 CMD "+boot in log and "R38 PID1 PASS" in log and "Freeing unused kernel" in log,
          "post-init PID1 marker")
    topo = values(log, "R38 TOPO")
    check(topo == {k: str(v) for k,v in p["topology"].items()}, "late emulator topology")
    check("OVERLAP DETECTED!" not in log and "R38 FAIL" not in log and
          "Kernel panic" not in log, "unexpected kernel error")


def run_cases(work, image, initrd, build, evidence):
    p = json.loads((work/"preflight.json").read_text())
    actual = placement(image, initrd)
    check(all(actual[k] == p[k] for k in ("initrd_start", "initrd_end", "source")),
          "new image changes fixture placement")
    p.update(actual)
    nm = sp.check_output(["aarch64-linux-gnu-nm", "-n", str(build/"vmlinux")], text=True)
    sym = {k:int(v,16) for v,k in re.findall(r"^([0-9a-f]+) \w (\S+)$", nm, re.M)}
    check(sym["_end"]-sym["_text"] == p["image_size"], "linked runtime image extent")
    output = p["entry"] + sym["__pi_oneli_fdt_output"]-sym["_text"]
    check(p["entry"] <= output < output+112*1024 <= p["entry"]+p["image_size"],
          "physical output backing")
    (evidence/"actual-placement.json").write_text(json.dumps(dict(p,output=output),indent=2)+"\n")
    for case in ("one", "two"):
        folder = work/case
        folder.mkdir(exist_ok=False)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        qemu = ["qemu-system-aarch64", *MACHINE, "-kernel", str(image), "-initrd", str(initrd),
                "-append", LOADER, "-S", "-gdb", f"tcp:127.0.0.1:{port}"]
        raw, injected, readback = [folder/x for x in ("raw.bin","injected.dtb","readback.bin")]
        script = folder/"gdb.cmd"
        inject_cmd = shlex.join([sys.executable, str(Path(__file__).resolve()), "inject",
                                 str(work),case,str(raw),str(injected)])
        # Hardware breakpoint observes the direct loader's actual PC/x0.
        # It changes only firmware fixture bytes, never PC, x0, or head.S.
        script.write_text(f"""set pagination off
set confirm off
set architecture aarch64
set remotetimeout 15
set tcp auto-retry on
target remote 127.0.0.1:{port}
hbreak *{p['entry']:#x}
continue
printf "R38 ENTRY pc=%lx source=%lx\\n", $pc, $x0
if $pc != {p['entry']:#x} || $x0 != {p['source']:#x}
  quit 1
end
dump binary memory {raw} $x0 $x0+{BLOCK:#x}
shell {inject_cmd}
restore {injected} binary $x0
dump binary memory {readback} $x0 $x0+{BLOCK:#x}
delete breakpoints
detach
quit
""")
        (evidence/f"{case}-command.txt").write_text(shlex.join(qemu)+"\n")
        (evidence/f"{case}-gdb.cmd").write_text(script.read_text())
        serial = evidence/f"{case}-serial.log"
        with serial.open("wb") as s:
            guest = sp.Popen(qemu, stdout=s, stderr=sp.STDOUT)
            try:
                time.sleep(1)
                with (evidence/f"{case}-gdb.log").open("wb") as g:
                    call("gdb-multiarch", "--batch", "-nx", "-x", script,
                         stdout=g, stderr=sp.STDOUT, timeout=60)
                data, written = injected.read_bytes(), readback.read_bytes()
                check(written[:len(data)] == data and written[len(data):] == raw.read_bytes()[len(data):],
                      "exact input write/readback")
                check(guest.wait(timeout=180) == 0, "QEMU shutdown")
            finally:
                if guest.poll() is None:
                    guest.kill()
                    guest.wait()
        log = serial.read_text(errors="replace").replace("\r","")
        verify_serial(log, case, p, output)
        print(f"PASS privileged {case}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for name in ("prepare", "run"):
        p = sub.add_parser(name)
        for arg in ("work","image","initrd","build","evidence"):
            p.add_argument(arg, type=lambda s: Path(s).resolve())
    p = sub.add_parser("inject")
    p.add_argument("work",type=Path); p.add_argument("case",choices=("one","two"))
    p.add_argument("raw",type=Path); p.add_argument("target",type=Path)
    p = sub.add_parser("verify-host")
    p.add_argument("work",type=Path); p.add_argument("output",type=Path)
    a = parser.parse_args()
    if a.mode == "inject":
        inject(a.work,a.case,a.raw,a.target)
    elif a.mode == "verify-host":
        verify_host(a.work,a.output)
    else:
        (prepare if a.mode == "prepare" else run_cases)(a.work,a.image,a.initrd,a.build,a.evidence)


if __name__ == "__main__":
    main()
