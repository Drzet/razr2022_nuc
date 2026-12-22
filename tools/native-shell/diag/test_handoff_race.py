#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run init.c's real handoff() in private PID and mount namespaces (host only).

  sudo python3 test_handoff_race.py [path/to/init.c] [runs]

A serial-shell child waits for a missing /dev/ttyGS0, as on the phone. Only the
hardware setup in main() is replaced and the log is opened for append. RESET is
a real reboot() call, which ends just the PID namespace. "late" adds 20 ms to
PID 1's wake-up.
"""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = r'''
int main(void)
{
	if (getpid() != 1) return 1;
	signal(SIGTERM, on_signal); signal(SIGUSR2, on_signal); signal(SIGUSR1, on_signal);
	gadget_bound = 1; run_shell(); usleep(150000); handoff(); return 0;
}
'''
SD = r'''
#include <fcntl.h>
#include <unistd.h>
int main(void){int f=open("/dev/kmsg",O_WRONLY|O_APPEND);(void)!write(f,"SYSTEMD\n",8);return 42;}
'''

def sub(s, a, b):
    if s.count(a) < 1: sys.exit("init.c changed, update this test: " + a)
    return s.replace(a, b)

def build(d, src):
    s = open(src).read(); s = s[:s.index("int main(void)")] + MAIN
    s = sub(s, '"/dev/kmsg", O_WRONLY', '"/dev/kmsg", O_WRONLY | O_APPEND')
    s = sub(s, "int flags = O_WRONLY", "int flags = O_WRONLY | O_APPEND")
    late = sub(s, "sleep(1); kill(-1, SIGKILL);", "sleep(1); usleep(20000); kill(-1, SIGKILL);")
    for n, t in (("asis", s), ("late", late), ("sd", SD)):
        open(f"{d}/{n}.c", "w").write(t)
        subprocess.run(["gcc", "-static", "-O2", "-w", f"{d}/{n}.c", "-o", f"{d}/{n}"], check=True)

def one(d, n, k):
    r = f"{d}/{n}{k}"
    for x in ("dev", "proc", "sys", "run", "tmp", "mnt/fw", "debian/lib/systemd", "debian/mnt/fw"): os.makedirs(f"{r}/{x}")
    shutil.copy(f"{d}/{n}", r + "/init"); shutil.copy(f"{d}/sd", r + "/debian/lib/systemd/systemd"); open(r + "/dev/kmsg", "w").close()
    p = subprocess.run(["unshare", "-m", "-p", "-f", "--kill-child", "sh", "-c",
        f"mount --make-rprivate /; mount --bind {r} {r}; for d in dev proc sys run mnt/fw debian; do mount --bind {r}/$d {r}/$d; done; exec chroot {r} /init"],
        capture_output=True, timeout=60)
    log = open(r + "/dev/kmsg").read()
    return "signal 15, reboot" in log, "systemd" if "SYSTEMD" in log else "RESET" if p.returncode == -1 else f"rc {p.returncode}"

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else HERE + "/../init.c"; runs = int(sys.argv[2]) if len(sys.argv) > 2 else 40; bad = 0
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(8) as ex:
        build(d, src)
        for n in ("asis", "late"):
            res = list(ex.map(lambda k: one(d, n, k), range(runs)))
            c = {x: sum(r[1] == x for r in res) for x in sorted({r[1] for r in res})}
            print(f"{n}: {c}, 'signal 15, reboot' printed {sum(r[0] for r in res)}/{runs}"); bad += runs - c.get("systemd", 0)
    sys.exit(bool(bad))

if __name__ == "__main__": main()
