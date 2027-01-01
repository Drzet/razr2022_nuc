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
                'State Time(ms) Usage Rejected Above Below S2idle\nS0 34 4 1 1 0 0\nS1 0 0 0 0 0 0\n')
            put('class/power_supply/qcom-battmgr-usb/online', '1')
            put('class/rfkill/rfkill0/soft', 'oops')
            with self.assertRaisesRegex(ValueError, 'rfkill'):
                c.inputs()
            self.assertEqual(c.delta([0]*4, c.cluster())['S0_used'], 4)
            with self.assertRaises(ValueError):
                c.delta(c.cluster(), [0]*4)

    def test_vanished_session(self):
        local = 'Seat=seat0\nActive=yes\nClass=user\nLockedHint=yes\nRemote=no'
        error = c.subprocess.CalledProcessError(1, 'loginctl')
        with patch.object(c, 'login', side_effect=['2 user\n3 remote', local, error, '2 user']):
            self.assertEqual(c.locked(), '2')
        with patch.object(c, 'login', side_effect=['3 remote', error, '']):
            self.assertIsNone(c.locked())
        with patch.object(c, 'login', side_effect=['3 remote', error, '3 remote']):
            with self.assertRaises(c.subprocess.CalledProcessError):
                c.locked()

    def test_konsole(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c, 'PROC', Path(tmp)), \
                patch.object(c.pwd, 'getpwuid') as lookup, patch.object(c.os, 'pidfd_open',
                side_effect=lambda n: n), patch.object(c.os, 'close'), \
                patch.object(c.signal, 'pidfd_send_signal') as send, \
                patch.object(c, 'dark', return_value=True), patch.object(c, 'inputs', return_value=(None, ())):
            lookup.return_value.pw_dir = '/home/owner'
            exe = '/home/owner/.local/share/claude/versions/2.1.23'
            unit = 'app-org.kde.konsole@abc.service'
            for pid, scope, binary in [(1, 'init.scope', '/sbin/init'),
                                       (10, 'tab(3).scope', exe),
                                       (11, unit, exe), (12, unit, '/usr/bin/konsole'),
                                       (13, unit, '/tmp/2.1.23'), (14, 'job.service', exe),
                                       (15, r'tab\x282\x29.scope', exe),
                                       (16, unit, '/usr/bin/bash'), (17, unit, '/usr/bin/claude')]:
                path = Path(tmp)/str(pid)
                path.mkdir()
                (path/'comm').write_text(Path(binary).name)
                (path/'exe').symlink_to(binary)
                (path/'cgroup').write_text('0::/user.slice/'+scope+'\n')
                (path/'cmdline').write_bytes(binary.encode()+b'\0')
            real = Path.stat
            def owned(path, **kw):
                info = real(path, **kw)
                return c.os.stat_result((*info[:4], 1000, *info[5:]))
            with patch.object(Path, 'stat', owned):
                self.assertFalse(c.workload_clear())
                c.clear_sessions(2000, set(), lambda _: None)
                send.assert_not_called()
                c.clear_sessions(1000, set(), lambda _: None)
            self.assertEqual(sorted(x.args[0] for x in send.call_args_list), [10, 11, 15, 17])

    def test_detached(self):
        for mode in ('complete', 'mixed', 'interrupted', 'timeout', 'before', 'ambiguous', 'overflow'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp, \
                    patch.object(c, 'OUT', Path(tmp)/'out'), patch.object(c, 'ROOT', Path(tmp)), \
                    patch.object(c.os, 'umask'), patch.dict(c.os.environ, SUDO_UID='1000'), \
                    patch.object(c.sys, 'argv', ['capture.py']), patch.object(c, 'preflight'), \
                    patch.object(c.subprocess, 'run') as run, patch.object(c.signal, 'signal'), \
                    patch('builtins.print') as output:
                if mode == 'interrupted':
                    run.side_effect = InterruptedError
                    with self.assertRaises(InterruptedError):
                        c.dispatch()
                    run.side_effect = None
                else:
                    self.assertEqual(c.dispatch(), 0)
                    c.dispatch()
                run.assert_called_once()
                self.assertIn('--property=Restart=no', run.call_args.args[0])
                self.assertTrue(any('Claude' in str(x) for x in output.call_args_list))
                folder = c.OUT/c.load(c.OUT/'current.json')['id']
                fd = c.os.open(c.OUT, c.os.O_DIRECTORY)
                try:
                    c.fcntl.flock(fd, c.fcntl.LOCK_EX)
                    c.dispatch()
                    run.assert_called_once()
                finally:
                    c.os.close(fd)

                def wait(uid, note):
                    for i in range(24):
                        note('Waiting for lock ' + str(i))
                    if mode == 'timeout':
                        raise TimeoutError
                    return 'ready'

                def trace(ref, root, arm):
                    if mode == 'before':
                        raise c.Mixed()
                    arm()
                    if mode == 'mixed':
                        raise c.Mixed()
                    if mode == 'overflow':
                        raise ValueError('buffer loss')
                    if mode == 'ambiguous':
                        raise InterruptedError()
                    return dict(seconds=3)

                if mode != 'interrupted':
                    with patch.object(c, 'capture', trace), patch.object(c, 'wait_quiet', wait):
                        c.worker(folder, 1000)
                    record = c.load(folder/'result.json')
                    self.assertEqual(len(record['log']), 16)
                    self.assertIn('utc', record['log'][0])
                    if mode == 'timeout':
                        self.assertIn('30 minutes', record['reason'])
                old = (folder/'result.json').read_bytes()
                output.reset_mock()
                c.dispatch()
                self.assertEqual((folder/'result.json').read_bytes(), old)
                if mode != 'complete':
                    self.assertEqual(run.call_count, 2)
                    retry = c.OUT/c.load(c.OUT/'current.json')['id']
                    self.assertNotEqual(folder, retry)
                    if mode in ('mixed', 'ambiguous', 'overflow'):
                        self.assertTrue((folder/'armed').exists())
                        self.assertFalse((retry/'armed').exists())
                        if mode == 'overflow':
                            self.assertIn('buffer loss', str(output.call_args_list))
                        mode = 'complete'
                        with patch.object(c, 'capture', trace), patch.object(c, 'wait_quiet', wait):
                            self.assertEqual(c.worker(retry, 1000), 0)
                        self.assertTrue((retry/'armed').exists())
                        self.assertEqual((folder/'result.json').read_bytes(), old)
                        c.dispatch()
                        self.assertEqual(run.call_count, 2)
                    with patch.object(c.sys, 'argv', ['a', '--worker', '1000']), \
                            patch.object(c, '__file__', str(folder/'worker.py')):
                        with self.assertRaisesRegex(ValueError, 'Stale'):
                            c.dispatch()
                else:
                    run.assert_called_once()
                    self.assertIn('complete', str(output.call_args_list))

    def test_shutdown_scope(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c, 'PROC', Path(tmp)), \
                patch.object(c.os, 'pidfd_open', side_effect=lambda n: n), patch.object(c.os, 'close'), \
                patch.object(c.signal, 'pidfd_send_signal') as send, patch.object(c, 'dark') as dark, \
                patch.object(c, 'inputs', return_value=(None, ())) as inputs:
            for i, name in enumerate(('claude', 'ssh', 'sshd-session', 'sshd', 'codex',
                                      'claude', 'ssh-agent', 'ssh', 'node', 'claude', 'ssh'), 10):
                p = c.PROC/str(i)
                (p/'fd').mkdir(parents=True)
                (p/'comm').write_text(name)
                (p/'exe').symlink_to('/usr/bin/'+('other' if i == 19 else name))
                (p/'cgroup').write_text('0::/system.slice/job.service\n' if i == 15 else
                                        '0::/user.slice/session-3.scope\n')
                (p/'cmdline').write_bytes({11: b'ssh\0host\0', 20: b'ssh\0-N\0host\0', 12: b'sshd-session: user@pts/0\0',
                                           13: b'sshd: /usr/sbin/sshd [listener]\0',
                                           18: b'node\0/other/cli.js\0claude\0'}.get(i, name.encode()))
                (p/'fd/0').symlink_to('/dev/null' if i == 17 else '/dev/pts/2')
            uid = Path(tmp).stat().st_uid or 1000
            real_stat = Path.stat
            def owned(path, **kwargs):
                info = real_stat(path, **kwargs)
                return c.os.stat_result((*info[:4], uid, *info[5:]))
            fake = patch.object(Path, 'stat', owned)
            fake.start()
            self.addCleanup(fake.stop)
            sent = set()
            dark.return_value = False
            c.clear_sessions(uid, sent, lambda x: None)
            dark.return_value = True
            inputs.return_value = ('plugged in', ())
            c.clear_sessions(uid, sent, lambda x: None)
            inputs.return_value = (None, ())
            c.clear_sessions(uid+1, sent, lambda x: None)
            send.assert_not_called()
            for _ in range(2):
                c.clear_sessions(uid, sent, lambda x: None)
            fake.stop()
            self.assertEqual(sorted(call.args for call in send.call_args_list),
                             [(pid, c.signal.SIGTERM) for pid in (10, 12)])

    def test_interrupted_pass(self):
        for partial in (False, True):
            with self.subTest(partial=partial), tempfile.TemporaryDirectory() as tmp, \
                    patch.object(c, 'PROC', Path(tmp)), patch.object(c, 'target', return_value='Claude'), \
                    patch.object(c.os, 'pidfd_open', side_effect=[301, 302]) as opened, \
                    patch.object(c.os, 'close') as closed, patch.object(c.signal, 'pidfd_send_signal') as send, \
                    patch.object(c, 'inputs', return_value=(None, ())) as inputs, \
                    patch.object(c, 'dark', return_value=True) as dark, patch.object(c, 'locked', return_value=None):
                for pid in ('41', '42'):
                    path = c.PROC/pid
                    path.mkdir()
                    (path/'comm').write_text('claude')
                if partial:
                    inputs.side_effect = [(None, ()), (None, ()), ('cable', ())]
                else:
                    dark.side_effect = [True, False]
                seen, log = set(), []
                with c.ExitStack() as pinned:
                    self.assertIsNone(c.quiet(1000, seen, log.append, pinned))
                    self.assertNotIn('checked', seen)
                    self.assertIn('paused', log[-1])
                    self.assertEqual(send.call_count, int(partial))
                    closed.assert_not_called()
                    # A reconnect during the pause cannot join the original batch.
                    (c.PROC/'43').mkdir()
                    (c.PROC/'43/comm').write_text('claude')
                    inputs.side_effect = dark.side_effect = None
                    for _ in range(2):
                        self.assertIsNone(c.quiet(1000, seen, log.append, pinned))
                    self.assertIn('checked', seen)
                self.assertEqual(opened.call_count, 2)
                self.assertEqual([x.args for x in send.call_args_list],
                                 [(301, c.signal.SIGTERM), (302, c.signal.SIGTERM)])
                self.assertEqual(sorted(x.args[0] for x in closed.call_args_list), [301, 302])

    def test_client_ambiguity(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c, 'PROC', Path(tmp)), \
                patch.object(c.os, 'pidfd_open') as opened, patch.object(c.subprocess, 'run') as command:
            for pid, argv in [('1', b'init'), ('51', b'ssh\0host\0'), ('52', b'ssh\0-N\0host\0')]:
                path = c.PROC/pid
                (path/'fd').mkdir(parents=True)
                (path/'fd/0').symlink_to('/dev/pts/2')
                (path/'comm').write_text('init' if pid == '1' else 'ssh')
                (path/'cmdline').write_bytes(argv)
            self.assertTrue(c.clear_sessions(1000, set(), lambda _: None))
            self.assertFalse(c.workload_clear())
            opened.assert_not_called()
            command.assert_not_called()

    def test_thresholds(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c, 'SYS', Path(tmp)), \
                patch.object(c, 'inputs'), patch.object(c, 'cluster', return_value=[0]*4), \
                patch.object(c.os, 'access', return_value=True), patch.object(c, 'capture') as trace:
            desc = c.SYS/'kernel/debug/pm_genpd'/c.DOMAIN/'idle_states_desc'
            desc.parent.mkdir(parents=True)
            data = 'State  Latency(us)  Residency(us)  Name\nS0 3550 5309 N/A\nS1 6200 13959 N/A\n'
            desc.write_text(data)
            tree = c.SYS/'firmware/devicetree/base'
            refs = tree/'psci'/c.DOMAIN/'domain-idle-states'
            refs.parent.mkdir(parents=True)
            cells = lambda *values: b''.join(v.to_bytes(4, 'big') for v in values)
            refs.write_bytes(cells(101, 102))
            for i, values in enumerate(((101, 1050, 2500, 5309), (102, 2700, 3500, 13959))):
                node = tree/'cpus/domain-idle-states'/f'cluster-sleep-{i}'
                node.mkdir(parents=True)
                for key, value in zip(('phandle', 'entry-latency-us', 'exit-latency-us', 'min-residency-us'), values):
                    (node/key).write_bytes(cells(value))
            c.preflight()
            trace.assert_called_once_with(None, c.ROOT, probe=True)
            trace.reset_mock()
            for field in ('3550', '6200', '5309', '13959', 'Latency(us)'):
                desc.write_text(data.replace(field, 'wrong'))
                with self.assertRaisesRegex(ValueError, 'idle_states_desc'):
                    c.preflight()
            desc.write_text(data)
            refs.write_bytes(cells(102, 101))
            with self.assertRaisesRegex(ValueError, 'reference'):
                c.preflight()
            refs.write_bytes(cells(101, 102))
            # Same combined latency and residency, different minimum deadline.
            (node/'entry-latency-us').write_bytes(cells(2701))
            (node/'exit-latency-us').write_bytes(cells(3499))
            with self.assertRaisesRegex(ValueError, 'entry-latency'):
                c.preflight()
            desc.unlink()
            with self.assertRaises(FileNotFoundError):
                c.preflight()
            trace.assert_not_called()

    def test_reconnection(self):
        with patch.object(c, 'dark', return_value=True), patch.object(c, 'inputs', return_value=(None, ())), \
                patch.object(c, 'locked', return_value=None), patch.object(c, 'clear_sessions') as close:
            sent = set()
            self.assertIsNone(c.quiet(1000, sent))
            self.assertIsNone(c.quiet(1000, sent))
            close.assert_called_once()

    def test_preflight_inputs(self):
        with patch.object(c, 'inputs') as read, patch.object(c, 'cluster', return_value=None), \
                patch.object(c, 'dark') as dark, patch.object(c, 'locked') as locked, \
                patch.object(c, 'workload_clear') as work, patch.object(c, 'capture') as trace:
            with self.assertRaisesRegex(ValueError, 'Cluster'):
                c.preflight()
            read.assert_called_once()
            for fn in (dark, locked, work, trace):
                fn.assert_not_called()

    def test_session(self):
        for mode in ('ok', 'collision', 'overflow', 'signal', 'missing', 'loss', 'mixed', 'busy', 'probe', 'bad-format'):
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
                            if mode in ('probe', 'bad-format'):
                                fmt = 'domain=%s ceiling=%d latency_ns=%lld window_ns=%lld result=%d'
                                if event.startswith('timer/'):
                                    fmt = 'function=%ps expires=%lu [timeout=%ld] bucket_expiry=%lu'
                                if mode == 'bad-format' and event == 'timer/timer_start':
                                    fmt = 'function=%ps'
                                (d/'events'/event/'format').write_text(
                                    'name: '+event.split('/')[1]+'\\nfield: x\\nprint fmt: '+fmt)
                        for i in range(8):
                            stats = d/f'per_cpu/cpu{i}/stats'
                            stats.parent.mkdir(parents=True)
                            stats.write_text(STATS)
                    if mode in ('probe', 'bad-format') and path.name == 'tracing_on':
                        self.assertEqual(value, 0)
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
                        p.parent.mkdir(parents=True, exist_ok=True)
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
                    if mode == 'probe':
                        c.capture(None, root, probe=True)
                    elif mode == 'bad-format':
                        with self.assertRaisesRegex(ValueError, 'bucket format'):
                            c.capture(None, root, probe=True)
                    elif mode == 'ok':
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
