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
                (1, 7000000, 16000000, -4, 'ipi_would_S0'),
                (1, 7000000, 18000000, -4, 'ipi_would_S1'),
                (0, 7000000, 18000000, -4, 'ipi_would_S0'),
                (1, 6200000, 16659000, -4, 'ipi_would_S1'),
                (1, 6199999, 16659000, -4, 'ipi_would_S0')):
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

    def test_zero_and_invalid(self):
        decision = DATA.splitlines()[0]
        out = c.summary([decision], 1)
        self.assertEqual(out['wheel_expiries'], 0)
        self.assertEqual(out['wheel'], [])
        self.assertIn('no wheel expiry', out['wheel_observation'])
        with self.assertRaises(ValueError):
            c.summary([decision], 2)
        with self.assertRaises(ValueError):
            c.summary(DATA.splitlines()[1:], 3)
        for k, v in [('window_ns', 6358999), ('latency_ns', 3549999), ('ceiling', 2)]:
            line = c.re.sub(k+r'=\d+', f'{k}={v}', decision.replace('result=0', 'result=-4'))
            with self.assertRaises(ValueError):
                c.summary([line], 1)

    def test_wait(self):
        now = [0]
        with patch.object(c, 'boot', lambda: now[0]), patch.object(
                c.time, 'sleep', lambda delay: now.__setitem__(0, now[0]+delay)):
            with patch.object(c, 'quiet', side_effect=[None, 'a', None, 'a'] + ['b']*7):
                self.assertEqual(c.wait_quiet(), 'b')
                self.assertEqual(now[0], 100)
            with patch.object(c, 'quiet', return_value=None):
                with self.assertRaises(TimeoutError):
                    c.wait_quiet()
                self.assertEqual(now[0], 1900)

    def test_conditions(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c, 'SYS', Path(tmp)), \
                patch.object(c, 'PROC', Path(tmp)/'proc'), patch.object(c, 'login') as login:
            def put(key, value):
                path = Path(tmp)/key
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value)

            session = 'Seat=seat0\nActive=yes\nClass=user\nLockedHint=yes\nRemote=no'
            login.side_effect = lambda *args: '2 1000 user seat0' if args[0]=='list-sessions' else session
            values = {'proc/1/comm': 'systemd', 'proc/4/comm': 'sh',
                      'class/drm/card1-DSI-1/dpms': 'Off', 'class/drm/card1-DSI-2/dpms': 'Off',
                      'class/power_supply/qcom-battmgr-bat/present': '1',
                      'class/power_supply/qcom-battmgr-bat/status': 'Discharging',
                      'devices/system/cpu/online': '0-7', 'class/typec/port0': '',
                      'class/usb_role/a600000.usb-role-switch/role': 'device',
                      'class/udc/a600000.usb/state': 'not attached', 'bus/usb/devices/usb1': '',
                      'class/net/wlan0/phy80211': '', 'class/net/wlan0/operstate': 'up',
                      'class/rfkill/rfkill0/type': 'wlan', 'class/rfkill/rfkill0/soft': '0',
                      'class/rfkill/rfkill0/hard': '0', 'bus/platform/devices/a600000.usb/power/control': 'on'}
            for i, supply in enumerate(c.SUPPLIES):
                values[f'class/wakeup/wakeup{i}/name'] = supply
                values[f'class/wakeup/wakeup{i}/event_count'] = '3'
                values[f'class/power_supply/{supply}/online'] = '0'
            for key, value in values.items():
                put(key, value)
            ref = c.quiet()
            self.assertIsNotNone(ref)
            for old, new in [('LockedHint=yes', 'LockedHint=no'), ('Remote=no', 'Remote=yes')]:
                session = session.replace(old, new)
                self.assertIsNone(c.quiet())
                session = session.replace(new, old)
            for key, value in [('proc/4/comm', 'sshd-session'), ('proc/4/comm', 'codex'),
                               ('class/drm/card1-DSI-2/dpms', 'On'),
                               ('class/power_supply/qcom-battmgr-usb/online', '1'),
                               ('class/power_supply/qcom-battmgr-wls/online', '1'),
                               ('class/udc/a600000.usb/state', 'configured'),
                               ('class/wakeup/wakeup0/event_count', '4'),
                               ('class/net/wlan0/operstate', 'down')]:
                put(key, value)
                with self.assertRaises(c.Mixed):
                    c.guard(ref)
                put(key, values[key])
            put('proc/4/comm', 'sshd')
            put('proc/4/cmdline', 'sshd: user@pts/1')
            self.assertIsNone(c.quiet())
            put('proc/4/cmdline', 'sshd: /usr/sbin/sshd -D [listener]')
            self.assertEqual(c.quiet(), ref)
            put('class/typec/port0-partner', '')
            self.assertIsNone(c.quiet())
            put(f'kernel/debug/pm_genpd/{c.DOMAIN}/idle_states',
                'header\nS0 34 4 1 1 0 0\nS1 0 0 0 0 0 0\n')
            self.assertEqual(c.delta([0]*4, c.cluster())['S0_used'], 4)
            with self.assertRaises(ValueError):
                c.delta(c.cluster(), [0]*4)

    def test_detached(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c, 'OUT', Path(tmp)/'out'), \
                patch.object(c, 'ROOT', Path(tmp)), patch.object(c.os, 'geteuid', return_value=0), \
                patch.object(c.os, 'umask'), patch.object(c.sys, 'argv', ['capture.py']), \
                patch.object(c.subprocess, 'run') as run, patch.object(c.signal, 'signal'):
            path = c.ROOT/'events'/c.EVENTS[0]/'format'
            path.parent.mkdir(parents=True)
            path.touch()
            with patch('builtins.print'):
                self.assertEqual(c.main(), 0)
            self.assertIn('--property=Restart=no', run.call_args.args[0])
            with self.assertRaises(FileExistsError):
                c.main()
            run.assert_called_once()
            with patch.object(c, 'wait_quiet', return_value='ok'), patch.object(c, 'capture',
                    side_effect=c.Mixed()) as trace:
                self.assertEqual(c.worker(), 1)
                trace.assert_called_once()
                self.assertEqual(c.json.loads((c.OUT/'result.json').read_text())['status'], 'mixed')

    def test_session(self):
        for mode in ('ok', 'collision', 'overflow', 'signal', 'missing', 'loss', 'mixed', 'busy'):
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
                        patch.object(c.time, 'sleep', sleep), patch.object(c.time, 'monotonic', side_effect=[0, 0, 3, 3]), \
                        patch.object(c, 'boot', side_effect=[0, 3]), patch.object(c, 'cluster', return_value=None), \
                        patch.object(c, 'quiet', side_effect=[None if mode == 'busy' else 1,
                                                              None if mode == 'mixed' else 1]):
                    if mode == 'ok':
                        out = c.capture(1, root)
                        self.assertEqual(out['mon_within_1ms'], 1)
                        self.assertEqual(out['mon_bucket_ticks'][4], 1)
                        self.assertNotIn('private', str(out))
                    else:
                        with self.assertRaises((OSError, ValueError, c.Mixed)):
                            c.capture(1, root)
                    self.assertEqual(d.exists(), mode == 'collision')


if __name__ == '__main__':
    unittest.main()
