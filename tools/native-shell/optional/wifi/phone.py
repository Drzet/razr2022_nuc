# SPDX-License-Identifier: GPL-2.0-only
"""On the phone, as root, from standard input (wifi-test). Pings the router in five rounds and looks what the delay goes with:
scans, the sleep of the PCIe link, the sleep of the CPU, the beacon of the router (packets held for a sleeping station).
With "join": the answer of the first run was the beacon. What ends that? Power saving off, on and off again, a new joining
with power saving off from the start, a new joining without Wi-Fi 6. Stops at the first that helps.
With "wifi6": only that last question, with, without and with Wi-Fi 6 again.
With "setting": NetworkManager keeps power saving off from before the joining. Does that end it? Then it stays."""
import glob, json, os, re, shutil, signal, statistics, struct, subprocess, sys, threading, time
R, QUICK = os.environ.get("R", ""), float(os.environ.get("QUICK", "1"))
LATE = 50           # ms. More than that on an idle link is a delay
# Never more than 20 pings a second: this router answers about 30, cat5 loses 42 % of 50 a second just the same (26 December)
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
    for name, change, gap, count in (("as it is", None, 0.2, n), ("CPU awake", cpu_awake, 0.2, n), ("PCIe awake", lambda: pcie_awake(dev), 0.2, n), ("as it is, again", None, 0.2, n), ("20 a second", None, 0.05, int(200 * QUICK))):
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
    if rest >= 0.15 and quiet.get("20 a second", 1) < rest / 3:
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


def joined_for(dev):
    m = re.search(r"connected time:\s*(\d+)", out("iw", "dev", dev, "station", "dump"))
    return int(m[1]) if m else None


def wifi6(dev, on):
    """Joins the same Wi-Fi anew with or without Wi-Fi 6. Debian's wpa_supplicant has no disable_he, but disable_vht, and the
    kernel leaves out Wi-Fi 6 with it (net/mac80211/mlme.c, ASSOC_REQ_DISABLE_VHT). It keeps the password,
    and the setting is gone with the next joining by NetworkManager. True, or what went wrong"""
    c = lambda *a: out("wpa_cli", "-p", "/run/wpa_supplicant", "-i", dev, *a).strip()
    n = field(c("status"), "id=") if shutil.which("wpa_cli") else "?"
    if not n.isdigit() or c("set_network", n, "disable_vht", "0" if on else "1") != "OK":
        return "left out: wpa_supplicant does not take the setting"
    if not on:
        def back():
            if wifi6(dev, True) is not True:
                raise OSError("please switch Wi-Fi off and on by hand")
        Undo.todo.append(("Wi-Fi 6", back))
    t = time.time()
    if c("reassociate") != "OK":
        return "left out: no new joining"
    for _ in range(60):
        time.sleep(0.5 * QUICK)
        n = joined_for(dev)
        if n is not None and n <= time.time() - t + 1 and connected(dev, 0.5):
            return True
    return "left out: the phone did not join again"


def measure(dev, g, beat, name):
    """One line of the table. (share of late answers, share lost, was it Wi-Fi 6, the answers), or None"""
    a, lost, sent = ping(dev, g, int(75 * QUICK), 0.2)
    ms = [(y - x) * 1000 for x, y in a]
    if not ms:
        print(f"{name:<34}{'all':>6}")
        return None
    late = [p for p, m in zip(a, ms) if m > LATE]
    lock = beacon_lock(late, beat)
    sta = out("iw", "dev", dev, "station", "dump")
    he = "HE-MCS" in field(sta, "tx bitrate") + field(sta, "rx bitrate")
    print(f"{name:<34}{lost * 100 / sent:>5.0f}%{statistics.median(ms):>9.0f}{len(late) / len(ms):>11.0%}{'-' if lock is None else f'{lock:.0%}':>11}{' HE' if he else ''}")
    return len(late) / len(ms), lost / sent, he, a


def well(m):
    return m[0] < 0.2 and m[1] < 0.1      # cat5 at the same place: 3 of 24 late, 1 of 25 lost


