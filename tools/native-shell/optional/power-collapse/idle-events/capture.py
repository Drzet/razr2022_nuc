# SPDX-License-Identifier: GPL-2.0-only
"""Private tracefs instance. Emit only counts, never trace text."""
import bisect
from contextlib import ExitStack
import fcntl
import uuid
import json
import os
import pwd
import re
import signal
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path('/sys/kernel/tracing')
NAME = 'oneli_cluster_decision'
DOMAIN = 'power-domain-cpu-cluster0'
EVENTS = ('power/genpd_idle_decision', 'timer/timer_start', 'timer/timer_expire_entry',
          'timer/hrtimer_expire_entry', 'power/cpu_idle', 'power/psci_domain_idle_enter',
          'power/psci_domain_idle_exit', 'irq/irq_handler_entry')
SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM)
MON = 'ath11k_dp_service_mon_ring'
# Entry, exit, minimum residency in microseconds, in cluster phandle order.
TIMINGS = ((1050, 2500, 5309), (2700, 3500, 13959))
QOS0, QOS1 = [(entry + leave) * 1000 for entry, leave, _ in TIMINGS]
GAP0, GAP1 = [(entry + dwell) * 1000 for entry, _, dwell in TIMINGS]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def stats(data):
    fields = dict(re.findall(r'^([\w ]+):\s*(\d+)$', data, re.M))
    for key in ('overrun', 'commit overrun', 'dropped events', 'read events'):
        require(fields.get(key) == '0', 'missing stats or buffer loss')
    require('entries' in fields, 'Trace entry count is missing')
    return int(fields['entries'])


def summary(lines, expected):
    counts, veto, timers, high, buckets, gaps = (Counter() for _ in range(6))
    predictions, callbacks = [], []
    prior = None
    for line in lines:
        if line.startswith('#') or not line.strip():
            continue
        m = re.search(r'\s(\d+\.\d+): (\w+): (.*)$', line)
        require(m is not None, 'unexpected trace format or loss')
        stamp, event, payload = m.groups()
        require('IS LOST' not in payload and event in {e.split('/')[1] for e in EVENTS},
                'unexpected event')
        counts[event] += 1
        if event == 'genpd_idle_decision':
            match = re.fullmatch('domain=' + DOMAIN +
                                 r' ceiling=(-?\d+) latency_ns=(-?\d+) window_ns=(-?\d+) result=(-?\d+)\s*', payload)
            require(match is not None, 'unknown decision format')
            ceiling, latency, window, result = map(int, match.groups())
            require(result in range(-4, 2), 'unexpected state')
            if result == -1:
                require((ceiling, latency, window) == (-1, -1, -1), 'generic fields')
                veto['generic_veto'] += 1
                continue
            require(ceiling in (0, 1) and latency >= 0, 'invalid eligibility inputs')
            if result == -2:
                require(window <= 0, 'expected expired deadline')
                veto['expired'] += 1
                continue
            require(window > 0, 'nonpositive deadline')
            state = 1 if ceiling and latency >= QOS1 and window >= GAP1 else (
                0 if latency >= QOS0 and window >= GAP0 else -3)
            if result == -4:
                require(state >= 0, 'IPI before eligibility')
                veto[f'ipi_would_S{state}'] += 1
            else:
                require(result == state, 'state thresholds differ')
                reasons = [k for k, flag in [('generic', ceiling == 0), ('qos', latency < QOS1),
                                             ('deadline', window < GAP1)] if flag]
                if reasons == ['deadline'] and result == 0:
                    predictions.append(float(stamp) + window / 1e9)
                veto[str(result) + '/' + ('+'.join(reasons) or 'eligible')] += 1
        elif event.startswith(('timer_', 'hrtimer_')):
            symbol = re.search(r'\bfunction=([a-zA-Z_][a-zA-Z_0-9.]*)(?=\s|$)', payload)
            require(symbol and not re.fullmatch('[a-fA-F0-9]{12,}', symbol[1]), 'callback symbols missing')
            fn = symbol[1]
            if event == 'timer_start':
                if fn == MON:
                    fields = re.search(r'expires=(\d+) \[timeout=(-?\d+)\] bucket_expiry=(\d+)', payload)
                    require(fields is not None, 'bucket unavailable')
                    expiry, timeout, bucket = map(int, fields.groups())
                    buckets[bucket - expiry + timeout] += 1
            elif event == 'hrtimer_expire_entry':
                high[fn] += 1
            else:
                timers[fn] += 1
                if fn == MON:
                    now = float(stamp)
                    callbacks.append(now)
                    if prior is not None:
                        us = round((now - prior) * 1000000)
                        require(us >= 0, 'trace clock order')
                        gaps['short' if us * 1000 < GAP0 else 'middle' if us * 1000 < GAP1 else 'long'] += 1
                    prior = now
    require(sum(counts.values()) == expected and veto, 'incomplete sample')
    nearby = sum(bisect.bisect_left(callbacks, t - 0.001) <
                 bisect.bisect_right(callbacks, t + 0.001) for t in predictions)
    return dict(wheel_expiries=counts['timer_expire_entry'],
                wheel_observation='expiry observed' if timers else 'no wheel expiry in this interval',
                deadline_only_s0=len(predictions), mon_within_1ms=nearby, events=counts, decisions=veto, wheel=timers.most_common(8),
                hrtimers=high.most_common(8), mon_callbacks=timers[MON],
                mon_bucket_ticks=buckets, mon_callback_gaps=gaps)


