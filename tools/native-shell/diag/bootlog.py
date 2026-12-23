#!/usr/bin/env python3
"""Read saved oneli boot logs offline and report them per boot ID.

  bootlog.py FILE...                      report every boot found
  bootlog.py --boot ID FILE...            only boots whose ID starts with ID
  bootlog.py --compare ID ID FILE...      milestones of two boots side by side
  bootlog.py --audio FILE...              only ADSP audio, Servreg and recovery lines

FILE is `journalctl -o json` output (one object per line, .gz allowed), a
ramdisk log (/var/log/oneli-ramdisk/kmsg.N) or a directory of these.

Two clocks are kept apart:
  source   when the kernel logged the line (_SOURCE_BOOTTIME_TIMESTAMP or
           _SOURCE_MONOTONIC_TIMESTAMP; the time field of /dev/kmsg)
  receipt  when journald stored it (__MONOTONIC_TIMESTAMP)
Lines the kernel logged before journald started arrive in one burst. They are
marked "replayed": their receipt time says nothing about when they happened.

A ramdisk log carries no boot ID. It is assigned to a boot only when its
(time, text) pairs match that boot's kernel lines; otherwise it stays separate.
A log that just stops never proves when or why the phone reset.
Addresses and identifiers are masked unless --no-redact is given.
"""
import argparse
import gzip
import json
import os
import re
import sys

EVENTS = [  # category, pattern; first match wins
    ("handoff", r"handing over to Debian|handoff|oneli-shell: (init started|rc\.local|signal|stopped|systemd unavailable)|systemd \d+[^ ]* running in system mode"),
    ("panic", r"Kernel panic|Internal error|Unable to handle|BUG:|Oops|external abort|SError|soft lockup|hard LOCKUP|rcu.*stall|hung_task|blocked for more than"),
    ("servreg", r"servreg|\bPDR:|pd-mapper|qcom_pd_mapper|protection.?domain"),
    ("recovery", r"fatal error|handling crash|recovering |remoteproc.*(crash|stopp|recover)|qcom_q6v5.*(watchdog|fatal)|watchdog (received|without message)|sysmon.*(shutdown|crash)"),
    ("watchdog", r"watchdog|gunyah|\bwdt\b"),
    ("audio", r"\bAPR/GPR\b|\bgprsvc|qcom[-_]apr|qcom-apm|qcom-prm|q6apm|q6prm|q6asm|q6afe|CMD timeout|GET_SPF|\bsnd_(soc|q6)|soundwire"),
    ("dsp", r"remoteproc"),
    ("clock", r"camcc|videocc|cam_cc|video_cc|sync_state|\bclk: |rcg didn't update|gcc-sm8450|rpmhpd|state_synced"),
    ("pcie", r"qcom-pcie|\bpcieport|\bpci 000|PCIe Gen|Phy link never|pwrctrl|1c00000\.pcie|ath11k|\bmhi\b"),
    ("bluetooth", r"\bBluetooth\b|\bhci\d|QCA |hci_uart|btqca|bluetooth ready|bluetooth: setup"),
    ("deferred", r"deferred probe|probe deferral"),
    ("stage", r"^oneli-(up|charger|shell):"),
    ("shutdown", r"Shutting down\.|Reached target .*(Shutdown|Power|Reboot)|Journal stopped|Rebooting|Powering off|systemd-shutdown"),
]
EVENTS = [(c, re.compile(p, re.I if c in ("servreg", "recovery", "watchdog") else 0)) for c, p in EVENTS]
AUDIO = {"servreg", "recovery", "audio", "dsp", "panic", "handoff", "shutdown"}

MILESTONES = [
    ("init started", r"oneli-shell: init started"),
    ("Debian root mounted", r"oneli-up: debian on "),
    ("DSPs reported", r"oneli-up: battery "),
    ("Bluetooth ready (ramdisk)", r"oneli-up: bluetooth ready"),
    ("dp-up started", r"oneli-up: dp-up"),
    ("modules stage", r"oneli-up: modules:"),
    ("pause start", r"oneli-up: handoff delay: \d+s, start"),
    ("pause done", r"oneli-up: handoff delay: done"),
    ("handoff requested", r"oneli-up: handing over"),
    ("handoff in init", r"oneli-shell: handing over"),
    ("systemd running", r"systemd \d+[^ ]* running in system mode"),
    ("PCIe link up", r"PCIe Gen\.\S* x\d link up"),
    ("deferred probe report", r"deferred probe pending"),
    ("GPR services added", r"Adding APR/GPR dev"),
]
BT_DONE = re.compile(r"QCA setup on UART is completed")
CLEAN_END = re.compile(r"Shutting down\.|Reached target .*(System Shutdown|Power.?Off|Reboot)|Journal stopped|systemd-shutdown")
REPLAY_US = 1_000_000
MIN_MATCH = 20

