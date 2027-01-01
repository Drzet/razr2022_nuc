#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Oneli #70. Run install in Konsole. The installed copy handles toggle and remove."""
import hashlib
import json
import tempfile
import math
import os
from pathlib import Path
import re
import select
import shutil
import signal
import subprocess as sp
import sys
import time

# Adapted from the owner's oneli-als-calibrate.py. No pixel data leaves this process.
CAPTURE = r'''#include <gio/gio.h>
#include <math.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#define BUS "org.kde.KWin.ScreenShot2"
static int stop(const char *msg) { fprintf(stderr,"Stopped: %s\n",msg); return 1; }
int main(int argc,char **argv) {
    if(argc!=4 || G_BYTE_ORDER!=G_LITTLE_ENDIAN) return stop("unexpected arguments or pixel order.");
    int x=atoi(argv[1]), y=atoi(argv[2]);
    GError *err=NULL;
    GDBusConnection *bus=g_bus_get_sync(G_BUS_TYPE_SESSION,NULL,&err);
    if(!bus) return stop(err->message);
    if(getchar()!=EOF){
        int fd[2];
        if(pipe(fd)) return stop("pipe failed.");
        GUnixFDList *list=g_unix_fd_list_new_from_array(&fd[1],1);
        GVariantBuilder opts;
        g_variant_builder_init(&opts,G_VARIANT_TYPE("a{sv}"));
        g_variant_builder_add(&opts,"{sv}","native-resolution",g_variant_new_boolean(TRUE));
        g_variant_builder_add(&opts,"{sv}","include-cursor",g_variant_new_boolean(FALSE));
        GVariant *answer=g_dbus_connection_call_with_unix_fd_list_sync(bus,BUS,
            "/org/kde/KWin/ScreenShot2",BUS,"CaptureArea",
            g_variant_new("(iiuua{sv}h)",x,y,32u,32u,&opts,0),
            G_VARIANT_TYPE("(a{sv})"),G_DBUS_CALL_FLAGS_NONE,2500,list,NULL,NULL,&err);
        g_object_unref(list);
        if(!answer) return stop(err->message);
        GVariant *m=g_variant_get_child_value(answer,0);
        guint32 w,h,stride,fmt;
        if(!g_variant_lookup(m,"width","u",&w)||!g_variant_lookup(m,"height","u",&h)||
           !g_variant_lookup(m,"stride","u",&stride)||!g_variant_lookup(m,"format","u",&fmt)||
           w!=64||h!=64||stride!=256||(fmt!=5&&fmt!=6))
            return stop(g_variant_print(m,TRUE));
        g_variant_unref(m);
        g_variant_unref(answer);
        unsigned char p[16384];
        alarm(3);
        for(size_t off=0;off<sizeof p;){
            ssize_t got=read(fd[0],p+off,sizeof p-off);
            if(got<=0) return stop("incomplete pixel data.");
            off+=got;
        }
        alarm(0);
        close(fd[0]);
        double table[256], light=0;
        for(int i=0;i<256;i++) table[i]=pow(i/255.,atof(argv[3]));
        for(size_t i=0;i<sizeof p;i+=4){
            if(p[i+3]!=255) return stop("transparent pixels in sample.");
            light+=104*table[p[i+2]]+529*table[p[i+1]]+1.8*table[p[i]];
        }
        printf("%.8f\n",light/(634.8*4096));
        fflush(stdout);
    }
    return 0;
}
'''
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
GREY = [(35,2.16),(176,2.65),(351,3.57),(879,12.01),(1758,43.97),(2636,86.72),(3515,142.42)]
# Initial comfort choices, in lux and backlight units. No automatic extremes.
CURVE = [(0,106),(5,176),(25,352),(125,703),(500,1230),(2000,2109),(10000,3164)]
LUX = re.compile(rb'([0-9]+(?:\.[0-9]+)?)\s*lux\b', re.I)


def interp(table, x):
    for (a,b),(c,d) in zip(table,table[1:]):
        if x <= c:
            return b + (d-b)*max(0,x-a)/(c-a)
    return table[-1][1]


def gamma(level):
    return math.log(interp(GREY,level)/interp(WHITE,level))/math.log(128/255)


def position(o):
    if not o["enabled"] or o["scale"] != 2:
        return None
    # [INFERRED] Rotation of the measured upright square into logical coordinates.
    offsets = {1:(182,132), 2:(132,326), 4:(326,1036), 8:(1036,182)}
    if sorted(o["size"].values()) != [1080,2400] or o["rotation"] not in offsets:
        return None
    x,y = offsets[o["rotation"]]
    return x+o["pos"]["x"], y+o["pos"]["y"]


def call(*cmd, timeout=6):
    p = sp.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(p.stderr.strip()[-300:] or str(cmd[0])+" failed")
    return p.stdout


def layout():
    s = call("kscreen-doctor","-j")
    outputs = json.loads(s[s.index("{"):])["outputs"]
    return next((position(o) for o in outputs if o["name"]=="DSI-1"), None)


def power():
    try:
        panel, = DRM.glob("card*-DSI-1")
        return ((panel/"dpms").read_text().strip()=="On" and
                (panel/"enabled").read_text().strip()=="enabled")
    except (OSError, ValueError):
        return False


def current():
    return int((BACK/"brightness").read_text())


