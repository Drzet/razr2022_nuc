#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Oneli #70. Run install in Konsole. The installed copy handles toggle and remove."""
import hashlib
import math
import tempfile
import os
from pathlib import Path
import re
import select
import shutil
import signal
import subprocess as sp
import sys
import time

HOME = Path.home()
ROOT = HOME / ".local/lib/oneli-brightness"
APP = HOME / ".local/share/applications"
UNIT = "oneli-brightness.service"
SERVICE = HOME / ".config/systemd/user" / UNIT
PROBE = APP / "oneli-brightness-probe.desktop"
SWITCH = APP / "oneli-brightness.desktop"
BACK = Path("/sys/class/backlight/oneli-inner")
SSC = Path("/usr/local/lib/oneli-sensors")
DRM = Path("/sys/class/drm")
RUN = ROOT / "brightness.py"
# #70 full panel readings, with the black floor removed.
WHITE = [(35,5.14),(176,6.73),(351,8.95),(879,36.77),(1758,141.41),(2636,293.69),(3515,575.95)]
MINIMUM, MAXIMUM = 352, 3515
FULL_LUX = 10000
RESPONSE = 1.0
LUX = re.compile(rb'([0-9]+(?:\.[0-9]+)?)\s*lux\b', re.I)


def interp(table, x):
    for (a,b),(c,d) in zip(table,table[1:]):
        if x <= c:
            return b + (d-b)*max(0,x-a)/(c-a)
    return table[-1][1]


def call(*cmd, timeout=6):
    p = sp.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(p.stderr.strip()[-300:] or str(cmd[0])+" failed")
    return p.stdout


def power():
    try:
        panel, = DRM.glob("card*-DSI-1")
        return ((panel/"dpms").read_text().strip()=="On" and
                (panel/"enabled").read_text().strip()=="enabled")
    except (OSError, ValueError):
        return False


def current():
    return int((BACK/"brightness").read_text())


def setlevel(level):
    call("busctl","--system","--timeout=3","call","org.freedesktop.login1",
         "/org/freedesktop/login1/session/auto","org.freedesktop.login1.Session",
         "SetBrightness","ssu","backlight","oneli-inner",str(level))


def sensor():
    return sp.Popen(["stdbuf","-oL",SSC/"ssccli","--sensor","light","--timeout","86400"],
                    stdout=sp.PIPE, env=dict(os.environ, LC_ALL="C", LD_LIBRARY_PATH=str(SSC/"lib")))


def stop(p):
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(2)
        except sp.TimeoutExpired:
            p.kill()
            p.wait()
    p.stdout.close()


def read_events(p, wait):
    buf = b""
    while True:
        if not select.select([p.stdout],[],[],wait())[0]:
            yield None
            continue
        data = os.read(p.stdout.fileno(),65536)
        if not data:
            return
        *lines,buf = (buf+data).split(b"\n")
        for line in reversed(lines):
            m = LUX.search(line)
            if m:
                yield float(m[1])
                break


def bounds(raw, level):
    # #70 measured 624 lux for the white square vs 576 for a white page.
    # [INFERRED] Allow 25% above the interpolated white value plus 2 lux.
    return max(0, raw - 1.25*interp(WHITE, level) - 2), raw


def curve(lux):
    # [INFERRED] 32 lux lies within the owner's last 23.6 to 40.5 lux
    # estimate. Scale 2 gives 1404 there, close to the chosen 1407.
    fraction = math.log1p(min(FULL_LUX,max(0,lux))/2) / math.log1p(FULL_LUX/2)
    return round(MINIMUM + (MAXIMUM-MINIMUM)*fraction)


class Control:
    def __init__(self):
        self.last = None
        self.since = 0

    def target(self, now, level, raw):
        low, high = bounds(raw, level)
        up, down = curve(low), curve(high)
        # One percentage point of noise tolerance. Always allow full scale.
        if up-level >= 35 or (up == MAXIMUM and level < MAXIMUM):
            direction, goal = 1, up
        elif level-down >= 35 or (down == MINIMUM and level > MINIMUM):
            direction, goal = -1, down
        else:
            self.last = None
            return None
        if self.last != direction:
            self.last, self.since = direction, now
            return None
        if now-self.since < RESPONSE:
            return None
        return goal