MASKS = [
    (re.compile(r"\b(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b"), "<mac>"),
    (re.compile(r"\b(serialno|serial|imei|meid|cid|uid|SerialNumber)([ :=]+)\"?[\w-]{6,}\"?", re.I), r"\1\2<id>"),
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "<ip>"),
    (re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){4,7}[0-9a-fA-F]{0,4}\b|\bfe80:[0-9a-fA-F:]+"), "<ip6>"),
    (re.compile(r"(SSID|ssid)([ :=]+)'?\"?[^'\",]+"), r"\1\2<ssid>"),
    (re.compile(r"\b\d{15}\b"), "<id>"),
]


class Line:
    __slots__ = ("src", "recv", "wall", "text", "kernel", "cat", "where")

    def __init__(self, src, recv, wall, text, kernel, where):
        self.src, self.recv, self.wall = src, recv, wall
        self.text, self.kernel, self.where = text, kernel, where
        self.cat = next((c for c, p in EVENTS if p.search(text)), None)


class Boot:
    def __init__(self, bid):
        self.id, self.lines, self.ram, self.notes = bid, [], [], []
        self.nosrc = 0


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def text_of(v):
    """journalctl prints non-UTF-8 text as a byte array and large fields as null."""
    if v is None:
        return "<field too large, not exported>"
    if isinstance(v, list):
        if v and all(isinstance(x, int) for x in v):
            return bytes(v).decode("utf-8", "replace")
        return " | ".join(text_of(x) for x in v)
    return str(v)


