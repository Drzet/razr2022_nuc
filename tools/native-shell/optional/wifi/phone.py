# SPDX-License-Identifier: GPL-2.0-only
"""On the phone, as root, from standard input (wifi-test). Pings the router in five rounds and looks what the delay goes with:
scans, the sleep of the PCIe link, the sleep of the CPU, the beacon of the router (packets held for a sleeping station).
With "join": the answer of the first run was the beacon. What ends that? Power saving off, on and off again, a new joining
with power saving off from the start, a new joining without Wi-Fi 6. Stops at the first that helps."""
import glob, json, os, re, shutil, signal, statistics, struct, subprocess, sys, threading, time
R, QUICK = os.environ.get("R", ""), float(os.environ.get("QUICK", "1"))
LATE = 50           # ms. More than that on an idle link is a delay
os.environ.update(LC_ALL="C", PATH=os.environ.get("PATH", "") + ":/usr/sbin:/sbin")


def out(*a):
    return subprocess.run(a, capture_output=True, text=True).stdout


def say(m):
    """Also when nobody listens any more: a pulled cable must not end the putting back"""
    try:
        print(m, flush=True)
    except OSError:
        pass


def rd(p):
    try:
        return open(p).read().strip()
    except OSError:
        return None


def stop(m):
    print("STOP: " + m)
    sys.exit(1)


class Undo:
    """What was changed, put back in reverse order, whatever ends the run"""
    todo = []

    @classmethod
    def down_to(cls, n):
        while len(cls.todo) > n:
            what, f = cls.todo.pop()
            try:
                f()
            except Exception as e:
                say(f"NOTE: {what} was not put back ({e}). A restart does it")


def link_files(dev):
    return sorted(p for p in glob.glob(f"{R}/sys/class/net/{dev}/device/link/l1*"))


def pcie_awake(dev):
    before = {p: rd(p) for p in link_files(dev)}
    if not any(v == "1" for v in before.values()):
        return None
    def back():
        for p, v in before.items():             # the substates first, l1_aspm is the last by name
            open(p, "w").write(v)
        if {p: rd(p) for p in before} != before:
            raise OSError("reads back otherwise")
    Undo.todo.append(("the sleep of the PCIe link", back))
    open(f"{R}/sys/class/net/{dev}/device/link/l1_aspm", "w").write("0")
    return all(rd(p) == "0" for p in before)


def cpu_awake():
    f = open(R + "/dev/cpu_dma_latency", "wb", buffering=0)
    Undo.todo.append(("the sleep of the CPU", f.close))
    f.write(struct.pack("i", 0))                # holds as long as the file is open
    return True


class Scans(threading.Thread):
    """When was the radio on other channels? From iw's own event stream"""
    def __init__(self):
        super().__init__(daemon=True)
        self.spans, self.open = [], None
        self.p = subprocess.Popen(["stdbuf", "-oL", "iw", "event", "-t"], stdout=subprocess.PIPE, text=True)

    def run(self):
        for l in self.p.stdout:
            m = re.match(r"\s*(\d+\.\d+):.*scan (started|finished|aborted)", l)
            if m and m[2] == "started":
                self.open = float(m[1])
            elif m:
                self.spans.append((self.open or 0, float(m[1])))
                self.open = None

    def during(self, a, b):
        """Seconds of a..b with a scan"""
        s = self.spans + ([(self.open, 1e12)] if self.open else [])
        return sum(max(0, min(b, y) - max(a, x)) for x, y in s)


def irqs():
    n = {}
    for l in (rd(R + "/proc/interrupts") or "").splitlines()[1:]:
        if re.search(r"DP_EXT_IRQ|\bce\d+$|\bmhi$|\bbhi$|ath11k", l):
            for i, x in enumerate(re.match(r"\s*\S+:((?:\s+\d+)*)", l)[1].split()):
                n[i] = n.get(i, 0) + int(x)
    return n


