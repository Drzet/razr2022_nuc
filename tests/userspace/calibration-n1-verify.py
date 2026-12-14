#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compile/inspect the two fixed controls privately; retain text only.

No execution of the standalone controls, no image or initramfs operations.
The native ARM64 coordinator may select gcc/readelf/nm using the same script.
"""
import argparse
import hashlib
import json
import pathlib
import re
import struct
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
RELEASE = "7.3.0-rc6-g991ea663ec98"
ALLOWED = set("""__errno_location __stack_chk_fail __stack_chk_guard __read_chk __poll_chk
_exit clock_gettime clock_nanosleep close closedir fdopendir fork fstat fstatfs
getpid kill memchr memcmp memcpy memset mount nanosleep open openat pause
pipe2 poll read readdir reboot statx strcmp strlen uname waitpid write""".split())
REQUIRED = set("""clock_gettime clock_nanosleep mount open openat read reboot uname pipe2
fork poll kill waitpid statx fstatfs nanosleep pause""".split())
GUARDS = {"__stack_chk_guard", "__stack_chk_fail"}
MARKERS = {41: b"N1_CALIBRATION_41_SECONDS\0",
           379: b"N1_CALIBRATION_379_SECONDS\0"}
FORBIDDEN = (b"N1_QEMU_CASE", b"n1-qemu-mismatched-release", b"N1Q FIXTURE")
CFLAGS = ("-std=c11", "-Os", "-Wall", "-Wextra", "-Werror", "-fno-ident",
          "-fno-pie", "-ffunction-sections", "-fdata-sections", "-fstack-protector-strong")
LDFLAGS = ("-static", "-no-pie", "-Wl,--gc-sections,--build-id=none")
PINNED = {
    "userspace/n1-handset/init.c": "3f9557d51698218c2af6e2f64ff90d04a47f3db9508af1c0de14e27cf74511f1",
    "userspace/n1-handset/handset.h": "27b4ccc83c14d190c1fc63ebb3626fbe7bd62c2447cf0341214b804a55791eb9",
    "tests/userspace/n1_handset_test.c": "b633980c73e3fb0b2fbbe6309593b6c68c802a9ab9fd7180bb5601271d5c54a5",
    "tests/userspace/n1_handset_host.py": "2d4741b316cb584234b62511b6158f17d427888651889b74fbca0426249ff0c1",
    "tests/userspace/n1_consumer.h": "10c07e4e60f5fdac97363ad42065575592fe2999d58d71f01f9c2391f3d10303",
    "userspace/adapter-status/init.c": "0320c921c8222be1238712c196c2a61b33e0898018c960d10dc37b9c133e8bce",
    "tests/userspace/test_adapter_status.c": "80bc3c67a2fc887c2ecc289151b4c4c1e2ad4aa0c2cde79bc903eb9960293d86",
    "userspace/adapter-status/configure-release.py": "fc3f467fac18f97c0cae03947fa587e978a513ba176ad5095cbbd0affb991d0f",
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def capture(cmd):
    return subprocess.check_output(cmd, cwd=ROOT, timeout=90, text=True)

def run(cmd):
    subprocess.run(cmd, cwd=ROOT, timeout=90, check=True)

def elf_gate(binary):
    require(len(binary) >= 64 and binary[:7] == b"\x7fELF\x02\x01\x01",
            "not little-endian ELF64")
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", binary)
    require(h[1:4] == (2, 183, 1), "not AArch64 ET_EXEC")
    entry, phoff, phsize, phnum = h[4], h[5], h[9], h[10]
    require(phsize == 56 and phnum > 0 and phoff + phsize*phnum <= len(binary),
            "invalid program header table")
    headers = [struct.unpack_from("<IIQQQQQQ", binary, phoff+i*phsize)
               for i in range(phnum)]
    require(not any(p[0] in (2, 3) for p in headers), "PT_DYNAMIC/PT_INTERP")
    loads = [p for p in headers if p[0] == 1]
    require(loads and all((p[1]&3)!=3 for p in loads), "W+X load segment")
    require(any(p[1]&1 and p[3] <= entry < p[3]+p[6] for p in loads),
            "entry outside executable load")
    require(any(p[1]&2 for p in loads), "no writable load")
    stacks = [p for p in headers if p[0] == 0x6474e551]
    require(len(stacks)==1 and not stacks[0][1]&1, "executable/unknown stack")

def build(args, seconds, out):
    path = "userspace/n1-calibration/control%d.c" % seconds
    with tempfile.TemporaryDirectory(prefix="n1-control-%d-" % seconds) as d:
        tmp = pathlib.Path(d)
        obj, exe = tmp/"consumer.o", tmp/"consumer"
        (tmp/"kernel.release").write_text(RELEASE+"\n")
        run(["python3", "userspace/adapter-status/configure-release.py",
             str(tmp/"kernel.release"), d])
        header = (tmp/"expected-release.h").read_bytes()
        require(header == ('#define EXPECTED_RELEASE "'+RELEASE+'"\n').encode(),
                "generated release header differs")
        run([args.cc, *CFLAGS, "-I"+d, "-c", path, "-o", str(obj)])
        run([args.cc, *LDFLAGS, "-o", str(exe), str(obj)])
        binary = exe.read_bytes()
        elf_gate(binary)
        elf = capture([args.readelf, "-h", "-l", "-d", str(exe)])
        require(not re.search(r"\b(?:INTERP|NEEDED|DYNAMIC)\b", elf),
                "forbidden ELF fields")
        imports_text = capture([args.nm, "-u", str(obj)])
        imports = {line.split()[-1] for line in imports_text.splitlines() if line.strip()}
        require(not imports-ALLOWED, "unexpected imports: "+str(sorted(imports-ALLOWED)))
        require(REQUIRED|GUARDS <= imports, "missing required imports: "+
                str(sorted((REQUIRED|GUARDS)-imports)))
        defined = capture([args.nm, "--defined-only", str(exe)])
        require(re.search(r" [Tt] main$", defined, re.M), "main missing")
        require(not re.search(r"\s(?:unused_round42_main|handset_main|n1_host_slot|n1_deadline)(?:\.[^\s]+)?$", defined, re.M),
                "excluded diagnostic symbol retained")
        relocs = capture([args.readelf, "-rW", str(obj)])
        require(all(g in relocs for g in GUARDS), "stack protector relocations missing")
        require(all(s+b"\0" in binary for s in (RELEASE.encode(),
                b"oneli_fdt_status", b"oneli_fdt_reason")), "required binary marker missing")
        require(not any(s in binary for s in FORBIDDEN), "emulator marker retained")
        require(binary.count(MARKERS[seconds])==1 and
                MARKERS[379 if seconds==41 else 41] not in binary, "control marker ambiguous")
        result = {"seconds":seconds, "marker":MARKERS[seconds][:-1].decode(),
                  "source":path, "source_sha256":sha((ROOT/path).read_bytes()),
                  "release":RELEASE, "release_header_sha256":sha(header),
                  "bytes":len(binary), "sha256":sha(binary),
                  "imports":sorted(imports), "allowed_imports":len(ALLOWED),
                  "required_imports":len(REQUIRED), "stack_guard_imports":sorted(GUARDS),
                  "unexpected_imports":0, "missing_required_imports":0,
                  "static_elf":"PASS", "negative_symbols":"PASS",
                  "markers":"PASS", "stack_guard_relocations":"PASS",
                  "cflags":list(CFLAGS), "ldflags":list(LDFLAGS)}
        if out is not None:
            (out/("control%d-elf.txt"%seconds)).write_text(elf)
            (out/("control%d-imports.txt"%seconds)).write_text(imports_text)
            (out/("control%d-guards.txt"%seconds)).write_text(
                "\n".join(line for line in relocs.splitlines()
                          if any(g in line for g in GUARDS))+"\n")
            (out/("control%d-result.json"%seconds)).write_text(
                json.dumps(result, indent=2, sort_keys=True)+"\n")
        return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cc", default="aarch64-linux-gnu-gcc")
    p.add_argument("--readelf", default="aarch64-linux-gnu-readelf")
    p.add_argument("--nm", default="aarch64-linux-gnu-nm")
    p.add_argument("--evidence", required=True, type=pathlib.Path)
    args=p.parse_args()
    out=args.evidence.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for path,digest in PINNED.items():
        require(sha((ROOT/path).read_bytes())==digest, "accepted input differs: "+path)
    specs = capture([args.cc,"-dumpspecs"])
    tools={"cc":capture([args.cc,"--version"]), "readelf":capture([args.readelf,"--version"]),
           "nm":capture([args.nm,"--version"]), "specs_sha256":sha(specs.encode()),
           "target":capture([args.cc,"-dumpmachine"]).strip()}
    (out/"tools.json").write_text(json.dumps(tools,indent=2,sort_keys=True)+"\n")
    results=[]
    for seconds in (41,379):
        first=build(args,seconds,out)
        second=build(args,seconds,None)
        require(first==second, "nonrepeatable control %d"%seconds)
        results.append(first)
        print("PASS control %d seconds bytes=%d sha256=%s imports=%d repeatable"%(
            seconds,first["bytes"],first["sha256"],len(first["imports"])))
    require(results[0]["sha256"]!=results[1]["sha256"], "controls indistinguishable")
    (out/"control-manifest.json").write_text(json.dumps(
        {"controls":results,"toolchain":tools,"repeat_builds":2,
         "scope":"offline compiler output only; no executable retained",
         "source_revision":capture(["git","rev-parse","HEAD"]).strip()},
        indent=2,sort_keys=True)+"\n")
    print("N1_CALIBRATION_ARM64_PASS controls=2 builds=4")

if __name__=="__main__":
    main()