def read_text(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as f:
        return f.read().decode("utf-8", "replace")


def parse_journal(path, data, boots, seen, warn):
    for n, raw in enumerate(data.splitlines(), 1):
        if not raw.strip():
            continue
        try:
            e = json.loads(raw)
        except ValueError:
            warn(f"{path}:{n}: not valid JSON, line skipped (cut-off export?)")
            continue
        cur = e.get("__CURSOR")
        if cur and cur in seen:
            continue
        if cur:
            seen.add(cur)
        bid = e.get("_BOOT_ID")
        if not bid:
            warn(f"{path}:{n}: no _BOOT_ID, line skipped")
            continue
        kernel = e.get("_TRANSPORT") == "kernel"
        src = num(e.get("_SOURCE_BOOTTIME_TIMESTAMP"))
        if src is None:
            src = num(e.get("_SOURCE_MONOTONIC_TIMESTAMP"))
        text = text_of(e.get("MESSAGE", "")).rstrip()
        ident = e.get("SYSLOG_IDENTIFIER")
        # journald moves the "oneli-up:" prefix of a /dev/kmsg write into the identifier
        if ident and ident != "kernel" and not text.startswith(f"{ident}:"):
            text = f"{ident}: {text}"
        b = boots.setdefault(bid, Boot(bid))
        if kernel and src is None:
            b.nosrc += 1
        b.lines.append(Line(src if kernel else None, num(e.get("__MONOTONIC_TIMESTAMP")),
                            num(e.get("__REALTIME_TIMESTAMP")), text, kernel, "journal"))


KMSG = re.compile(r"^(\d+),(\d+),(\d+),([^;]*);(.*)$", re.S)


def parse_kmsg(path, data):
    log = {"path": path, "lines": [], "notes": [], "seq": []}
    rows = data.split("\n")
    cut = rows.pop() if rows and rows[-1] != "" else None
    bad = 0
    for raw in rows:
        m = KMSG.match(raw)
        if m:
            text = re.sub(r"\\x([0-9a-f]{2})", lambda x: chr(int(x[1], 16)), m[5])
            log["seq"].append(int(m[2]))
            log["lines"].append(Line(int(m[3]), None, None, text.rstrip(), True, "ramdisk"))
        elif raw and not raw.startswith(" "):
            bad += 1
    seq = log["seq"]
    lost = sum(b - a - 1 for a, b in zip(seq, seq[1:]) if b > a + 1)
    if seq and seq[0] > 0:
        log["notes"].append(f"starts at record {seq[0]}: earlier kernel lines are missing")
    if lost:
        log["notes"].append(f"{lost} records missing inside the log")
    if any(b <= a for a, b in zip(seq, seq[1:])):
        log["notes"].append("record numbers go backwards: more than one boot in this file")
    if bad:
        log["notes"].append(f"{bad} unreadable lines")
    if cut is not None:
        log["notes"].append("TRUNCATED: last line is incomplete")
    log["handoff"] = any("handing over" in x.text for x in log["lines"])
    if not log["handoff"]:
        log["notes"].append("no handoff line: stopped before the handoff, stayed in the ramdisk, or the tail was lost")
    return log


def load(paths, warn):
    boots, logs, seen, files = {}, [], set(), []
    for p in paths:
        if os.path.isdir(p):
            files += [os.path.join(p, f) for f in sorted(os.listdir(p)) if f != "last"]
        else:
            files.append(p)
    for p in files:
        if not os.path.isfile(p):
            warn(f"{p}: not a file, skipped")
            continue
        data = read_text(p)
        first = next((x for x in data.splitlines() if x.strip()), "")
        if not first:
            warn(f"{p}: empty")
        elif first.lstrip().startswith("{"):
            parse_journal(p, data, boots, seen, warn)
        elif KMSG.match(first):
            logs.append(parse_kmsg(p, data))
        else:
            warn(f"{p}: unknown format (expected journalctl -o json or /dev/kmsg text), skipped")
    return boots, logs


def assign(boots, logs):
    """Give each ramdisk log the boot whose kernel lines it repeats."""
    keys = {b.id: {(x.src, x.text) for x in b.lines if x.kernel and x.src is not None} for b in boots.values()}
    loose = []
    for log in logs:
        mine = {(x.src, x.text) for x in log["lines"]}
        score = sorted(((len(mine & k), bid) for bid, k in keys.items()), reverse=True)
        best = score[0] if score else (0, None)
        second = score[1][0] if len(score) > 1 else 0
        if best[0] >= MIN_MATCH and best[0] >= 5 * second:
            b = boots[best[1]]
            log["matched"] = best[0]
            b.ram.append(log)
            have = {(x.src, x.text): x for x in b.lines if x.kernel}
            for x in log["lines"]:
                k = (x.src, x.text)
                if k in have:
                    have[k].where = "both"
                else:
                    b.lines.append(x)
        else:
            log["matched"] = best[0]
            loose.append(log)
    for i, log in enumerate(loose):
        b = Boot("ramdisk:" + os.path.basename(log["path"]))
        b.ram, b.lines = [log], list(log["lines"])
        b.notes.append(f"no boot ID: only {log['matched']} lines match a journal boot, {MIN_MATCH} needed")
        while b.id in boots:
            b.id += "+"
        boots[b.id] = b


def when(x):
    return x.src if x.src is not None else (x.recv if x.recv is not None else 0)


def sec(v):
    return "         -" if v is None else f"{v / 1e6:10.3f}"


def order(b):
    w = [x.wall for x in b.lines if x.wall]
    return min(w) if w else float("inf")


def milestones(b):
    out = {}
    for name, pat in MILESTONES:
        rx = re.compile(pat)
        hit = min((x for x in b.lines if rx.search(x.text)), key=when, default=None)
        if hit:
            out[name] = hit
    return out


def bt_setups(b):
    done = [x for x in b.lines if BT_DONE.search(x.text)]
    return sorted({x.src for x in done if x.src is not None}), sum(1 for x in done if x.src is None)


def ending(b):
    jr = [x for x in b.lines if x.where != "ramdisk"]
    if any(CLEAN_END.search(x.text) for x in jr):
        return "shutdown recorded"
    if jr:
        return "NO SHUTDOWN RECORD: running at export, hung, or reset. The tail may be missing"
    if any(log["handoff"] for log in b.ram):
        return "ramdisk log only, complete up to the handoff (it always stops there)"
    return "ramdisk log only, ends before the handoff"


def report(b, show, mask):
    k = [x for x in b.lines if x.kernel]
    withsrc = [x for x in k if x.src is not None]
    recv = [x.recv for x in b.lines if x.recv is not None]
    replay = [x for x in withsrc if x.recv is not None and x.recv - x.src > REPLAY_US]
    print(f"\n=== boot {b.id}")
    print(f"  lines     {len(b.lines)} total, {len(k)} kernel")
    for log in b.ram:
        print(f"  ramdisk   {os.path.basename(log['path'])}, {len(log['lines'])} lines, {log['matched']} also in the journal")
        for n in log["notes"]:
            print(f"            {n}")
    if recv:
        print(f"  receipt   journald stored lines from {min(recv) / 1e6:.3f} s to {max(recv) / 1e6:.3f} s")
        print(f"  replayed  {len(replay)} kernel lines arrived more than 1 s late; use their source time only")
    if withsrc:
        print(f"  source    kernel lines from {min(x.src for x in withsrc) / 1e6:.3f} s to {max(x.src for x in withsrc) / 1e6:.3f} s")
    if b.nosrc:
        print(f"  MISSING   {b.nosrc} kernel lines have no source time; their real time is unknown")
    print(f"  ending    {ending(b)}")
    for n in b.notes:
        print(f"  note      {n}")
    times, unknown = bt_setups(b)
    if times or unknown:
        what = "one setup" if len(times) == 1 else f"{len(times)} separate setups"
        extra = f"; {unknown} more without source time, replay or repeat unknown" if unknown else ""
        print(f"  Bluetooth {what} completed at {', '.join(f'{t / 1e6:.3f}' for t in times) or '?'} s{extra}")
    m = milestones(b)
    h = m.get("handoff in init") or m.get("handoff requested")
    if h and h.src is not None and withsrc:
        print(f"  after handoff: last kernel line seen {(max(x.src for x in withsrc) - h.src) / 1e6:.3f} s later")
    if not any(x.cat == "clock" for x in b.lines):
        print("  clocks    no clock driver message. Drivers bind silently, so this is not evidence of absence")
    print("      source    receipt  seen in  kind       message")
    for x in sorted((x for x in b.lines if x.cat and (show is None or x.cat in show)), key=when):
        flag = "*" if x.src is not None and x.recv is not None and x.recv - x.src > REPLAY_US else " "
        print(f"  {sec(x.src)} {sec(x.recv)}{flag} {x.where:<8} {x.cat:<10} {mask(x.text)[:200]}")
    print("  (* replayed: receipt time is only when journald started)")


def compare(a, b, mask):
    ma, mb = milestones(a), milestones(b)
    print(f"\n=== compare  A={a.id}\n             B={b.id}\n  kernel source time in seconds; '~' means only receipt time exists")
    print(f"  {'milestone':<28}{'A':>12}{'B':>12}{'B-A':>10}")
    for name, _ in MILESTONES:
        x, y = ma.get(name), mb.get(name)
        if not x and not y:
            continue
        f = lambda v: "-" if not v else ("~" if v.src is None else "") + (f"{when(v) / 1e6:.3f}")
        d = f"{(y.src - x.src) / 1e6:+.3f}" if x and y and x.src is not None and y.src is not None else ""
        print(f"  {name:<28}{f(x):>12}{f(y):>12}{d:>10}")
    for tag, z in (("A", a), ("B", b)):
        t, u = bt_setups(z)
        print(f"  {tag}: Bluetooth setups at {[round(v / 1e6, 3) for v in t]}{f' plus {u} without source time' if u else ''}; {ending(z)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--boot")
    ap.add_argument("--compare", nargs=2, metavar="ID")
    ap.add_argument("--audio", action="store_true")
    ap.add_argument("--no-redact", action="store_true")
    a = ap.parse_args()
    warnings = []
    boots, logs = load(a.files, warnings.append)
    assign(boots, logs)

    def mask(t):
        if not a.no_redact:
            for rx, to in MASKS:
                t = rx.sub(to, t)
        return t

    for w in warnings[:20]:
        print("warning:", w, file=sys.stderr)
    if len(warnings) > 20:
        print(f"warning: {len(warnings) - 20} more", file=sys.stderr)

    def pick(i):
        hit = [b for b in boots.values() if b.id.startswith(i)]
        if len(hit) != 1:
            sys.exit(f"{i}: {len(hit)} boots match, need exactly one of: {', '.join(boots) or 'none'}")
        return hit[0]

    if a.compare:
        compare(pick(a.compare[0]), pick(a.compare[1]), mask)
        return
    chosen = [pick(a.boot)] if a.boot else sorted(boots.values(), key=order)
    if not chosen:
        sys.exit("no boot found")
    print(f"{len(boots)} boot(s) found")
    for b in chosen:
        report(b, AUDIO if a.audio else None, mask)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
