#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline tests, no phone needed."""
import json, os, subprocess, tempfile, unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

D = Path(__file__).resolve().parent
h = SourceFileLoader('h', str(D / 'oneli-charge-heat')).load_module()
TABLE = (4787, 3000, 2500, 2000, 1500, 1000, 600, 300)  # qcom,thermal-mitigation, levels 1 to 8


class Stock(unittest.TestCase):
    def test_steps_are_motorolas(self):
        s = json.loads((D / '../thermal/stock-policy.json').read_text())['sections']
        want = []
        for section, sensor in (('MON-CHG-BATT', 'schg'), ('MON-CHG-BATT2', 'fuse')):
            for start, clear, action in zip(s[section]['thresholds'], s[section]['thresholds_clr'], s[section]['action_info']):
                self.assertEqual(start - clear, h.BACK)
                want.append((sensor, start, TABLE[9 - int(action) - 1]))
        self.assertEqual(h.STEPS, tuple(want))
        flip = s['MON-CHG-BATT3']
        self.assertEqual([a - b for a, b in zip(flip['thresholds'], flip['thresholds_clr'])], [h.BACK] * 3)
        self.assertEqual(h.FLIP_STEPS, tuple(('fuse', a, 4 - int(x)) for a, x in zip(flip['thresholds'], flip['action_info'])))
        f = s['FUSE_TEMP']
        names = [x.replace('-therm', '').replace('pa0', 'pa').replace('pa1', 'pa_1') for x in f['sensors']]
        self.assertEqual(h.WEIGHTS, dict(zip(names, f['weights'])))
        self.assertEqual(f['offsets'][0], h.OFFSET['msm'])


class Decide(unittest.TestCase):
    def test_estimate(self):
        t = dict.fromkeys(h.BOARD + h.PA, 40000)
        self.assertAlmostEqual(h.estimate(t), (101 * 40000 - 19 * 600) / 100)
        del t['pa_1']
        self.assertAlmostEqual(h.estimate(t), (75 * 40000 - 19 * 600) / 75)
        del t['wifi']
        self.assertIsNone(h.estimate(t))

    def test_steps_and_way_back(self):
        held, seen = set(), []
        for schg in (35900, 36000, 38000, 40000, 38100, 38000, 36100, 36000, 34100, 34000):
            held, ma = h.decide(held, {'schg': schg, 'fuse': 30000})
            seen.append(ma)
        self.assertEqual(seen, [0, 4787, 3000, 2500, 2500, 3000, 3000, 4787, 4787, 0])

    def test_lowest_counts(self):
        self.assertEqual(h.decide(set(), {'schg': 41000, 'fuse': 38000})[1], 1500)
        self.assertEqual(h.decide(set(), {'schg': 30000, 'fuse': 46000})[1], 1000)

    def test_missing_value_keeps_steps(self):
        held, _ = h.decide(set(), {'schg': 38000, 'fuse': 38000})
        self.assertEqual(h.decide(held, {'schg': None, 'fuse': None}), (held, 1500))


    def test_flip_steps_and_way_back(self):
        held, seen = set(), []
        for fuse in (35900, 36000, 38000, 40000, None, 38100, 38000, 36100, 36000, 34100, 34000):
            held, state = h.decide_flip(held, {'fuse': fuse})
            seen.append(state)
        self.assertEqual(seen, [0, 1, 2, 3, 3, 3, 2, 2, 1, 1, 0])