def ping(dev, gw, count, gap):
    """[(sent, arrived)], in seconds, and how many were lost"""
    t = out("ping", "-D", "-n", "-I", dev, "-i", str(gap), "-c", str(count), "-W", "2", gw)
    r = [(float(a) - float(ms) / 1000, float(a)) for a, ms in re.findall(r"^\[(\d+\.\d+)\].*icmp_seq=\d+ .*time=([\d.]+) ms", t, re.M)]
    m = re.search(r"(\d+) packets transmitted, (\d+) received", t)
    return r, (int(m[1]) - int(m[2]) if m else count), (int(m[1]) if m else count)


def beacon_lock(late, beat):
    """Share of the late answers in the densest 15 % of a beacon interval. By chance about 0.15 to 0.3, held for the beacon: near 1"""
    if len(late) < 12:
        return None
    p = sorted(a % beat / beat for _, a in late)
    q = p + [x + 1 for x in p]
    return max(sum(x <= y < x + 0.15 for y in q) for x in p) / len(p)


def field(text, name):
    m = re.search(r"^\s*" + name + r":?\s*(.+)$", text, re.M | re.I)
    return m[1].strip() if m else "?"


def main():
    for x in ("iw", "ping", "ip"):
        shutil.which(x) or stop(f"{x} is not installed on the phone")
    dev = next((m for m in re.findall(r"Interface (\S+)", out("iw", "dev")) if "Connected" in out("iw", "dev", m, "link")), None) or stop("the phone is not joined to a Wi-Fi. Join it, then repeat")
    gw = next((r["gateway"] for r in json.loads(out("ip", "-j", "route", "show", "default", "dev", dev) or "[]") if "gateway" in r), None) or stop("no router on this Wi-Fi")
    info, sta = out("iw", "dev", dev, "info"), out("iw", "dev", dev, "station", "dump")
    beat = float(re.sub(r"\D", "", field(sta, "beacon interval")) or 100) * 1.024e-3
    print(f"kernel {os.uname().release}, {field(info, 'channel')}")
    print(f"beacon {field(sta, 'beacon interval')}, DTIM {field(sta, 'DTIM period')}, signal {field(sta, 'signal')} average {field(sta, 'signal avg')}")
    print(f"sends {field(sta, 'tx bitrate')}\nreceives {field(sta, 'rx bitrate')}")
    bt = out("bluetoothctl", "show") if shutil.which("bluetoothctl") else ""
    print(f"Bluetooth: on {field(bt, 'Powered')}, searching {field(bt, 'Discovering')}, connected {out('bluetoothctl', 'devices', 'Connected').count('Device ') if bt else '?'}")
    ps = field(out("iw", "dev", dev, "get", "power_save"), "Power save")
    if ps != "off":
        Undo.todo.append(("power saving", lambda: subprocess.run(["iw", "dev", dev, "set", "power_save", "on"], check=True)))
        subprocess.run(["iw", "dev", dev, "set", "power_save", "off"], check=True)
        time.sleep(2 * QUICK)
    print(f"power saving was {ps}, off for this test. Sleep of the PCIe link: " + " ".join(f"{os.path.basename(p)}={rd(p)}" for p in link_files(dev)))
    scans = Scans()
    scans.start()
    Undo.todo.append(("iw event", scans.p.kill))
    n, res, quiet, inside, outside = int(125 * QUICK), {}, {}, [], []
    print(f"\n{'round':<20}{'lost':>6}{'median':>9}{'average':>9}{'longest':>9}{f'over {LATE} ms':>12}{'scanning':>10}{'at beacon':>11}")
    for name, change, gap, count in (("as it is", None, 0.2, n), ("CPU awake", cpu_awake, 0.2, n), ("PCIe awake", lambda: pcie_awake(dev), 0.2, n), ("as it is, again", None, 0.2, n), ("50 a second", None, 0.02, int(500 * QUICK))):
        mark = len(Undo.todo)
        ok = change() if change else True
        if not ok:
            print(f"{name:<20}  left out: " + ("it does not sleep anyway" if ok is None else "the change was not taken"))
        else:
            time.sleep(QUICK)
            t0, q0 = time.time(), irqs()
            a, lost, sent = ping(dev, gw, count, gap)
            t1 = time.time()
            time.sleep(0.3 * QUICK)
            ms = [(y - x) * 1000 for x, y in a]
            late = [p for p, m in zip(a, ms) if m > LATE]
            scan, lock = scans.during(t0, t1) / (t1 - t0), beacon_lock(late, beat)
            still = []
            for p, m in zip(a, ms):
                (inside if scans.during(p[0], p[1]) > 0 else still).append(m)
            outside += still
            if len(still) >= 20 * QUICK:
                quiet[name] = sum(m > LATE for m in still) / len(still)
            q = {c: x - q0.get(c, 0) for c, x in irqs().items() if x - q0.get(c, 0)}
            if not ms:
                print(f"{name:<20}{'all':>6}")
            else:
                res[name] = len(late) / len(ms)
                print(f"{name:<20}{lost * 100 / sent:>5.0f}%{statistics.median(ms):>9.0f}{statistics.mean(ms):>9.0f}{max(ms):>9.0f}{res[name]:>11.0%}{scan:>10.0%}{'-' if lock is None else f'{lock:.0%}':>11}   interrupts " + " ".join(f"cpu{c}:{x}" for c, x in sorted(q.items())))
                if name.startswith("as it is"):
                    main.lock = max(getattr(main, "lock", 0), lock or 0)
        Undo.down_to(mark)
    end = out("iw", "dev", dev, "station", "dump")
    print("not acknowledged by the router in this time: " + str(int(re.sub(r"\D", "", field(end, "tx failed")) or 0) - int(re.sub(r"\D", "", field(sta, "tx failed")) or 0)) + f", beacons lost {field(end, 'beacon loss')}. Sends now {field(end, 'tx bitrate')}")
    judge(res, quiet, inside, outside)
    sensor()