def write(path, value):
    value = str(value) + '\n'
    require(path.write_text(value) == len(value), 'short control write')


OUT = Path('/var/lib/oneli-cluster-decision')
SUPPLIES = ('qcom-battmgr-usb', 'qcom-battmgr-wls')
SYS = Path('/sys')
PROC = Path('/proc')


def boot():
    return time.clock_gettime(time.CLOCK_BOOTTIME)


def login(*args):
    return subprocess.run(['/usr/bin/loginctl', *args], check=True, capture_output=True,
                          text=True, timeout=3).stdout.strip()


def sessions():
    return [row.split()[0] for row in
            login('list-sessions', '--no-legend', '--no-pager').splitlines() if row.strip()]


def locked():
    active = []
    for sid in sessions():
        require(re.fullmatch(r'[a-zA-Z0-9_]+', sid), 'session id')
        try:
            properties = login('show-session', sid, '--no-pager', '-a', '-p', 'Remote',
                               '-p', 'Seat', '-p', 'Active', '-p', 'Class', '-p', 'LockedHint')
        except subprocess.CalledProcessError:
            if sid in sessions():
                raise
            continue  # logout between list and show
        data = dict(line.split('=', 1) for line in properties.splitlines())
        if data['Remote'] != 'no':
            return None
        if data['Active'] == 'yes' and data['Class'].startswith('user'):
            if data['Seat'] != 'seat0' or data['LockedHint'] != 'yes':
                return None
            active.append(sid)
    return active[0] if len(active) == 1 else None


def native_claude(path):
    try:
        exe = (path/'exe').readlink()
    except (FileNotFoundError, ProcessLookupError):
        return False
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)*', exe.name):
        return False
    home = Path(pwd.getpwuid(path.stat().st_uid).pw_dir)
    return exe.parent == home/'.local/share/claude/versions'


def workload_clear():
    seen = False
    listeners = 0
    for path in PROC.iterdir():
        if not path.name.isdecimal():
            continue
        try:
            name = (path/'comm').read_text(errors='replace').strip()
            seen |= path.name == '1'
            if re.match(r'^(?:sshd[-:]|ssh$|mosh|claude|codex|remote-control|opencode)', name, re.I):
                return False
            if native_claude(path):
                return False
            if name == 'sshd':
                listeners += 1
                args = (path/'cmdline').read_bytes()
                if listeners > 1 or b'sshd:' in args and b'[listener]' not in args:
                    return False
            if name in ('node', 'nodejs', 'bun'):
                args = (path/'cmdline').read_bytes().lower()
                if any(x in args for x in (b'codex', b'claude', b'opencode', b'remote-control')):
                    return False
        except (FileNotFoundError, ProcessLookupError):
            continue
    return seen