def listen(p, expected, check=False):
    control = Control()
    latest = None
    first = time.monotonic()
    manual = False
    anchor = None
    changed = False
    last_range = None
    announced = False

    def wait():
        if control.last is None:
            return 5
        deadline = control.since + RESPONSE
        return max(0, deadline-time.monotonic())

    for event in read_events(p,wait):
        now = time.monotonic()
        if not power():
            return "off"
        actual = current()
        if actual != expected:
            if check:
                return "manual"
            print(f"External change {expected} -> {actual}. Holding in this light.",flush=True)
            manual = True
            anchor = last_range
            latest = None
            expected = actual
            control = Control()
            first = now
            continue
        if not 35 <= expected <= 3515:
            continue
        if event is not None:
            latest = event
        if latest is None:
            if now-first>9:
                if manual:
                    # Do not lose the override while waiting for a baseline.
                    continue
                if changed:
                    return "refresh",expected
                raise RuntimeError("No fresh ambient light reading")
            continue
        if check:
            return "ready"
        last_range = bounds(latest,expected)
        if not announced:
            print(f"Sensor only. Inner {expected}, raw {latest:.1f} lux, "
                  f"ambient estimate {last_range[0]:.1f} to {last_range[1]:.1f} lux",flush=True)
            announced = True
        if manual:
            low,high = last_range
            if anchor is None:
                anchor = low,high
                continue
            # Keep the slider until the light clearly leaves the original range.
            if not (low>1.5*anchor[1]+15 or high*1.5+15<anchor[0]):
                control = Control()
                continue
        target = control.target(now,expected,latest)
        if target is None:
            continue
        if not power():
            return "off"
        if current()!=expected:
            control = Control()
            # Let the next iteration record the new slider position.
            continue
        setlevel(target)
        print(f"Inner {expected} -> {target} at {latest:.1f} raw lux",flush=True)
        expected = target
        changed = True
        manual = False
        control = Control()
        latest = None
        first = time.monotonic()
    return "ended"


def session(check=False):
    if not power():
        return "off"
    expected = current()
    if not 35<=expected<=3515:
        return "off"
    while power():
        p = sensor()
        try:
            result = listen(p,expected,check)
        finally:
            stop(p)
        if not isinstance(result,tuple):
            return result
        expected = result[1]
        if current()!=expected:
            return "manual"
    return "off"


def daemon():
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
    while True:
        try:
            result = session()
            if result=="manual":
                print("External brightness change. Holding until inner panel turns off.",flush=True)
                while power():
                    time.sleep(5)
            time.sleep(5)
        except (OSError, RuntimeError, ValueError, KeyError, sp.TimeoutExpired) as e:
            print("Paused:",e,flush=True)
            time.sleep(15)


def system(*args):
    return call("systemctl","--user",*args,timeout=25)


def toggle():
    enabled = sp.run(["systemctl","--user","is-enabled","--quiet",UNIT]).returncode==0
    system("disable" if enabled else "enable","--now",UNIT)
    print("Automatic brightness off" if enabled else "Automatic brightness on",flush=True)
    if sys.stdout.isatty():
        time.sleep(2)


ORIGINAL = "f249ae513468edff694d42fdd2625bda1ede9c8230d65d0dc4c72162290c7566"
SWITCH_FIX = "2d069f78a8085b806c98c1134f67c3ec26bd6aa78029cb82fa25ec4e5525feef"
SENSOR_ONLY = "a5a25528b83616719241b2ec5fc7163a1f4182e095c93dede1781f718cc189f5"
ROOM = "90fe480a4f6a86a2cdf6ee6854cec1af997fb5bc7a9592a24b66feb1915a2bf0"
BACKUP = ROOT / "before-log-curve.py"


def replace_script(data):
    with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as f:
        f.write(data)
    os.replace(f.name,RUN)