def sample(xy, level):
    p = sp.run([ROOT/"probe", *map(str,xy), str(gamma(level))],
               input="\n", text=True, capture_output=True, timeout=5)
    if p.returncode:
        raise RuntimeError(p.stderr.strip() or "KWin sample failed")
    fraction = float(p.stdout)
    if not 0 <= fraction <= 1:
        raise ValueError("Invalid screen reading")
    return fraction * interp(WHITE,level)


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


def read_events(p):
    buf = b""
    while True:
        if not select.select([p.stdout],[],[],5)[0]:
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


class Control:
    def __init__(self):
        self.last = None
        self.since = 0
        self.filtered = None

    def target(self, now, level, raw, leak):
        lux = max(0,raw-leak)
        self.filtered = lux if self.filtered is None else .6*lux+.4*self.filtered
        gap = round(interp(CURVE,self.filtered))-level
        direction = 1 if gap>0 else -1
        # Allow for uncertainty in how much of the panel is white.
        if abs(gap) < max(35, .09*level) or (leak>100 and lux<.1*leak and gap>0):
            self.last = None
            return None
        if direction != self.last:
            self.last, self.since = direction,now
            return None
        if now-self.since < (2 if gap>0 else 5):
            return None
        return level+direction*min(abs(gap),max(70,round(level*.25)),350)


def listen(p, expected, check=False):
    control = Control()
    due = None
    previous = None
    verify = False
    latest = None
    first = time.monotonic()
    next_sample = 0
    pending = False
    for event in read_events(p):
        now = time.monotonic()
        if not power():
            return "off"
        if current()!=expected:
            return "manual"
        if event is not None and (not next_sample or now-first>=.4):
            latest = event
            pending = True
        if latest is None:
            if now-first>9 and next_sample:
                return "refresh",expected
            if now-first>9:
                raise RuntimeError("No fresh ambient light reading")
            continue
        if now<next_sample or (not pending and due is None):
            continue
        raw = latest
        xy = layout()
        if not xy or not power():
            return "off"
        leak = sample(xy,expected)
        if check:
            return "ready"
        next_sample = now+2
        # Sensor events and KWin frames have no shared timestamp. Never carry
        # a pending change or the filtered lux across a different screen sample.
        if previous is not None:
            old_xy, old_leak = previous
            if old_xy != xy or abs(old_leak-leak)>max(2,.05*old_leak):
                control = Control()
                previous = None
                due = None
                verify = True
                if not pending:
                    return "refresh",expected
        if previous is None:
            previous = xy,leak
        elif pending and verify:
            control = Control()
            verify = False
        elif verify:
            # A quiet confirmation would reuse the transition's raw reading.
            # Reopen once for a fresh pair before allowing a change.
            return "refresh",expected
        pending = False
        target = control.target(now,expected,raw,leak)
        due = leak if control.last is not None else None
        if target is None:
            continue
        if not power():
            return "off"
        if layout()!=xy:
            return "refresh",expected
        if current()!=expected:
            return "manual"
        if not power():
            return "off"
        setlevel(target)
        expected = target
        control = Control()
        previous = None
        verify = False
        latest = due = None
        first = time.monotonic()
        next_sample = first+2
        # A black square can give no new report even after a big backlight change.
        # A new subscription then obtains an independent initial reading.
    return "ended"


def session(check=False):
    if not power():
        return "off"
    expected = current()
    if not 35<=expected<=3515 or not layout():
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
BACKUP = ROOT / "before-switch-fix.py"


def replace_script(data):
    with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as f:
        f.write(data)
    os.replace(f.name,RUN)


def update(undo=False):
    old = RUN.read_bytes()
    new = (BACKUP if undo else Path(__file__)).read_bytes()
    if hashlib.sha256(new if undo else old).hexdigest()!=ORIGINAL:
        raise RuntimeError("Expected the original #169 installation. Nothing changed")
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
    for f in (ROOT/"probe.c",ROOT/"probe",BACKUP,RUN):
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
    for cmd in ("busctl","kscreen-doctor","kbuildsycoca6","gcc","pkg-config","stdbuf","systemctl",SSC/"ssccli"):
        if not shutil.which(cmd):
            raise RuntimeError(str(cmd)+" unavailable")
    if any(os.path.lexists(path) for path in (ROOT,SERVICE,PROBE,SWITCH)):
        raise RuntimeError("Existing installation or name conflict. Nothing changed")
    if int((BACK/"max_brightness").read_text())!=3515 or not power() or not layout():
        raise RuntimeError("Open the inner panel at 2x scale and keep it awake")
    system("is-active","graphical-session.target")
    ROOT.mkdir(mode=0o700,parents=True)
    created = []
    def add(path, data):
        create(path, data)
        created.append(path)
    try:
        add(RUN,Path(__file__).read_text())
        add(ROOT/"probe.c",CAPTURE)
        flags = call("pkg-config","--cflags","--libs","gio-2.0").split()
        call("gcc","-O2",ROOT/"probe.c","-o",ROOT/"probe",*flags,"-lm",timeout=65)
        add(PROBE,f"""[Desktop Entry]
Type=Application
Name=Oneli brightness sensor window
NoDisplay=true
Exec={ROOT}/probe
X-KDE-DBUS-Restricted-Interfaces=org.kde.KWin.ScreenShot2
""")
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
            raise RuntimeError("Sensor or screen changed during the check")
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