def inputs():
    """Read every static input, even when currently connected or charging."""
    def read(path, valid):
        value = (SYS/path).read_text().strip()
        require(value in valid, 'Unexpected value in ' + str(path))
        return value

    ps = 'class/power_supply/'
    read('devices/system/cpu/online', ('0-7',))
    read(ps+'qcom-battmgr-bat/present', ('1',))
    status = read(ps+'qcom-battmgr-bat/status',
                  ('Charging', 'Discharging', 'Not charging', 'Full', 'Unknown'))
    power = [read(ps+n+'/online', ('0', '1')) for n in SUPPLIES]
    udc = read('class/udc/a600000.usb/state', ('not attached', 'attached', 'powered',
               'reconnecting', 'unauthenticated', 'default', 'addressed', 'configured', 'suspended'))
    role = read('class/usb_role/a600000.usb-role-switch/role', ('none', 'device', 'host'))
    downstream = any(re.match(r'\d+-\d', p.name) for p in (SYS/'bus/usb/devices').iterdir())
    ports = {p.name for p in (SYS/'class/typec').iterdir()}
    require('port0' in ports, 'Type-C port0 is missing')
    events = {}
    for p in (SYS/'class/wakeup').iterdir():
        key = (p/'name').read_text().strip()
        if key in SUPPLIES:
            value = (p/'event_count').read_text().strip()
            require(value.isdecimal() and key not in events, 'Invalid charger event counter')
            events[key] = (p.name, value)
    require(set(events) == set(SUPPLIES), 'Charger event counters missing')
    wifi = {p.name: read(p/'operstate', ('unknown', 'notpresent', 'down', 'lowerlayerdown',
                                         'testing', 'dormant', 'up'))
            for p in (SYS/'class/net').iterdir() if (p/'phy80211').exists()}
    radios = sorted(((p/'type').read_text().strip(), read(p/'soft', ('0', '1')),
                     read(p/'hard', ('0', '1')))
                    for p in (SYS/'class/rfkill').iterdir() if p.name.startswith('rfkill'))
    require(wifi and radios and all(re.fullmatch('[a-z0-9_-]+', r[0]) for r in radios),
            'Missing or invalid Wi-Fi or radio state')
    control = read('bus/platform/devices/a600000.usb/power/control', ('on', 'auto'))
    reason = None
    if '1' in power or 'port0-partner' in ports or downstream or role == 'host' or udc != 'not attached':
        reason = 'Waiting for the cable, dock or external power to disconnect'
    elif status != 'Discharging':
        reason = 'Waiting for battery discharge'
    return reason, (events, wifi, radios, control)


def dark():
    panels = sorted((SYS/'class/drm').glob('card*-DSI-*/dpms'))
    require(sorted(p.parent.name.split('-', 1)[1] for p in panels) == ['DSI-1', 'DSI-2'],
            'Expected two built-in displays')
    return all(p.read_text().strip() == 'Off' for p in panels)


def target(path, uid):
    """Match session processes only. Never signal privileged monitors or daemons."""
    if uid <= 0 or path.stat().st_uid != uid:
        return None
    scope = (path/'cgroup').read_text()
    session = re.search(r'/(?:session-[\w-]+|app-[^/\n]+)\.scope$', scope)
    konsole = re.search(
        r'/(?:tab(?:\(\d+\)|\\x28\d+\\x29)\.scope|'
        r'(?:app-)?(?:org\.kde\.)?konsole(?:[@-][^/\n]*)?\.service)$', scope)
    if not (session or konsole):
        return None
    if native_claude(path):
        return 'Claude'
    name = (path/'comm').read_text().strip()
    exe = (path/'exe').readlink().name
    argv = (path/'cmdline').read_bytes().split(b'\0')
    if session and exe in ('sshd-session', 'sshd') and name in ('sshd', 'sshd-session'):
        if re.fullmatch(rb'(?:sshd-session|sshd): [^ @]+@pts/\d+ *', argv[0]):
            return 'inbound SSH login'
    # Outbound ssh is never a target. A TTY and destination cannot
    # exclude configured forwarding or RemoteCommand.
    if exe == name == 'claude' or (exe in ('node', 'nodejs', 'bun') and len(argv) > 1 and
                                   argv[1].endswith(b'/@anthropic-ai/claude-code/cli.js')):
        return 'Claude'
    return None


