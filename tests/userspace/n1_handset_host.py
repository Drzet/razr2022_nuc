#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compile only wrapped host tests for standalone N1 source; no device access."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"tests/userspace"
R42=ROOT/"userspace/adapter-status"
WRAPS=("getpid uname clock_gettime clock_nanosleep nanosleep reboot pause "
       "fstatfs statx mount readdir open openat pipe2 fork poll read kill waitpid "
       "__read_chk __poll_chk").split()

def replace(src,old,new):
    if src.count(old)!=1:
        raise ValueError("fixture anchor changed: "+old)
    return src.replace(old,new)

def run(sanitizer):
    with tempfile.TemporaryDirectory(prefix="n1-handset-host-") as td:
        out=Path(td)
        (out/"kernel.release").write_bytes(b"7.3.0-rc6-g991ea663ec98\n")
        subprocess.run(["python3",str(R42/"configure-release.py"),str(out/"kernel.release"),td],
                       check=True,timeout=10)
        src=(HERE/"test_adapter_status.c").read_text()
        src=replace(src,"int main(void)\n","int old_fixture_main(void)\n")
        src=replace(src,"static enum result reported = SELECTED;",
            """static enum result reported = SELECTED;
static bool handset_fake,handset_early_sleep,handset_short_retry;
static enum result handset_identity_result,handset_report;
static int64_t handset_identity_ms,handset_observation_ms;
static unsigned handset_record_opens;""")
        src=replace(src,"tick+=fake_finish;p->revents=POLLIN;return 1;",
            """int64_t delta=handset_fake?(pipe_calls==1?handset_identity_ms:handset_observation_ms):fake_finish;
    if(delta>ms){tick+=ms;return 0;}
    tick+=delta;p->revents=POLLIN;return 1;""")
        src=replace(src,"*(unsigned char*)buf=reported;return 1;",
            "*(unsigned char*)buf=handset_fake?(pipe_calls==1?handset_identity_result:handset_report):reported;return 1;")
        src=replace(src,"if(end>tick)tick=end;","if(!handset_early_sleep&&end>tick)tick=end;")
        src=replace(src,"tick+=(int64_t)t->tv_sec*1000+t->tv_nsec/1000000;return 0;",
            "if(!handset_short_retry)tick+=(int64_t)t->tv_sec*1000+t->tv_nsec/1000000;\n    return 0;")
        src=replace(src,"if(strstr(p,STATUS)){",'if(strstr(p,STATUS)||strstr(p,"/sys/firmware/oneli_fdt_reason")){')
        generated=out/"fixture.c"
        generated.write_text(src+"\n"+(HERE/"n1_handset_test.c").read_text())
        flags=["-std=c11","-Os","-Wall","-Wextra","-Werror","-fno-ident"]
        env=dict(os.environ)
        if sanitizer:
            flags+=["-O1","-g","-fno-pie","-no-pie","-fsanitize=address,undefined",
                    "-fno-omit-frame-pointer"]
            env.update(ASAN_OPTIONS="detect_leaks=0",UBSAN_OPTIONS="halt_on_error=1")
        exe=out/"host-fixture"
        subprocess.run(["cc",*flags,"-I",str(HERE),"-I",td,"-o",str(exe),str(generated),
                        "-Wl,"+",".join("--wrap="+x for x in WRAPS)],check=True,timeout=90)
        subprocess.run([str(exe)],env=env,check=True,timeout=45)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sanitizer",action="store_true")
    run(p.parse_args().sanitizer)
