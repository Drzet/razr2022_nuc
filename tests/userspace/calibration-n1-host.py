#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Focused wrapped control fixture, reusing the pinned handset fixture generator.

The adaptation is only in disposable test source. Production controls have
separate immutable translation units and are never executed by this runner.
Use --compile-only with the ARM64 cross compiler to verify fixture portability;
on a native ARM64 host use --static --cc gcc to execute the wrapped fixture.
"""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent

def replace(src, old, new):
    if src.count(old) != 1:
        raise ValueError("accepted fixture anchor changed: " + old)
    return src.replace(old, new)

def run(seconds, sanitizer, cc, static, compile_only, readelf):
    # Read the unchanged accepted runner, keep its exact wrappers and
    # generation code; replace only the final test selection and compiler.
    src = (HERE / "n1_handset_host.py").read_text()
    src = src.split('if __name__=="__main__":', 1)[0]
    src = replace(src, "def run(sanitizer):",
                  "def run(sanitizer,seconds,cc,static,compile_only,readelf):")
    src = replace(src,
        '        generated.write_text(src+"\\n"+(HERE/"n1_handset_test.c").read_text())',
        '''        accepted=replace((HERE/"n1_handset_test.c").read_text(),
                                "int main(void)\\n","int accepted_handset_fixture_main(void)\\n")
        generated.write_text(src+"\\n"+accepted+"\\n#define FIXTURE_SECONDS "+str(seconds)+"\\n"+
                             (HERE/"calibration-n1-test.c").read_text())''')
    src = replace(src, '        env=dict(os.environ)',
                  '''        flags+=["-fstack-protector-strong"]
        if static:
            flags+=["-static","-no-pie"]
        env=dict(os.environ)''')
    src = replace(src, 'subprocess.run(["cc",*flags,',
                  'subprocess.run([cc,*flags,')
    src = replace(src,
        '        subprocess.run([str(exe)],env=env,check=True,timeout=45)',
        '''        if compile_only:
            elf=subprocess.check_output([readelf,"-h","-l","-d",str(exe)],text=True)
            assert "AArch64" in elf and "ELF64" in elf and "EXEC" in elf
            assert not any(x in elf for x in ("INTERP","NEEDED","DYNAMIC"))
            print("N1_CALIBRATION_WRAPPED_ARM64_COMPILE_PASS seconds="+str(seconds))
        else:
            subprocess.run([str(exe)],env=env,check=True,timeout=45)''')
    ns = {"__name__": "calibration_fixture", "__file__": str(HERE / "n1_handset_host.py")}
    exec(compile(src, str(HERE / "n1_handset_host.py"), "exec"), ns)
    ns["run"](sanitizer, seconds, cc, static, compile_only, readelf)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seconds", type=int, choices=(41, 379), required=True)
    p.add_argument("--sanitizer", action="store_true")
    p.add_argument("--cc", default="cc")
    p.add_argument("--static", action="store_true")
    p.add_argument("--compile-only", action="store_true")
    p.add_argument("--readelf", default="aarch64-linux-gnu-readelf")
    args = p.parse_args()
    if args.sanitizer and (args.static or args.compile_only):
        p.error("sanitizer mode is host dynamic only")
    if args.compile_only and not args.static:
        p.error("ARM64 compile-only fixture must link statically")
    run(args.seconds, args.sanitizer, args.cc, args.static, args.compile_only, args.readelf)