def snapshot(uid, handles):
    """Pin all candidates before the first signal. Never refresh this list."""
    targets = []
    for path in PROC.iterdir():
        if not path.name.isdecimal() or int(path.name) <= 1:
            continue
        try:
            if ((path/'comm').read_text().strip() not in
                    ('sshd', 'sshd-session', 'claude', 'node', 'nodejs', 'bun')
                    and not native_claude(path)):
                continue
            with ExitStack() as handle:
                fd = os.pidfd_open(int(path.name))
                handle.callback(os.close, fd)
                kind = target(path, uid)
                if kind:
                    handles.enter_context(handle.pop_all())
                    targets.append((path, fd, kind))
        except (FileNotFoundError, ProcessLookupError):
            continue
    return targets


def clear_sessions(uid, sent, note, targets=None):
    if targets is None:
        with ExitStack() as handles:
            return clear_sessions(uid, sent, note, snapshot(uid, handles))
    for path, fd, kind in targets:
        if path.name in sent:
            continue
        try:
            if target(path, uid) != kind:
                continue
            if not dark() or inputs()[0]:
                note('Closure paused because a screen or connection changed')
                return False
            signal.pidfd_send_signal(fd, signal.SIGTERM)
            sent.add(path.name)
            note('Asked ' + kind + ' to close')
        except (FileNotFoundError, ProcessLookupError):
            continue
    return True


def quiet(uid=None, sent=None, note=lambda message: None, pinned=None):
    if not dark():
        note('Waiting for both screens to turn off')
        return None
    reason, state = inputs()
    if reason:
        note(reason)
        return None
    if uid is not None and 'checked' not in sent:
        if pinned is not None and not hasattr(pinned, 'targets'):
            pinned.targets = snapshot(uid, pinned)
        if not clear_sessions(uid, sent, note, getattr(pinned, 'targets', None)):
            if pinned is None and sent:
                sent.add('checked')  # no retained handles, never rescan after signalling
            return None
        sent.add('checked')
        if pinned is not None:
            pinned.close()
    sid = locked()
    if not sid:
        note('Waiting for one locked local session and no remote login')
        return None
    if not workload_clear():
        note('Waiting for SSH or an agent to finish')
        return None
    return sid, *state


def wait_quiet(uid=None, note=lambda message: None):
    with ExitStack() as pinned:
        return settle(uid, note, pinned)


def settle(uid, note, pinned):
    sent = set()
    end = boot() + 1800
    settled = None
    while boot() < end:
        current = quiet(uid, sent, note, pinned)
        now = boot()
        if current is None:
            settled = None
        elif settled is None or current != settled[0] or now - settled[2] > 20:
            if settled is not None:
                note('Endpoint or sampling interval changed. Restarting the quiet wait')
            note('Quiet now. Checking for 60 seconds of stable conditions')
            settled = current, now, now
        elif now - settled[1] >= 60 and now < end:
            note("Quiet conditions confirmed")
            return current
        else:
            settled = current, settled[1], now
        time.sleep(min(10, max(0, end-now)))
    raise TimeoutError('quiet timeout')


def cluster():
    path = SYS/'kernel/debug/pm_genpd'/DOMAIN/'idle_states'
    try:
        lines = path.read_text().splitlines()
        require(lines and lines[0].split() ==
                'State Time(ms) Usage Rejected Above Below S2idle'.split(),
                'Unexpected cluster idle_states column names')
        rows = [row.split() for row in lines[1:]]
    except FileNotFoundError:
        return None
    require(all(len(row) == 7 and all(v.isdecimal() for v in row[1:]) for row in rows)
            and [row[0] for row in rows] == ['S0', 'S1'],
            'Expected cluster idle_states rows S0 and S1 with six counters each')
    return [int(v) for row in rows for v in row[2:4]]


def delta(before, after):
    if before is None and after is None:
        return 'unavailable'
    require(before is not None and after is not None, 'counter disappeared')
    values = [b-a for a, b in zip(before, after)]
    require(min(values) >= 0, 'counter reset')
    return dict(zip(('S0_used', 'S0_rejected', 'S1_used', 'S1_rejected'), values))


