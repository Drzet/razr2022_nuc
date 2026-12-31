# SPDX-License-Identifier: GPL-2.0-only
"""Offline fixtures only. No writes to actual sysfs, no sleep, no phone."""
from pathlib import Path
import json
import os
import signal
import tempfile
import types
import unittest

SCRIPT = Path(__file__).resolve().with_name('usb-aba')


class Trial(unittest.TestCase):
    def relay(self):
        import io
        from contextlib import redirect_stdout
        output = io.StringIO()
        with redirect_stdout(output):
            self.u.results()
        return output.getvalue()

    def test_ddr_excludes_suspended_time(self):
        self.p.PIECES['ddr_stats'] = lambda: {
            'freq': {'1555/8': [1, (self.t - self.tick/1000)*self.p.HZ]}, 'lpm': {}}
        self.u.run()
        self.assertEqual(self.policy(), 'on')
        self.assertTrue((self.u.OUT / 'A2.json').exists())
        self.assertTrue((self.u.OUT / 'B-end').exists())
        self.assertIn('DDR freq unavailable: incomplete', self.relay())

    def test_secondary_reset_and_missing(self):
        def missing():
            raise FileNotFoundError('PRIVATE')
        self.p.PIECES['stat apss'] = missing
        self.p.PIECES['stat ddr'] = lambda: {'count': 999-self.t, 'ticks': 0}
        self.p.PIECES['domains'] = missing
        self.p.PIECES['softirqs'] = lambda: {'TIMER': 999-self.t}
        self.p.PIECES['runtime'] = missing
        self.u.run()
        out = self.relay()
        for key in ('APSS unavailable: missing', 'DDR unavailable: reset', 'S1 missing',
                    'TIMER=reset', 'HRTIMER=missing', 'BT UART=missing'):
            self.assertIn(key, out)
        self.assertNotIn('PRIVATE', out)

    def test_relay_allowlist(self):
        self.p.PIECES['runtime'] = lambda: {
            'PRIVATE/894000.serial': ['active', 'on', self.t*1000],
            'PRIVATE/1c00000.pcie': ['active' if self.t < 100 else 'suspended', 'auto', self.t*500]}
        self.p.PIECES['softirqs'] = lambda: dict.fromkeys(('TIMER','HRTIMER','RCU','SCHED','PRIVATE'), self.t)
        self.p.PIECES['cpuidle'] = lambda: {f'cpu{i}/PRIVATE': [0,self.t*500000,0,0,self.t] for i in range(8)}
        self.p.PIECES['latency'] = lambda: {f'cpu{i}': '0' for i in range(8)}
        domains = self.p.PIECES['domains']
        self.p.PIECES['domains'] = lambda: dict(domains(), usb30_prim_gdsc={
            'idle': {}, 'desc': {}, 'state': 'off-0'})
        self.u.run()
        out = self.relay()
        self.assertNotIn('PRIVATE', out)
        for field in ('BT UART=active>active/120000', 'PCIe=active>suspended/60000',
                      'USB GDSC=off-0>off-0', 'QoS', 'radios unchanged', 'busy%', 'idle s', 'rejected',
                      'HRTIMER=120', 'RCU=120', 'SCHED=120'):
            self.assertIn(field, out)

    def test_timer_reset_and_noise(self):
        self.u.timers = lambda: {'1': [999-self.t]*8}
        original = self.p.main_pack
        self.p.main_pack = lambda: dict(original(), current_now=-90000 if self.t%20 == 0 else -60000)
        self.u.run()
        out = self.relay()
        self.assertIn('arch_timer/s by CPU reset', out)
        self.assertIn('sample SD', out)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        u = self.u = types.ModuleType('trial')
        u.__file__ = str(SCRIPT)
        exec(compile(SCRIPT.read_bytes(), str(SCRIPT), 'exec'), vars(u))
        u.collector()
        p = self.p = u.p
        u.OUT = Path(self.tmp.name)
        u.ARM = u.OUT / 'armed'
        u.CONTROL = u.OUT / 'control'
        u.CONTROL.write_text('on')
        self.t = 0
        self.event = 0
        self.delay = '5000'
        self.attach = False
        self.stuck = False
        self.vote = False
        self.wifi = 'up'
        self.tick = 0
        self.screens = dict.fromkeys(p.PANELS, 'Off')
        self.hook = lambda: None
        u.time = types.SimpleNamespace(monotonic=lambda: self.t, sleep=self.sleep)
        u.identity = lambda: 'test'
        u.errors = lambda: 'unchanged'
        u.workload = lambda: [[self.t] * 8] * 8
        u.timers = lambda: {'1': [int(self.t * 25)] * 8}
        p.clocks = lambda: dict.fromkeys(('mono', 'boot', 'real'), self.t)
        p.rd = lambda path: 'device' if path == u.ROLE else 'test'
        p.raw = lambda path: b'notes'
        p.names = lambda path: (['port0', 'port0-partner'] if self.attach else ['port0']) if 'typec' in path else []
        p.screens = lambda: self.screens.copy()
        p.cables = lambda: dict.fromkeys(p.CABLES, '0')
        p.main_pack = lambda: dict(status='Discharging', valid=True, temp=300, capacity=80,
                                   current_now=-60000, voltage_now=4000000, charge_counter=900000)
        p.flip_pack = lambda: dict(state='direct', valid=True, temp=300, capacity=80,
                                   current_now=-20000, voltage_now=3900000, charge_now=280000)
        p.usb = lambda: dict(control=self.policy(), udc='not attached', autosuspend_delay_ms=self.delay,
                             runtime_status='suspended' if self.auto() and not self.stuck else 'active',
                             runtime_active_time=str(int(self.t * 1000) - self.tick),
                             runtime_suspended_time=str(self.tick))
        p.context = lambda: dict(usb=0, wifi={'w': self.wifi}, saving={'w': 'Power save: on'},
                                 radios={'wlan': ['0', '0']})
        p.wakeups = lambda: {n: [n, self.event] for n in p.CABLES}
        p.bandwidth = lambda: {n: {'by': [['a600000.usb', '0', *(
            [0, 0] if self.auto() and not self.vote else v)]]} for n, v in u.VOTES.items()}
        p.PIECES = dict(usb=p.usb, main=p.main_pack, flip=p.flip_pack, cables=p.cables, screens=p.screens,
                        bandwidth=p.bandwidth, context=p.context, wakeups=p.wakeups, timer=lambda: p.HZ,
                        latency=lambda: dict.fromkeys(range(8), '0'), held=lambda: {'icc': '1'},
                        suspend=lambda: {'success': '0', 'fail': '0'}, dsps=lambda: {'m': 'running'},
                        cpuidle=lambda: {'cpu0/C1': [0]*5}, domains=lambda: {
                            'cluster': {'idle': {'S0': [0]*6, 'S1': [0]*6}, 'desc': {}, 'state': 'on'}},
                        interrupts=lambda: {'1': ['arch_timer', int(self.t*200)]},
                        softirqs=lambda: {'TIMER': int(self.t)}, runtime=lambda: {'pcie': ['active', 'on', 0]},
                        ddr_stats=lambda: {'freq': {'1555/8': [1, self.t*p.HZ]}, 'lpm': {}})
        for name in p.SOC + p.PARTS:
            p.PIECES['stat ' + name] = lambda: {'count': 0, 'ticks': 0}

    def policy(self):
        return self.u.CONTROL.read_text().strip()

    def auto(self):
        return self.policy() == 'auto'

    def sleep(self, sec):
        self.t += sec
        if self.auto():
            self.tick += int(sec*1000)
            self.hook()

    def refused(self, message):
        with self.assertRaisesRegex(Exception, message):
            self.u.run()
        self.assertEqual(self.policy(), 'on')
        self.assertFalse((self.u.OUT / 'completed').exists())

    def test_complete(self):
        self.u.run()
        self.assertEqual(self.t, 465)
        self.assertEqual(self.policy(), 'on')
        for name in ('A1', 'B', 'A2'):
            d = json.loads((self.u.OUT / (name + '.json')).read_text())
            self.assertEqual(d['mean_mW'], 318)
            self.assertEqual(d['draw_mA'], [60, 20])
            self.assertEqual(d['timer_per_cpu'], [3000]*8)
            self.assertEqual(d['memory']['freq']['1555/8'], 120)
            self.assertEqual(d['usb']['runtime_suspended_time'], 120000 if name == 'B' else 0)
        self.u.regression('clear')
        self.attach = True
        self.p.usb = lambda: dict(control='on', runtime_status='active', udc='configured')
        self.u.regression('gadget')
        self.p.cables = lambda: {'qcom-battmgr-usb': '1'}
        self.p.main_pack = lambda: {'status': 'Charging'}
        self.p.flip_pack = lambda: dict(valid=True, state='charge-enabled', settings={'watch': '1'})
        self.u.regression('charger')
        with self.assertRaisesRegex(ValueError, 'dock host'):
            self.u.regression('dock')

    def test_dock(self):
        root = self.u.OUT
        dp = root / 'drm/card0-DP-1'
        net = root / 'net/eth0'
        dp.mkdir(parents=True)
        (dp / 'status').write_text('connected')
        (dp / 'enabled').write_text('enabled')
        (net / 'device').mkdir(parents=True)
        (net / 'device/driver').symlink_to(root / 'r8152')
        (net / 'carrier').write_text('1')
        self.u.dock_links(root)
        (net / 'carrier').write_text('0')
        with self.assertRaisesRegex(ValueError, 'Ethernet'):
            self.u.dock_links(root)
        (dp / 'enabled').write_text('disabled')
        with self.assertRaisesRegex(ValueError, 'DP'):
            self.u.dock_links(root)

    def test_failed_restore(self):
        self.u.ARM.write_text('test')
        self.u.active = lambda: self.u.require(False, 'readback')
        with self.assertRaisesRegex(RuntimeError, 'RESTORE FAILED'):
            self.u.restore()
        self.assertTrue(self.u.ARM.exists())

    def test_report(self):
        from unittest.mock import patch
        self.u.run()
        self.assertTrue(json.loads((self.u.OUT / 'completed').read_text())['drift_ge_effect'])
        with patch.object(self.u.os, 'geteuid', return_value=0):
            self.u.main(['results'])

    def test_partial_runtime(self):
        self.hook = lambda: setattr(self, 'tick', 0)
        self.refused('accounting')

    def test_missing_secondary_cannot_mask_vote_failure(self):
        def missing():
            raise FileNotFoundError()
        self.p.PIECES['ddr_stats'] = missing
        self.vote = True
        self.refused('votes')

    def test_changed_observers(self):
        self.u.workload = lambda: []
        self.u.timers = lambda: {str(self.t): [0]*8}
        self.p.PIECES['interrupts'] = lambda: {'2': ['qcom_geni_serial_uart1', self.t*5]}
        self.p.PIECES['cpuidle'] = lambda: {f'cpu0/{self.t}': [0]*5}
        self.u.run()
        out = self.relay()
        for text in ('busy% missing', 'arch_timer/s by CPU changed', 'GENI UART IRQs 600',
                     "idle s ['changed'"):
            self.assertIn(text, out)

    def test_partner(self):
        self.attach = True
        self.refused('attachment')

    def test_bad_delay(self):
        self.delay = '15000'
        self.refused('delay')

    def test_policy(self):
        self.u.CONTROL.write_text('auto')
        with self.assertRaises(ValueError):
            self.u.run()
        self.assertEqual(self.policy(), 'auto')

    def test_missing_panel(self):
        self.screens.pop('DSI-2')
        self.refused('screens')

    def test_cable_in_B(self):
        self.hook = lambda: setattr(self, 'attach', True)
        self.refused('attachment')

    def test_event(self):
        self.hook = lambda: setattr(self, 'event', 1)
        self.refused('changed')

    def test_radio(self):
        self.hook = lambda: setattr(self, 'wifi', 'down')
        self.refused('radio')

    def test_no_suspend(self):
        self.stuck = True
        self.refused('runtime state')

    def test_votes_stuck(self):
        self.vote = True
        self.refused('votes')

    def test_vote_names(self):
        full = {n + '@' + b + '.interconnect': {'by': [['1d84000.ufshc', '0', 1, 1], ['a600000.usb', '0', *self.u.VOTES[n]]]}
                for n, b in (('xm_usb3_0', '16e0000'), ('qhs_usb3_0', '1500000'))}
        self.assertEqual(self.u.votes(full), self.u.VOTES)
        full['xm_usb3_0@other'] = full['xm_usb3_0@16e0000.interconnect']
        with self.assertRaises(ValueError):
            self.u.votes(full)

    def test_missing_vote(self):
        with self.assertRaises(ValueError):
            self.u.votes({'xm_usb3_0': {'by': [['a600000.usb', '0', 0, 0]]}})

    def test_signal(self):
        old = signal.signal(signal.SIGTERM, self.u.stop)
        self.addCleanup(signal.signal, signal.SIGTERM, old)
        self.hook = lambda: os.kill(os.getpid(), signal.SIGTERM)
        self.refused('interrupted')

    def test_storage_failure(self):
        def fail():
            raise OSError('full')
        self.hook = fail
        self.refused('full')

    def test_worker_kill(self):
        self.u.OUT = self.u.OUT / 'output'
        self.hook = lambda: os.kill(os.getpid(), signal.SIGKILL)
        old = signal.pthread_sigmask(signal.SIG_BLOCK, set())
        self.addCleanup(signal.pthread_sigmask, signal.SIG_SETMASK, old)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            self.u.supervise()
        self.assertEqual(self.policy(), 'on')
        self.assertFalse(self.u.ARM.exists())


if __name__ == '__main__':
    unittest.main()
