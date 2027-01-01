# SPDX-License-Identifier: GPL-2.0-only
"""Private tracefs instance. Emit only counts, never trace text."""
import bisect
import json
import os
import re
import signal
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
            if result in (-1, -2, -4):
                veto[{-1: 'generic_veto', -2: 'expired', -4: 'ipi'}[result]] += 1
            else:
                require(ceiling in (0, 1), 'unknown ceiling')
                state = 1 if ceiling and latency >= 6200000 and window >= 16659000 else (
                    0 if latency >= 3550000 and window >= 6359000 else -3)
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
    require(sum(counts.values()) == expected and veto and timers, 'incomplete sample')
    nearby = sum(bisect.bisect_left(callbacks, t - 0.001) <
                 bisect.bisect_right(callbacks, t + 0.001) for t in predictions)
    return dict(deadline_only_s0=len(predictions), mon_within_1ms=nearby, events=counts, decisions=veto, wheel=timers.most_common(8),
                hrtimers=high.most_common(8), mon_callbacks=timers[MON],
                mon_bucket_ticks=buckets, mon_callback_gaps=gaps)


def write(path, value):
    value = str(value) + '\n'
    require(path.write_text(value) == len(value), 'short control write')


def capture(root=ROOT):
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
        start = time.monotonic()
        signal.alarm(8)
        write(d/'tracing_on', 1)
        time.sleep(3)
        write(d/'tracing_on', 0)
        signal.alarm(0)
        elapsed = time.monotonic() - start
        require(3 <= elapsed <= 4 and (d/'tracing_on').read_text().strip() == '0', 'capture timing')
        total = sum(stats((d/f'per_cpu/cpu{i}/stats').read_text()) for i in range(8))
        with (d/'trace').open(errors='replace') as stream:
            return dict(seconds=round(elapsed, 4), **summary(stream, total))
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


if __name__ == '__main__':
    try:
        require(os.geteuid() == 0 and len(sys.argv) == 1, 'root only, no arguments')
        for sig in SIGNALS:
            signal.signal(sig, stop)
        result = capture()
    except Exception as exc:
        if (ROOT/'instances'/NAME).exists():
            sys.exit('Instance present. Check ownership and cleanup before any further use.')
        sys.exit('No valid sample. ' + type(exc).__name__)
    print(json.dumps(result))