def judge(res, quiet, inside, outside):
    """res: share of late answers in each round. quiet: the same without those during a scan. Only that compares the rounds,
    or a round that happened to have no scan would get the credit"""
    print()
    a, b = res.get("as it is"), res.get("as it is, again")
    if a is None or b is None:
        print("RESULT: no answers from the router, nothing follows")
        return
    base = min(a, b)
    if base < 0.15:
        print(f"RESULT: the delay was not there this time ({a:.0%} and {b:.0%} over {LATE} ms). Nothing follows. Repeat where it is slow")
        return
    same = [quiet[n] for n in ("as it is", "as it is, again") if n in quiet]
    rest = min(same) if same else 0         # what is late without any scan
    hits = [w for n, w in (("CPU awake", "the sleep of the CPU"), ("PCIe awake", "the sleep of the PCIe link")) if rest >= 0.15 and quiet.get(n, 1) < rest / 3]
    f = lambda m: sum(x > LATE for x in m) / len(m) if m else 0
    if len(inside) >= 20 and len(outside) >= 20 and f(inside) - f(outside) >= 0.3:       # not a ratio: a second cause is late outside too
        hits.append("scans for other networks")
    elif len(inside) > 4 * len(outside):
        print("NOTE: the radio was scanning nearly all the time, so there is no quiet stretch to compare with. That by itself is wrong")
        hits.append("scans for other networks")
    if getattr(main, "lock", 0) >= 0.6:
        hits.append("the router holds the answers for the beacon, as if the phone slept")
    if rest >= 0.15 and quiet.get("50 a second", 1) < rest / 3:
        hits.append("it goes away with steady traffic, so something falls asleep in between")
    print(f"over {LATE} ms while scanning {f(inside):.0%} of {len(inside)}, otherwise {f(outside):.0%} of {len(outside)}")
    if not same:
        print("NOTE: too few pings without a scan, so nothing can be said about CPU, PCIe link and steady traffic")
    print("RESULT: the delay goes with: " + "; ".join(hits) if hits else "RESULT: none of these. Left: Wi-Fi 6 mode or firmware, the radio itself, the router")