def update(undo=False):
    old = RUN.read_bytes()
    new = (BACKUP if undo else Path(__file__)).read_bytes()
    if hashlib.sha256(new if undo else old).hexdigest() not in (ORIGINAL,SWITCH_FIX,SENSOR_ONLY,ROOM):
        raise RuntimeError("Expected #169, #172 or an earlier #244. Nothing changed")
    if undo and old!=Path(__file__).read_bytes():
        raise RuntimeError("Use the installed copy for rollback")
    compile(new,str(RUN),"exec")
    if not undo:
        with BACKUP.open("xb") as f:
            f.write(old)
    try:
        replace_script(new)
        system("try-restart",UNIT)
    except BaseException:
        replace_script(old)
        if not undo:
            BACKUP.unlink()
        raise
    if undo:
        BACKUP.unlink()
    print("Original controller restored" if undo else "Brightness controller updated")


def remove():
    if ROOT != Path(__file__).resolve().parent or not RUN.exists():
        raise RuntimeError("Use the installed copy to remove automatic brightness")
    if SERVICE.exists():
        system("disable","--now",UNIT)
    for f in (SERVICE,PROBE,SWITCH):
        f.unlink(missing_ok=True)
    system("daemon-reload")
    call("kbuildsycoca6",timeout=30)
    for f in (ROOT/"probe.c",ROOT/"probe",ROOT/"before-switch-fix.py",ROOT/"before-sensor-only.py",ROOT/"before-room-curve.py",BACKUP,RUN):
        f.unlink(missing_ok=True)
    ROOT.rmdir()
    print("Removed automatic brightness. Manual brightness stays at its current level.")


def create(path, content):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x") as f:
        f.write(content)


def install():
    if (os.getenv("XDG_CONFIG_HOME") not in (None,"",str(HOME/".config")) or
            os.getenv("XDG_DATA_HOME") not in (None,"",str(HOME/".local/share"))):
        raise RuntimeError("Custom XDG directories are unsupported")
    if not os.geteuid() or os.getenv("XDG_SESSION_TYPE")!="wayland" or not re.fullmatch(r"/[\w./-]+",str(HOME)):
        raise RuntimeError("Run in the user's Plasma Wayland session")
    for cmd in ("busctl","kbuildsycoca6","stdbuf","systemctl",SSC/"ssccli"):
        if not shutil.which(cmd):
            raise RuntimeError(str(cmd)+" unavailable")
    if any(os.path.lexists(path) for path in (ROOT,SERVICE,PROBE,SWITCH)):
        raise RuntimeError("Existing installation or name conflict. Nothing changed")
    if int((BACK/"max_brightness").read_text())!=3515 or not power():
        raise RuntimeError("Open the inner panel and keep it awake")
    system("is-active","graphical-session.target")
    ROOT.mkdir(mode=0o700,parents=True)
    created = []
    def add(path, data):
        create(path, data)
        created.append(path)
    try:
        add(RUN,Path(__file__).read_text())
        add(SWITCH,f"""[Desktop Entry]
Type=Application
Name=Toggle automatic brightness
Icon=display-brightness
Exec=/usr/bin/python3 {RUN} toggle
Terminal=true
""")
        call("kbuildsycoca6",timeout=30)
        time.sleep(3)
        if session(True)!="ready":
            raise RuntimeError("Sensor or panel changed during the check")
        add(SERVICE,f"""[Unit]
Description=Oneli inner screen automatic brightness
PartOf=graphical-session.target
After=graphical-session-pre.target
[Service]
ExecStart=/usr/bin/python3 {RUN} run
Restart=on-failure
RestartSec=30
[Install]
WantedBy=graphical-session.target
""")
        system("daemon-reload")
        system("enable","--now",UNIT)
        system("is-active",UNIT)
    except BaseException:
        if SERVICE in created:
            system("disable","--now",UNIT)
        for path in reversed(created):
            path.unlink(missing_ok=True)
        (ROOT/"probe").unlink(missing_ok=True)
        ROOT.rmdir()
        system("daemon-reload")
        call("kbuildsycoca6",timeout=30)
        raise
    print("Automatic brightness on. Use Toggle automatic brightness in the application menu.")


if __name__=="__main__":
    try:
        if len(sys.argv)!=2 or sys.argv[1] not in ("install","toggle","run","remove","update","rollback"):
            raise RuntimeError("Choose install, update, rollback, toggle, run or remove")
        {"update":update,"rollback":lambda: update(True),"install":install,"toggle":toggle,"run":daemon,"remove":remove}[sys.argv[1]]()
    except (Exception,KeyboardInterrupt) as error:
        sys.exit("Stopped: "+(str(error) or "cancelled"))
