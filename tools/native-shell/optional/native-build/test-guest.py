#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Runs inside the test machine of test-vm.sh, never on the phone. Real systemd and
control groups, invented temperatures, a small C project in place of the kernel."""
import json, os, subprocess, sys, time
from pathlib import Path

U = Path("/home/zet")
W, CLONE, STATE = U / "work", U / "clone", Path("/var/lib/oneli-build")
TOOL = Path("/opt/tool")
OB = "python3 " + str(TOOL / "oneli-build")
ok = []


def sh(c, **k):
    p = subprocess.run(c, shell=True, capture_output=True, text=True, **k)
    return p.returncode, p.stdout + p.stderr


def expect(text, good, more=""):
    ok.append(bool(good))
    print("%-4s %s%s" % ("ok" if good else "FAIL", text, "" if good else "\n" + str(more)[-1500:]), flush=True)


def wait(f, limit=60):
    t = time.monotonic()
    while time.monotonic() - t < limit:
        if f():
            return True
        time.sleep(0.3)
    return False


def says(**k):
    Path("/run/fake.json.new").write_text(json.dumps(k))
    os.replace("/run/fake.json.new", "/run/fake.json")


state = lambda: json.loads((STATE / "state.json").read_text())
events = lambda: [json.loads(l) for p in sorted((STATE / "records").glob("run-*.events")) for l in p.read_text().splitlines()]
active = lambda u: sh("systemctl is-active " + u)[1].strip() == "active"
idle = lambda: sh("systemctl is-active oneli-build.service")[1].strip() in ("inactive", "failed")
OUT = W / "build/base-cam/home/oneli/linux-ncm/out"
count = lambda: len(list(OUT.glob("*.o"))) if OUT.exists() else 0


def cpu():
    cg = sh("systemctl show -P ControlGroup oneli-build-job.service")[1].strip()
    return int((Path("/sys/fs/cgroup" + cg) / "cpu.stat").read_text().split()[1])


def rehearse():
    c, o = sh(OB + " rehearse")
    print(o)
    expect("rehearsal passes", c == 0 and "RESULT: PASS" in o, sh("journalctl -u 'oneli-build*' --no-pager -n 40")[1])
    expect("rehearsal leaves no units", not list(Path("/run/systemd/system").glob("oneli*build*")))


def build():
    c, o = sh(OB + " start --jobs 2")
    expect("no start without release", c and "no release yet" in o, o)
    rel = json.loads((TOOL / "release.json").read_text())
    rel.update(released=True, commit=json.loads((TOOL / "workload.json").read_text())["commit"])
    (TOOL / "release.json").write_text(json.dumps(rel))
    says(surface_c=41)
    time.sleep(5)
    c, o = sh(OB + " start --jobs 2")
    expect("no start while warm", c and "surface estimate 41.0 C" in o, o)
    says()
    time.sleep(5)
    c, o = sh(OB + " start --jobs 2")
    expect("starts", c == 0 and wait(lambda: count() > 5), o + sh("journalctl -u 'oneli-build*' --no-pager -n 40; tail " + str(STATE / "job.log"))[1])
    says(flip_c=42.4)
    expect("suspended at 42.4 C", wait(lambda: events()[-1]["event"] == "suspended", 20), events())
    a, n = cpu(), count()
    time.sleep(4)
    expect("no CPU time and no new object while suspended", cpu() == a and count() == n, (a, cpu(), n, count()))
    print("     suspended in %s ms" % events()[-1]["took_ms"])
    says()
    expect("goes on after cooling", wait(lambda: events()[-1]["event"] == "resumed" and count() > n, 40), events())
    c, o = sh(OB + " stop")
    expect("clean stop", state()["status"] == "stopped" and events()[-1]["clean"], (o, state()))
    n = count()
    old = {p.name: p.stat().st_mtime_ns for p in OUT.glob("*.o")}
    sh(OB + " start --jobs 1")
    expect("second run goes on", wait(lambda: count() > n + 3), sh("tail " + str(STATE / "job.log"))[1])
    kept = sum(old.get(p.name) == p.stat().st_mtime_ns for p in OUT.glob("*.o"))
    print("     %d of %d objects kept" % (kept, n))
    expect("objects of the first run are kept", 0 < kept <= n, (kept, n))
    # Power loss: no signal reaches anyone, a cut-off object stays behind.
    wait(lambda: count() > n + 12)
    sh("systemctl kill -s KILL --kill-whom=main oneli-build.service")
    expect("supervisor killed: job gone", wait(lambda: not active("oneli-build-job.service") and idle(), 30))
    expect("state still says running", state()["status"] == "running")
    victim = max(OUT.glob("*.o"), key=lambda p: p.stat().st_mtime)
    victim.write_bytes(victim.read_bytes()[:100])
    expect("the cut-off object is newer than the last safe moment", victim.stat().st_mtime >= state()["safe"], (victim.stat().st_mtime, state()))
    says(flip_ma=80, charger="fast")
    time.sleep(5)
    expect("no start while the flip battery charges", "is charging" in sh(OB + " start --jobs 2")[1])
    says()
    time.sleep(5)
    sh(OB + " start --jobs 2")
    time.sleep(5)
    says(flip_ma=80, charger="fast")
    expect("flip charging ends the run", wait(idle, 40) and "charging" in state()["reason"], state())
    says()
    time.sleep(5)
    c, o = sh(OB + " start --jobs 2 --minutes 0.1")
    expect("time budget ends the run", wait(idle, 60) and "budget" in state()["reason"], state())
    (W / "hog").write_text("x")
    sh(OB + " start --jobs 2")
    expect("memory hog ends the job, not the system", wait(idle, 120) and state()["status"] in ("failed", "stopped") and "memory" in state()["reason"], (state(), events()[-3:]))
    print("     " + state()["reason"])
    (W / "hog").unlink()
    sh(OB + " start --jobs 4 --minutes 10")
    expect("too many jobs are refused", "released for at most" in sh(OB + " start --jobs 4")[1])
    c, o = sh(OB + " start --jobs 2")
    print("     right after the memory test: " + ("started" if not c else o.splitlines()[-1].strip()))
    if c:
        time.sleep(45)
        c, o = sh(OB + " start --jobs 2")
    expect("starts once memory has settled", c == 0, o)
    expect("finishes", wait(idle, 200) and state()["status"] == "built", (state(), sh("tail -20 " + str(STATE / "job.log"))[1]))
    expect("result runs and holds every part", sh(str(OUT / "prog"))[1].strip() == "80", sh(str(OUT / "prog"))[1])
    expect("recovery check", state()["recovery"][0].startswith("PASS"), state())
    probe = (W / "probe").read_text()
    print("".join("     " + l + "\n" for l in probe.splitlines()), end="")
    expect("isolation", "REACHED" not in probe and probe.count("refused") == 9, probe)
    expect("no second build of a finished kernel", "already built" in sh(OB + " start --jobs 2")[1])
    print(sh(OB + " report")[1][-2600:])


sys.stdout.reconfigure(line_buffering=True)
try:
    c, o = sh(OB + " setup %s %s" % (W, CLONE))
    expect("setup asks for the recovery record", c and "no recovery record" in o, o)
    sh("%s/tools/oneli-camera/native-build recovery %s save" % (CLONE, W))
    c, o = sh(OB + " setup %s %s" % (W, CLONE))
    expect("setup", c == 0, o)
    c, o = sh(OB + " check")
    expect("check: ready, waiting for the release", "waiting for the release" in o, o)
    {"rehearse": rehearse, "build": build}[sys.argv[1]]()
finally:
    print("RESULT: " + ("PASS" if ok and all(ok) else "FAIL"))