class Files(unittest.TestCase):
    def test_flip_gets_its_step(self):
        with tempfile.TemporaryDirectory() as root:
            iio = Path(root, 'sys/bus/iio/devices/iio:device0'); iio.mkdir(parents=True)
            def heat_to(v):
                for n in h.BOARD:
                    (iio / ('in_temp_%s_therm_input' % n)).write_text('%d\n' % v)
            answers = [{}] * 5
            class NoModem:
                def read(self):
                    return answers.pop()
            old, h.ROOT = h.ROOT, root
            try:
                heat = h.Heat(NoModem())
                heat_to(39000); heat.cycle()  # a kernel without the file: nothing is made
                state = Path(root + h.FLIP_FILE); self.assertFalse(state.exists())
                state.parent.mkdir(parents=True); state.write_text('0\n')
                seen = []
                for v in (39000, 41000, 37000):
                    heat_to(v); heat.cycle(); seen.append(state.read_text())
                self.assertEqual(seen, ['2\n', '3\n', '2\n'])
                state.write_text('0\n'); heat.cycle()  # the driver forgot it
                self.assertEqual(state.read_text(), '2\n')
            finally:
                h.ROOT = old

    def test_modem_that_is_gone(self):
        answers = [{'pa': 57000, 'pa_1': 57000}, {'pa': 57000}, {}, {}]
        class Modem:
            def read(self):
                return answers.pop(0)
        heat = h.Heat(Modem())
        self.assertEqual([sorted(heat.radio(now)) for now in (0, 30, 65, 95)], [['pa', 'pa_1'], ['pa', 'pa_1'], ['pa'], []])

    def test_writes_the_limit(self):
        with tempfile.TemporaryDirectory() as root:
            iio = Path(root, 'sys/bus/iio/devices/iio:device0'); iio.mkdir(parents=True)
            for n in h.BOARD:
                (iio / ('in_temp_%s_therm_input' % n)).write_text('39000\n')
            limit = Path(root, 'sys/module/x/parameters/fcc_limit_ma'); limit.parent.mkdir(parents=True)
            limit.write_text('0\n')
            class NoModem:
                def read(self):
                    return {}
            old, h.ROOT = h.ROOT, root
            try:
                h.Heat(NoModem()).cycle()
            finally:
                h.ROOT = old
            self.assertEqual(limit.read_text(), '1500\n')

    def test_computer_port(self):
        with tempfile.TemporaryDirectory() as root:
            def put(path, text):
                p = Path(root, path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text + '\n'); return p
            g, u = 'sys/kernel/config/usb_gadget/g1/', 'sys/class/udc/a600000.usb/'
            put(g + 'UDC', 'a600000.usb'); power = put(g + 'configs/c.1/MaxPower', '500')
            state = put(u + 'state', 'not attached'); speed = put(u + 'current_speed', 'high-speed')
            limit = put('sys/bus/platform/devices/oneli-main-chg/usb_limit_ma', '0')
            old, h.ROOT = h.ROOT, root
            try:
                seen = []
                for s, v, p in (('not attached', 'high-speed', 500), ('configured', 'high-speed', 500),
                                ('configured', 'high-speed', 900), ('configured', 'super-speed', 900),
                                ('configured', 'super-speed', 500), ('default', 'high-speed', 500)):
                    state.write_text(s); speed.write_text(v); power.write_text(str(p))
                    h.tell_port(h.port_current()); seen.append(int(limit.read_text()))
                self.assertEqual(seen, [0, 500, 500, 900, 500, 0])
                # the same value again is written for a new connection only
                state.write_text('configured'); h.tell_port(h.port_current())
                before = limit.stat().st_mtime_ns; h.tell_port(500); self.assertEqual(limit.stat().st_mtime_ns, before)
                h.tell_port(500, new=True); self.assertNotEqual(limit.stat().st_mtime_ns, before)
                port = h.Port(); self.assertEqual([port.update(), port.update()], [True, False]); port.close()
                power.unlink(); self.assertEqual(h.port_current(), 0)
            finally:
                h.ROOT = old

    def test_missed_modem_answer_keeps_the_limit(self):
        with tempfile.TemporaryDirectory() as root:
            iio = Path(root, 'sys/bus/iio/devices/iio:device0'); iio.mkdir(parents=True)
            for n in h.BOARD:
                (iio / ('in_temp_%s_therm_input' % n)).write_text('34000\n')
            answers = [{'pa': 57000, 'pa_1': 57000}, {'pa': 57000}, {}]
            class Modem:
                def read(self):
                    return answers.pop(0)
            old, h.ROOT = h.ROOT, root
            try:
                heat = h.Heat(Modem())
                for _ in range(3):
                    heat.cycle()
                    self.assertEqual(heat.current, 1500)
            finally:
                h.ROOT = old

    def test_install_and_back(self):
        with tempfile.TemporaryDirectory() as root:
            env = dict(os.environ, ROOT=root, SYSTEMCTL='true', RMMOD='true', MODINFO='echo')
            ko = Path(root, 'x.ko'); ko.write_text('x')
            run = lambda *a: subprocess.run(['bash', str(D / 'charge-heat'), *a], env=env, check=True, capture_output=True)
            run('install', str(ko))
            lib = Path(root, 'usr/local/lib/oneli-charge-heat')
            self.assertEqual(sorted(p.name for p in lib.iterdir()), ['driver.ko', 'load-driver', 'oneli-charge-heat'])
            run('back')
            self.assertFalse(lib.exists())
            self.assertFalse(Path(root, 'etc/systemd/system/oneli-charge-heat.service').exists())


if __name__ == '__main__':
    unittest.main()