HEAD = f"\n{'':<34}{'lost':>6}{'median':>9}{f'over {LATE} ms':>12}{'at beacon':>11}"


def only_wifi6():
    for x in ("iw", "ping", "ip", "wpa_cli"):
        shutil.which(x) or stop(f"{x} is not installed on the phone")
    dev = next((m for m in re.findall(r"Interface (\S+)", out("iw", "dev")) if "Connected" in out("iw", "dev", m, "link")), None) or stop("the phone is not joined to a Wi-Fi. Join it, then repeat")
    gw = connected(dev, 2) or stop("no router on this Wi-Fi")
    beat = float(re.sub(r"\D", "", field(out("iw", "dev", dev, "station", "dump"), "beacon interval")) or 100) * 1.024e-3
    before = field(out("iw", "dev", dev, "get", "power_save"), "Power save")
    print(f"kernel {os.uname().release}. Router offers agreed sleeping times (TWT): {offers_twt(dev)}. Power saving was {before}, off for this test")
    if before != "off":
        Undo.todo.append(("power saving", lambda: subprocess.run(["iw", "dev", dev, "set", "power_save", before], check=True)))
        subprocess.run(["iw", "dev", dev, "set", "power_save", "off"], check=True)
        time.sleep(2 * QUICK)
    print(HEAD)
    first = measure(dev, gw, beat, "with Wi-Fi 6")
    r = wifi6(dev, False)
    if r is not True:
        print(f"{'without Wi-Fi 6':<34}  {r}\n\nRESULT: not tested, nothing follows")
        return
    without = measure(dev, gw, beat, "without Wi-Fi 6")
    print("  its channel: " + field(out("iw", "dev", dev, "info"), "channel"))
    r = wifi6(dev, True)
    again = None
    if r is True:
        Undo.todo[:] = [x for x in Undo.todo if x[0] != "Wi-Fi 6"]
        again = measure(dev, gw, beat, "with Wi-Fi 6 again")
    if not (first and without and again):
        print("\nRESULT: a round is missing, nothing follows")
        return
    a, step = again[3], 3 * QUICK
    print("  its median for every 3 s since joining, in ms: " + " ".join(f"{statistics.median(v):.0f}" if v else "-" for v in ([(y - x) * 1000 for x, y in a if k * step <= x - a[0][0] < (k + 1) * step] for k in range(5))))
    print()
    if without[2] or not first[2] or not again[2]:
        print("RESULT: Wi-Fi 6 was not off in the middle and on in the other two, nothing follows")
    elif well(first) or well(again):
        print("RESULT: the fault was not there all the time with Wi-Fi 6, nothing follows. Repeat where it is slow")
    elif well(without):
        print("RESULT: it goes away without Wi-Fi 6. Left: its agreed sleeping times, Wi-Fi 6 itself, or the wide channel, which goes with it")
    elif without[0] < min(first[0], again[0]) / 2:
        print("RESULT: much better without Wi-Fi 6, but not gone. More than one cause")
    else:
        print("RESULT: the same without Wi-Fi 6. So not its sleeping times and not the wide channel. Next is the newer firmware")


CONF = R + "/etc/NetworkManager/conf.d/oneli-wifi.conf"