def connected(dev, wait):
    """The router's address once the phone is joined and has one"""
    for _ in range(int(wait / 0.5)):
        if "Connected" in out("iw", "dev", dev, "link"):
            gw = next((r["gateway"] for r in json.loads(out("ip", "-j", "route", "show", "default", "dev", dev) or "[]") if "gateway" in r), None)
            if gw:
                return gw
        time.sleep(0.5 * QUICK)
    return None


def offers_twt(dev):
    """Agreed sleeping times of Wi-Fi 6. From what the phone last heard of its router, no new scan"""
    b = next((b for b in re.split(r"(?m)^BSS ", out("iw", "dev", dev, "scan", "dump")) if "-- associated" in b.split("\n")[0]), "")
    return "not known" if "HE MAC Capabilities" not in b else "yes" if "TWT Responder" in b else "no"


def join():
    for x in ("iw", "ping", "ip", "nmcli"):
        shutil.which(x) or stop(f"{x} is not installed on the phone")
    dev = next((m for m in re.findall(r"Interface (\S+)", out("iw", "dev")) if "Connected" in out("iw", "dev", m, "link")), None) or stop("the phone is not joined to a Wi-Fi. Join it, then repeat")
    gw = connected(dev, 2) or stop("no router on this Wi-Fi")
    uuid = out("nmcli", "-g", "GENERAL.CON-UUID", "device", "show", dev).strip() or stop("NetworkManager does not lead this Wi-Fi. Nothing was changed")
    beat = float(re.sub(r"\D", "", field(out("iw", "dev", dev, "station", "dump"), "beacon interval")) or 100) * 1.024e-3
    before = field(out("iw", "dev", dev, "get", "power_save"), "Power save")
    power = lambda v: subprocess.run(["iw", "dev", dev, "set", "power_save", v], check=True)
    print(f"kernel {os.uname().release}. Router offers agreed sleeping times (TWT): {offers_twt(dev)}. Power saving was {before}")
    Undo.todo.append(("power saving", lambda: power(before)))

    def new_joining():
        if subprocess.run(["nmcli", "-w", "45", "connection", "up", "uuid", uuid, "ifname", dev], capture_output=True).returncode:
            print(">>> The phone does not join by itself. Please join the same Wi-Fi by hand now. Waiting two minutes.")
        return connected(dev, 120)

    def twice():
        power("on")
        time.sleep(2 * QUICK)
        power("off")
        return gw

    def with_he():
        if new_joining() is None:
            raise OSError("the phone is not joined, please join it by hand")

    def without_he():
        c = lambda *a: out("wpa_cli", "-p", "/run/wpa_supplicant", "-i", dev, *a).strip()
        n = field(c("status"), "id=") if shutil.which("wpa_cli") else "?"
        if not n.isdigit() or c("set_network", n, "disable_he", "1") != "OK":
            return "left out: wpa_supplicant does not take the setting"
        Undo.todo.append(("Wi-Fi 6", with_he))
        c("reassociate")
        time.sleep(3 * QUICK)
        return connected(dev, 30)

    def off():
        power("off")
        return gw
    print(f"\n{'':<34}{'lost':>6}{'median':>9}{f'over {LATE} ms':>12}{'at beacon':>11}{'lost at 50 a second':>22}")
    good = None
    for name, change in (("off, as in the first run", off), ("on and off again", twice), ("joined anew, off from the start", new_joining), ("joined anew, without Wi-Fi 6", without_he)):
        g = change()
        if g is None:
            print(f"{name:<34}  the phone is not joined")
            break
        if g.startswith("left out"):
            print(f"{name:<34}  {g}")
            continue
        time.sleep(3 * QUICK)
        if field(out("iw", "dev", dev, "get", "power_save"), "Power save") != "off":
            print(f"{name:<34}  power saving is on again, somebody else sets it. Nothing follows from this line")
            continue
        a, lost, sent = ping(dev, g, int(75 * QUICK), 0.2)
        _, lost2, sent2 = ping(dev, g, int(250 * QUICK), 0.02)
        ms = [(y - x) * 1000 for x, y in a]
        if not ms:
            print(f"{name:<34}{'all':>6}")
            continue
        late = [p for p, m in zip(a, ms) if m > LATE]
        lock = beacon_lock(late, beat)
        he = " HE" if "HE-MCS" in field(out("iw", "dev", dev, "station", "dump"), "tx bitrate") else ""
        print(f"{name:<34}{lost * 100 / sent:>5.0f}%{statistics.median(ms):>9.0f}{len(late) / len(ms):>11.0%}{'-' if lock is None else f'{lock:.0%}':>11}{lost2 * 100 / sent2:>21.0f}%{he}")
        if len(late) / len(ms) < 0.15 and lost2 / sent2 < 0.1:
            good = name
            break
    print()
    if good is None:
        print("RESULT: nothing of this helps. Next is the newer firmware")
    elif good.startswith("off,"):
        print("RESULT: this time there was no delay to begin with. Nothing follows")
    elif "without" in good:
        print("RESULT: it goes away without Wi-Fi 6. So it is Wi-Fi 6 itself, first of all its agreed sleeping times")
    else:
        print(f"RESULT: it goes away: {good}")
        Undo.todo[:] = [x for x in Undo.todo if x[0] != "power saving"]      # it helps, so it stays
        print("Power saving stays off until the next restart, so Wi-Fi should be quick now")