class Mixed(Exception):
    pass


def guard(reference):
    reasons = []
    if reference is None or quiet(note=reasons.append) != reference:
        raise Mixed(reasons[-1] if reasons else 'Session, charger counters, radio or USB policy changed.')


def formats(d):
    # Read the kernel event schemas, never the global trace buffer.
    for event in EVENTS:
        data = (d/'events'/event/'format').read_text()
        title = event.split('/')[1]
        fmt = data.partition('print fmt:')[2]
        require('name: ' + title in data and 'field:' in data and fmt.strip(),
                'Missing trace format for ' + event)
        if event == EVENTS[0]:
            require('domain=%s ceiling=%d latency_ns=%lld window_ns=%lld result=%d' in fmt,
                    'Unexpected cluster decision format')
        if event.startswith('timer/'):
            require('function=%ps' in fmt, 'Missing timer symbol in ' + event)
        if title == 'timer_start':
            require('expires=%lu [timeout=%ld] bucket_expiry=%lu' in fmt,
                    'Unexpected timer bucket format')
    for i in range(8):
        require(stats((d/f'per_cpu/cpu{i}/stats').read_text()) == 0,
                'New trace buffer was not empty')
    require((d/'tracing_on').read_text().strip() == '0', 'Tracing must be off')
    with (d/'trace').open() as stream:
        require(all(line.startswith('#') or not line.strip() for line in stream),
                'Unexpected data during preflight')


def thresholds():
    desc = SYS/'kernel/debug/pm_genpd'/DOMAIN/'idle_states_desc'
    lines = desc.read_text().splitlines()
    require(len(lines) == 3 and lines[0].split() ==
            ['State', 'Latency(us)', 'Residency(us)', 'Name'],
            'Expected two cluster states in idle_states_desc')
    # debugfs exposes entry + exit. Verify the split and state order
    # against the live DT before trusting entry + residency.
    tree = SYS/'firmware/devicetree/base'
    refs = (tree/'psci'/DOMAIN/'domain-idle-states').read_bytes()
    require(len(refs) == 8 and refs[:4] != refs[4:], 'Unexpected cluster state references')
    for i, (entry, leave, dwell) in enumerate(TIMINGS):
        row = lines[i+1].split(None, 3)
        require(len(row) == 4 and row[:3] == [f'S{i}', str(entry+leave), str(dwell)],
                f'S{i} latency or residency differs in idle_states_desc')
        node = tree/'cpus/domain-idle-states'/f'cluster-sleep-{i}'
        ref = refs[i*4:i*4+4]
        require(any(ref) and (node/'phandle').read_bytes() == ref,
                f'S{i} cluster state reference differs')
        for key, value in zip(('entry-latency-us', 'exit-latency-us', 'min-residency-us'),
                              (entry, leave, dwell)):
            require((node/key).read_bytes() == value.to_bytes(4, 'big'),
                    f'S{i} {key} differs in the live device tree')


def preflight():
    inputs()
    require(cluster() is not None, 'Cluster idle counters are missing')
    thresholds()
    require(hasattr(os, 'pidfd_open') and hasattr(signal, 'pidfd_send_signal'),
            'Python lacks safe process handles')
    for tool in ('/usr/bin/systemd-run', '/usr/bin/python3', '/usr/bin/loginctl'):
        require(os.access(tool, os.X_OK), tool + ' is missing or not executable')
    capture(None, ROOT, probe=True)