def setting():
    for x in ("iw", "ping", "ip", "nmcli"):
        shutil.which(x) or stop(f"{x} is not installed on the phone")
    if os.path.exists(CONF):
        stop("the setting is on the phone already. Nothing was changed")
    dev = next((m for m in re.findall(r"Interface (\S+)", out("iw", "dev")) if "Connected" in out("iw", "dev", m, "link")), None) or stop("the phone is not joined to a Wi-Fi. Join it, then repeat")
    gw = connected(dev, 2) or stop("no router on this Wi-Fi")
    uuid = out("nmcli", "-g", "GENERAL.CON-UUID", "device", "show", dev).strip() or stop("NetworkManager does not lead this Wi-Fi. Nothing was changed")
    beat = float(re.sub(r"\D", "", field(out("iw", "dev", dev, "station", "dump"), "beacon interval")) or 100) * 1.024e-3
    state = lambda: field(out("iw", "dev", dev, "get", "power_save"), "Power save")
    was = state()
    print(f"kernel {os.uname().release}. Power saving is {was}\n{HEAD}")
    before = measure(dev, gw, beat, "as it is")
    load = lambda: subprocess.run(["nmcli", "general", "reload", "conf"], check=True, capture_output=True)

    def back():
        os.remove(CONF)
        load()
        if was != "off":
            subprocess.run(["iw", "dev", dev, "set", "power_save", was], check=True)
    Undo.todo.append(("the setting", back))
    os.makedirs(os.path.dirname(CONF), exist_ok=True)
    with open(CONF, "w") as f:
        f.write("# Power saving of Wi-Fi off from before the joining: answers waited for the router's beacon\n[connection]\nwifi.powersave = 2\n")
    load()
    t = time.time()
    if subprocess.run(["nmcli", "-w", "45", "connection", "up", "uuid", uuid, "ifname", dev], capture_output=True).returncode:
        print(">>> The phone does not join by itself. Please switch Wi-Fi off and on and join the same Wi-Fi by hand now. Waiting two minutes.")
    g = None
    for _ in range(240):
        n = joined_for(dev)
        if n is not None and n <= time.time() - t + 1:
            g = connected(dev, 0.5)
            if g:
                break
        time.sleep(0.5 * QUICK)
    if g is None:
        print("\nRESULT: not joined again, not tested. The setting is taken away. Please join by hand")
        return
    if state() != "off":
        print("\nRESULT: joined, but power saving is on all the same. The setting does not work here and is taken away")
        return
    time.sleep(5 * QUICK)                       # the first seconds after joining are slow in any case
    after = [measure(dev, g, beat, f"with the setting, {k * 15} s later") for k in range(4)]
    if not before or not all(after):
        print("\nRESULT: a round is missing, nothing follows. The setting is taken away")
        return
    late, lost = sum(m[0] for m in after) / 4, sum(m[1] for m in after) / 4
    print(f"\nover {LATE} ms: before {before[0]:.0%}, with the setting {late:.0%}. Lost: {before[1]:.0%}, {lost:.0%}")
    if well(before):
        print("RESULT: it was not slow to begin with, nothing follows. The setting is taken away")
        return
    if well((late, lost)):
        print("RESULT: the setting repairs it. It stays, also after a restart")
    elif late < before[0] / 2 and lost < 0.1:
        print("RESULT: much better, but not gone. The setting stays, also after a restart")
    else:
        print("RESULT: the setting does not repair it. It is taken away")
        return
    Undo.todo[:] = [x for x in Undo.todo if x[0] != "the setting"]
    print(f"To take it away: delete {CONF[len(R):]} and join again")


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

    def without_he():
        r = wifi6(dev, False)
        return gw if r is True else r

    def off():
        power("off")
        return gw
    print(HEAD)
    good, left = None, ""
    for name, change in (("off, as in the first run", off), ("on and off again", twice), ("joined anew, off from the start", new_joining), ("joined anew, without Wi-Fi 6", without_he)):
        g = change()
        if g is None:
            print(f"{name:<34}  the phone is not joined")
            break
        if g.startswith("left out"):
            print(f"{name:<34}  {g}")
            left = name
            continue
        time.sleep(3 * QUICK)
        if field(out("iw", "dev", dev, "get", "power_save"), "Power save") != "off":
            print(f"{name:<34}  power saving is on again, somebody else sets it. Nothing follows from this line")
            continue
        m = measure(dev, g, beat, name)
        if m and well(m):
            good = name
            break
    print()
    if good is None and left:
        print(f"RESULT: nothing helps of what was tried. Not tried, so still open: {left}")
    elif good is None:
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
    {"join": join, "wifi6": only_wifi6, "setting": setting}.get(" ".join(sys.argv[1:]), main)()
finally:
    Undo.down_to(0)