def sensor():
    """The other question: 'invalid ipcrouter packet'. How often, on which kernels, and what else happened in that second?"""
    print("\nipcrouter message, per start:")
    boots = re.findall(r"^\s*(-?\d+) [0-9a-f]{32} ", out("journalctl", "--list-boots", "--no-pager"), re.M)[-8:]
    for b in boots:
        k = [json.loads(l) for l in out("journalctl", "-b", b, "-k", "-o", "json", "--no-pager", "-g", r"ipcrouter packet|qrtr: Invalid|^Linux version|slpi is now up").splitlines() if l.startswith("{")]
        text = lambda e: e["MESSAGE"] if isinstance(e.get("MESSAGE"), str) else ""
        ver = next((text(e).split()[2] for e in k if text(e).startswith("Linux version")), "?")
        hit = [e for e in k if "ipcrouter packet" in text(e)]
        print(f"  {ver}: {len(hit)}, damaged packets {sum('qrtr: Invalid' in text(e) for e in k)}, sensor DSP started at " + (" ".join(f"{int(e['__MONOTONIC_TIMESTAMP']) / 1e6:.0f}" for e in k if "slpi is now up" in text(e)) or "?") + " s")
        for e in hit[:4]:
            t = int(e["__REALTIME_TIMESTAMP"]) / 1e6
            near = [json.loads(l) for l in out("journalctl", "-b", b, "-o", "json", "--no-pager", "--since", f"@{t - 3:.0f}", "--until", f"@{t + 3:.0f}").splitlines() if l.startswith("{")]
            print(f"    at {int(e['__MONOTONIC_TIMESTAMP']) / 1e6:.0f} s, beside it: " + (" ".join(sorted({str(x.get("SYSLOG_IDENTIFIER", "?")) for x in near} - {"kernel"})) or "nothing"))


for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
    signal.signal(s, lambda *_: sys.exit(130))
try:
    join() if sys.argv[1:] == ["join"] else main()
finally:
    Undo.down_to(0)