def capture(reference, root=ROOT, *, probe=False, arm=None):
    d = root / 'instances' / NAME
    require((root / 'events' / EVENTS[0] / 'format').is_file(), 'decision event unavailable')
    enabled = []
    created = False
    try:
        old = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            d.mkdir(mode=0o700)
            created = True
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, old)
        write(d/'tracing_on', 0)
        require((d/'current_tracer').read_text().strip() == 'nop', 'unexpected tracer')
        write(d/'buffer_size_kb', 240)
        require(240 <= int((d/'buffer_size_kb').read_text()) < 256, 'buffer size')
        require(int((d/'tracing_cpumask').read_text().strip().replace(',', ''), 16) == 255,
                'expected eight CPUs')
        write(d/'trace_clock', 'mono')
        require('[mono]' in (d/'trace_clock').read_text(), 'trace clock')
        write(d/'events'/EVENTS[0]/'filter', 'domain == "' + DOMAIN + '"')
        for event in EVENTS:
            path = d/'events'/event/'enable'
            enabled.append(path)
            write(path, 1)
            require(path.read_text().strip() == '1', 'event enable')
        (d/'trace').write_text('')
        if probe:
            formats(d)
            return
        guard(reference)
        before = cluster()
        if arm:
            require(before is not None, 'Cluster counters disappeared')
            arm()
        offset = boot() - time.monotonic()
        start = time.monotonic()
        signal.alarm(8)
        write(d/'tracing_on', 1)
        time.sleep(3)
        write(d/'tracing_on', 0)
        signal.alarm(0)
        elapsed = time.monotonic() - start
        require(3 <= elapsed <= 4 and (d/'tracing_on').read_text().strip() == '0', 'capture timing')
        if abs(boot() - time.monotonic() - offset) > 0.05:
            raise Mixed('The boot and monotonic clocks diverged during recording.')
        counters = delta(before, cluster())
        guard(reference)
        for event in enabled:
            require(event.read_text().strip() == '1', 'event disabled during capture')
        total = sum(stats((d/f'per_cpu/cpu{i}/stats').read_text()) for i in range(8))
        with (d/'trace').open(errors='replace') as stream:
            return dict(cluster_delta=counters, seconds=round(elapsed, 4), **summary(stream, total))
    finally:
        if created:
            previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
            signal.alarm(0)
            try:
                for path in [d/'tracing_on', *reversed(enabled)]:
                    try:
                        write(path, 0)
                    except OSError:
                        pass
            finally:
                try:
                    d.rmdir()
                    require(not d.exists(), 'instance cleanup failed')
                finally:
                    signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def stop(*_):
    raise InterruptedError()


def why(exc):
    if isinstance(exc, Mixed):
        return (str(exc) or 'Quiet conditions changed.') + ' No usable sample.'
    if isinstance(exc, FileExistsError):
        return 'An earlier trace instance or recording marker already exists. Stop for review.'
    if isinstance(exc, InterruptedError):
        return 'Interrupted by a signal or the trace time limit.'
    if isinstance(exc, TimeoutError):
        return 'No stable quiet interval within 30 minutes. See the last wait reason.'
    if isinstance(exc, subprocess.SubprocessError):
        return 'The login or detached service command failed or timed out.'
    if isinstance(exc, OSError):
        return (exc.strerror or 'File operation failed') + ' at ' + str(exc.filename or 'system interface')
    if isinstance(exc, ValueError) and not isinstance(exc, UnicodeError):
        if str(exc).startswith(('invalid literal', 'dictionary update', 'not enough values')):
            return 'Malformed numeric or session data.'
        return str(exc)
    if isinstance(exc, KeyError):
        return 'Missing required field ' + str(exc)
    if isinstance(exc, KeyboardInterrupt):
        return 'Interrupted at the terminal.'
    return 'Unexpected input or system error. Stop for review.'


def save(path, data):
    tmp = path.with_suffix('.tmp')
    with tmp.open('w') as stream:
        json.dump(data, stream)
        stream.flush()
        os.fsync(stream.fileno())
    tmp.replace(path)


def load(path):
    return json.loads(path.read_text())


