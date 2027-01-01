# SPDX-License-Identifier: GPL-2.0-only
"""Offline only. Synthetic tracefs files. Never access tracefs."""
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name+'.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


c, check = load('capture'), load('check')
DATA = """private-22 [003] d.. 100.000000: genpd_idle_decision: domain=power-domain-cpu-cluster0 ceiling=1 latency_ns=6200000 window_ns=16000000 result=0
private-22 [003] d.. 100.016000: timer_expire_entry: timer=abc function=ath11k_dp_service_mon_ring [ath11k] now=100 baseclk=101
private-22 [003] d.. 100.016030: timer_start: timer=abc function=ath11k_dp_service_mon_ring [ath11k] expires=103 [timeout=3] bucket_expiry=104 cpu=3 idx=1 flags=
private-22 [003] d.. 100.017000: hrtimer_expire_entry: hrtimer=abc function=tick_nohz_handler now=17
"""
STATS = 'entries: 0\noverrun: 0\ncommit overrun: 0\ndropped events: 0\nread events: 0\n'


class Offline(unittest.TestCase):
    def test_boundaries(self):
        for ceiling, latency, window, result, reason in (
                (1, 6200000, 16659000, 1, '1/eligible'),
                (0, 6200000, 16659000, 0, '0/generic'),
                (1, 6199999, 16659000, 0, '0/qos'),
                (1, 3550000, 6359000, 0, '0/qos+deadline'),
                (1, 3549999, 6359000, -3, '-3/qos+deadline'),
                (-1, -1, -1, -1, 'generic_veto'), (1, 7000000, -20, -2, 'expired'),
                (1, 7000000, 18000000, -4, 'ipi')):
            payload = f'ceiling={ceiling} latency_ns={latency} window_ns={window} result={result}'
            lines = DATA.splitlines()
            lines[0] = lines[0].split('ceiling')[0] + payload
            self.assertEqual(c.summary(lines, 4)['decisions'][reason], 1)

    def test_rejections(self):
        for data in (DATA.replace('result=0', 'result=1'), DATA.replace(c.MON, '0xffff'),
                     DATA.replace('bucket_expiry', 'missing'), DATA + 'lost\n', ''):
            with self.assertRaises(ValueError):
                c.summary(data.splitlines(), 4)
        for key in ('overrun', 'commit overrun', 'dropped events', 'read events'):
            with self.assertRaises(ValueError):
                c.stats(STATS.replace(key+': 0', key+': 1'))

    def test_config(self):
        config = '\n'.join('CONFIG_'+s+'=y' for s in (
            'FTRACE ENABLE_DEFAULT_TRACERS KALLSYMS JUMP_LABEL TRACING TRACEPOINTS '
            'EVENT_TRACING RING_BUFFER NOP_TRACER CPU_IDLE ARM_PSCI_CPUIDLE '
            'ARM_PSCI_CPUIDLE_DOMAIN PM_GENERIC_DOMAINS HIGH_RES_TIMERS NO_HZ_IDLE'
        ).split()) + '\nCONFIG_HZ=250'
        self.assertFalse(check.check(config))
        self.assertTrue(check.check(config + '\nCONFIG_FUNCTION_TRACER=y'))
        self.assertTrue(check.check(config.replace('250', '100')))

    def test_session(self):
        for mode in ('ok', 'collision', 'overflow', 'signal', 'missing', 'loss'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                d = root/'instances'/c.NAME
                (root/'instances').mkdir()
                fmt = root/'events'/c.EVENTS[0]/'format'
                fmt.parent.mkdir(parents=True)
                fmt.touch()
                if mode == 'collision':
                    d.mkdir()
                original = c.write

                def write(path, value):
                    if path == d/'tracing_on' and not path.exists():
                        (d/'current_tracer').write_text('nop')
                        (d/'tracing_cpumask').write_text('ff')
                        for event in c.EVENTS[:-1] if mode == 'missing' else c.EVENTS:
                            (d/'events'/event).mkdir(parents=True)
                    if path.name == 'trace_clock':
                        value = '[mono]'
                    if path.name == 'buffer_size_kb':
                        value = '243'
                    original(path, value)

                def sleep(seconds):
                    if mode == 'signal':
                        c.stop()
                    (d/'trace').write_text(DATA)
                    for i in range(8):
                        p = d/f'per_cpu/cpu{i}/stats'
                        p.parent.mkdir(parents=True)
                        s = STATS if i else STATS.replace('entries: 0', 'entries: 4')
                        if i == 4 and mode == 'overflow':
                            s = s.replace('overrun: 0', 'overrun: 1')
                        if i == 2 and mode == 'loss':
                            s = s.replace('entries: 0', 'entries: 1')
                        p.write_text(s)

                def remove(path):
                    self.assertEqual((path/'tracing_on').read_text().strip(), '0')
                    self.assertTrue(all(p.read_text().strip() == '0' for p in path.rglob('enable')))
                    shutil.rmtree(path)

                with patch.object(c, 'write', write), patch.object(Path, 'rmdir', remove), \
                        patch.object(c.signal, 'pthread_sigmask'), patch.object(c.signal, 'alarm'), \
                        patch.object(c.time, 'sleep', sleep), patch.object(c.time, 'monotonic', side_effect=[0, 3]):
                    if mode == 'ok':
                        out = c.capture(root)
                        self.assertEqual(out['mon_within_1ms'], 1)
                        self.assertEqual(out['mon_bucket_ticks'][4], 1)
                        self.assertNotIn('private', str(out))
                    else:
                        with self.assertRaises((OSError, ValueError)):
                            c.capture(root)
                    self.assertEqual(d.exists(), mode == 'collision')


if __name__ == '__main__':
    unittest.main()
