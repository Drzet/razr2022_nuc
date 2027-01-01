# SPDX-License-Identifier: GPL-2.0-only
"""Private tracefs instance. Emit only counts, never trace text."""
import bisect
import json
import os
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


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def stats(data):
    fields = dict(re.findall(r'^([\w ]+):\s*(\d+)$', data, re.M))
    for key in ('overrun', 'commit overrun', 'dropped events', 'read events'):
        require(fields.get(key) == '0', 'missing stats or buffer loss')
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
            state = 1 if ceiling and latency >= 6200000 and window >= 16659000 else (
                0 if latency >= 3550000 and window >= 6359000 else -3)
            if result == -4:
                require(state >= 0, 'IPI before eligibility')
                veto[f'ipi_would_S{state}'] += 1
            else:
                require(result == state, 'state thresholds differ')
                reasons = [k for k, flag in [('generic', ceiling == 0), ('qos', latency < 6200000),
                                             ('deadline', window < 16659000)] if flag]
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
                        gaps['short' if us < 6359 else 'middle' if us < 16659 else 'long'] += 1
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


def locked():
    active = []
    for row in login('list-sessions', '--no-legend', '--no-pager').splitlines():
        sid = row.split()[0]
        require(re.fullmatch(r'[a-zA-Z0-9_]+', sid), 'session id')
        properties = login('show-session', sid, '--no-pager', '-a', '-p', 'Remote',
                           '-p', 'Seat', '-p', 'Active', '-p', 'Class', '-p', 'LockedHint')
        data = dict(line.split('=', 1) for line in properties.splitlines())
        if data['Remote'] != 'no':
            return None
        if data['Active'] == 'yes' and data['Class'].startswith('user'):
            if data['Seat'] != 'seat0' or data['LockedHint'] != 'yes':
                return None
            active.append(sid)
    return active[0] if len(active) == 1 else None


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


def quiet():
    # Only endpoint evidence. Do not wake or change any device for this check.
    def read(path):
        return (SYS/path).read_text().strip()

    panels = sorted((SYS/'class/drm').glob('card*-DSI-*/dpms'))
    if sorted(p.parent.name.split('-', 1)[1] for p in panels) != ['DSI-1', 'DSI-2']:
        raise ValueError('panel inventory')
    if any(p.read_text().strip() != 'Off' for p in panels):
        return None
    sid = locked()
    if not sid or not workload_clear():
        return None
    ps = 'class/power_supply/'
    if (read('devices/system/cpu/online') != '0-7' or
            read(ps+'qcom-battmgr-bat/present') != '1' or
            read(ps+'qcom-battmgr-bat/status') != 'Discharging' or
            any(read(ps+n+'/online') != '0' for n in SUPPLIES) or
            read('class/udc/a600000.usb/state') != 'not attached' or
            read('class/usb_role/a600000.usb-role-switch/role') not in ('device', 'none') or
            any(re.match(r'\d+-\d', p.name) for p in (SYS/'bus/usb/devices').iterdir())):
        return None
    ports = {p.name for p in (SYS/'class/typec').iterdir()}
    if 'port0' not in ports or 'port0-partner' in ports:
        return None
    events = {}
    for p in (SYS/'class/wakeup').iterdir():
        key = (p/'name').read_text().strip()
        if key in SUPPLIES:
            value = (p/'event_count').read_text().strip()
            require(value.isdecimal() and key not in events, 'charger counter')
            events[key] = (p.name, value)
    require(set(events) == set(SUPPLIES), 'charger counters missing')
    wifi = {p.name: (p/'operstate').read_text().strip()
            for p in (SYS/'class/net').iterdir() if (p/'phy80211').exists()}
    radios = sorted(tuple((p/key).read_text().strip() for key in ('type', 'soft', 'hard'))
                    for p in (SYS/'class/rfkill').iterdir() if p.name.startswith('rfkill'))
    require(wifi and radios, 'radio inventory')
    return sid, events, wifi, radios, read('bus/platform/devices/a600000.usb/power/control')


def wait_quiet():
    end = boot() + 1800
    settled = None
    while boot() < end:
        current = quiet()
        now = boot()
        if current is None:
            settled = None
        elif settled is None or current != settled[0] or now - settled[2] > 20:
            settled = current, now, now
        elif now - settled[1] >= 60 and now < end:
            return current
        else:
            settled = current, settled[1], now
        time.sleep(min(10, max(0, end-now)))
    raise TimeoutError('quiet timeout')


def cluster():
    path = SYS/'kernel/debug/pm_genpd'/DOMAIN/'idle_states'
    try:
        rows = [row.split() for row in path.read_text().splitlines()[1:]]
    except FileNotFoundError:
        return None
    require([row[0] for row in rows] == ['S0', 'S1'] and
            all(len(row) == 7 and all(v.isdecimal() for v in row[1:]) for row in rows),
            'cluster format')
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
    if reference is None or quiet() != reference:
        raise Mixed()


def capture(reference, root=ROOT):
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
        guard(reference)
        before = cluster()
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
            raise Mixed()
        counters = delta(before, cluster())
        guard(reference)
        for event in enabled:
            require(event.read_text().strip() == '1', 'event disabled during capture')
        total = sum(stats((d/f'per_cpu/cpu{i}/stats').read_text()) for i in range(8))
        with (d/'trace').open(errors='replace') as stream:
            return dict(cluster_delta=counters, seconds=round(elapsed, 4), **summary(stream, total))
    finally:
        if created:
            signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
            signal.alarm(0)
            try:
                for path in [d/'tracing_on', *reversed(enabled)]:
                    try:
                        write(path, 0)
                    except OSError:
                        pass
            finally:
                d.rmdir()
                require(not d.exists(), 'instance cleanup failed')


def stop(*_):
    raise InterruptedError()


def report(status, **data):
    tmp = OUT/'pending'
    tmp.write_text(json.dumps(dict(status=status, **data)) + '\n')
    tmp.replace(OUT/'result.json')


def worker():
    for sig in SIGNALS:
        signal.signal(sig, stop)
    phase = 'waiting'
    try:
        report(phase)
        reference = wait_quiet()
        phase = 'capture'
        report(phase)
        result = capture(reference)
        report('complete', **result)
        return 0
    except Exception as exc:
        report('mixed' if isinstance(exc, Mixed) else 'failed', phase=phase,
               error=type(exc).__name__, instance_present=(ROOT/'instances'/NAME).exists())
        return 1


def main():
    require(os.geteuid() == 0, 'root only')
    os.umask(0o077)
    script = OUT/'worker.py'
    if sys.argv[1:] == ['--worker'] and Path(__file__).resolve() == script:
        return worker()
    require(len(sys.argv) == 1, 'no arguments')
    require((ROOT/'events'/EVENTS[0]/'format').is_file(), 'diagnostic unavailable')
    OUT.mkdir(mode=0o700)  # one attempt, never overwrite an earlier result
    report('launching')
    try:
        script.write_bytes(Path(__file__).read_bytes())
        subprocess.run(['/usr/bin/systemd-run', '--quiet', '--unit=oneli-cluster-decision',
                        '--property=RuntimeMaxSec=1900', '--property=TimeoutStopSec=15',
                        '--property=Restart=no', '/usr/bin/python3', '-I', str(script),
                        '--worker'], check=True)
    except Exception:
        report('failed', phase='launch')
        raise
    print('Detached. Result retained in', OUT/'result.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