def worker(folder, uid):
    log = []
    phase = 'waiting'

    def report(status, **data):
        save(folder/'result.json', dict(status=status, log=log, **data))

    def note(message):
        if not log or log[-1]['reason'] != message:
            log.append(dict(utc=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), reason=message))
            del log[:-16]
            report(phase)

    def arm():
        # Only this attempt is armed. A manual retry gets its own directory.
        marker = folder/'armed'
        with marker.open('x') as stream:
            stream.write(folder.name)
            stream.flush()
            os.fsync(stream.fileno())
        fd = os.open(folder, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    for sig in SIGNALS:
        signal.signal(sig, stop)
    try:
        note('Checking for quiet conditions')
        reference = wait_quiet(uid, note)
        phase = 'capture'
        report(phase)
        result = capture(reference, ROOT, arm=arm)
        report('complete', **result)
        return 0
    except Exception as exc:
        report('mixed' if isinstance(exc, Mixed) and (folder/'armed').exists() else 'failed',
               phase=phase,
               reason=why(exc), instance_present=(ROOT/'instances'/NAME).exists())
        return 1


def show():
    pointer = OUT/'current.json'
    if not pointer.exists():
        print('Checking capture requirements.')
        return None
    current = load(pointer)
    result = load(OUT/current['id']/'result.json')
    print(json.dumps(result, indent=2))
    return result


def launch():
    result = show()
    if (OUT/'result.json').exists() or (OUT/'worker.py').exists():
        if (OUT/'result.json').exists():
            print(json.dumps(load(OUT/'result.json'), indent=2))
        print('Earlier diagnostic files exist. No new capture until reviewed.')
        return 1
    if result and result['status'] == 'complete':
        return 0
    if result is not None:
        require(result['status'] in ('launching', 'waiting', 'capture', 'failed', 'mixed'),
                'Unknown prior outcome. No second capture.')
    if result and result['status'] == 'launching' and 0 <= time.time()-result['time'] < 30:
        print('Waiting for the detached service to start.')
        return 0
    # The directory lock excludes a live worker. Invalidate any delayed start.
    if result:
        print('Keeping the previous attempt. Checking again for a new recording.')
        if result['status'] in ('launching', 'waiting', 'capture'):
            print('The previous service exited without a final report.')
    uid = int(os.environ.get('SUDO_UID', '0'))
    require(uid > 0, 'Launch from the local user account through sudo.')
    preflight()
    key = uuid.uuid4().hex
    folder = OUT/key
    folder.mkdir(mode=0o700)
    script = folder/'worker.py'
    script.write_bytes(Path(__file__).read_bytes())
    save(folder/'result.json', dict(status='launching', time=time.time()))
    save(OUT/'current.json', dict(id=key))
    print('Once unplugged with both screens dark, your Claude and inbound SSH terminal '
          'logins may close. Outbound SSH clients stay open and block capture. '
          'The SSH listener stays available. Lock the phone and leave it idle. '
          'The same command shows progress or results.', flush=True)
    try:
        subprocess.run(['/usr/bin/systemd-run', '--quiet', '--unit=oneli-cluster-'+key,
                        '--property=RuntimeMaxSec=1900', '--property=TimeoutStopSec=15',
                        '--property=Restart=no', '/usr/bin/python3', '-I', str(script),
                        '--worker', str(uid)], check=True, timeout=15)
    except BaseException:
        save(folder/'result.json', dict(status='failed', reason='Detached launch interrupted or refused.'))
        raise
    print('Detached. Up to 30 minutes for quiet conditions.')
    return 0


def main():
    require(os.geteuid() == 0, 'Administrator privileges required.')
    for sig in SIGNALS:
        signal.signal(sig, stop)
    return dispatch()


def dispatch():
    os.umask(0o077)
    child = len(sys.argv) == 3 and sys.argv[1] == '--worker'
    require(child or len(sys.argv) == 1, 'No arguments expected.')
    OUT.mkdir(mode=0o700, exist_ok=True)
    require(not OUT.is_symlink() and OUT.stat().st_uid == os.geteuid() and
            not OUT.stat().st_mode & 0o077, 'Private root-owned result directory required.')
    fd = os.open(OUT, os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | (0 if child else fcntl.LOCK_NB))
        except BlockingIOError:
            print('Another launch or capture is active. No second start.')
            show()
            return 0
        if not child:
            return launch()
        folder = OUT/load(OUT/'current.json')['id']
        require(Path(__file__).resolve() == folder/'worker.py' and not (folder/'armed').exists()
                and load(folder/'result.json')['status'] == 'launching', 'Stale or duplicate worker.')
        return worker(folder, int(sys.argv[2]))
    finally:
        os.close(fd)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        sys.exit('Stopped. ' + why(exc))
