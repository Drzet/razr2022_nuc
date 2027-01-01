# SPDX-License-Identifier: GPL-2.0-or-later
"""Synthetic process-lifetime tests only; no OS authentication exercised."""
import os, pathlib, signal, subprocess, sys, tempfile, time, unittest
from supervisor import Transaction
PY = sys.executable

def job(code): return [PY,'-c',code]

def wait(fn, timeout=2):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        if fn(): return
        time.sleep(.005)
    raise AssertionError('condition not reached')

class Arbitration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lease=pathlib.Path(self.tmp.name)/'lease'
    def transaction(self, worker, eligible=True):
        return Transaction(self.lease,worker,eligible=eligible)
    def test_password_wins_pending_fingerprint(self):
        with self.transaction(job('import time; time.sleep(60)')) as t:
            child=t.child
            self.assertIsNone(t.password(False)); self.assertIsNone(t.finger())
            self.assertEqual(t.password(True),'password')
            self.assertIsNotNone(child.poll()); self.assertIsNone(t.finger())
    def test_finger_wins_then_password_ignored(self):
        with self.transaction(job('raise SystemExit(0)')) as t:
            wait(t.finger_ready); self.assertEqual(t.finger(),'finger')
            self.assertIsNone(t.password(True)); self.assertEqual(t.cancel(),'finger')
    def test_wrong_finger_does_not_consume_password(self):
        with self.transaction(job('raise SystemExit(1)')) as t:
            child=t.child; wait(lambda: child.poll() is not None)
            self.assertIsNone(t.finger()); self.assertTrue(t.open)
            self.assertEqual(t.password(True),'password')
    def test_worker_missing(self):
        with self.transaction(['/does-not-exist-oneli-lab']) as t:
            self.assertIsNone(t.child); self.assertEqual(t.password(True),'password')
    def test_disabled_no_worker(self):
        with self.transaction(job('raise SystemExit(0)'),eligible=False) as t:
            self.assertIsNone(t.child); self.assertIsNone(t.finger())
            self.assertEqual(t.password(True),'password')
    def test_worker_crash(self):
        with self.transaction(job('import os,signal; os.kill(os.getpid(),signal.SIGKILL)')) as t:
            child=t.child; wait(lambda: child.poll() is not None)
            self.assertIsNone(t.finger()); self.assertEqual(t.password(True),'password')
    def test_cancel_reaps_and_late_result_ignored(self):
        with self.transaction(job('import time; time.sleep(.3)')) as t:
            child=t.child; self.assertEqual(t.cancel(),'cancel'); self.assertIsNotNone(child.poll())
            self.assertIsNone(t.finger()); self.assertIsNone(t.password(True))
    def test_cancel_kills_term_ignoring_worker(self):
        marker=pathlib.Path(self.tmp.name)/'started'
        code=f'import signal,time,pathlib; signal.signal(signal.SIGTERM,signal.SIG_IGN); pathlib.Path({str(marker)!r}).touch(); time.sleep(60)'
        with self.transaction(job(code)) as t:
            child=t.child; wait(marker.exists); start=time.monotonic()
            self.assertEqual(t.cancel(),'cancel'); self.assertEqual(child.poll(),-signal.SIGKILL)
            self.assertLess(time.monotonic()-start,1)
    def test_concurrent_prompt_has_no_second_worker(self):
        with self.transaction(job('import time; time.sleep(60)')) as first:
            with self.transaction(job('raise SystemExit(0)')) as second:
                self.assertIsNotNone(first.child); self.assertIsNone(second.child)
                self.assertEqual(second.password(True),'password')
                self.assertTrue(first.open)
            first.cancel()
        with self.transaction(job('raise SystemExit(0)')) as third:
            wait(third.finger_ready); self.assertEqual(third.finger(),'finger')
    def test_exception_teardown(self):
        with self.assertRaises(RuntimeError):
            with self.transaction(job('import time; time.sleep(60)')) as t:
                child=t.child; raise RuntimeError('fixture exception')
        self.assertIsNotNone(child.poll())
    def test_no_deadline_in_supervisor(self):
        with self.transaction(job('import time; time.sleep(60)')) as t:
            time.sleep(.3); self.assertTrue(t.open); self.assertIsNone(t.child.poll())
            self.assertEqual(t.password(True),'password')
    def test_unreaped_worker_keeps_lease_without_blocking_result(self):
        from unittest.mock import Mock
        with self.transaction(job('import time; time.sleep(60)')) as t:
            real=t.child
            real.kill(); real.wait()
            # Simulated uninterruptible child, not actual kernel D-state.
            stuck=Mock(); stuck.poll.return_value=None
            stuck.wait.side_effect=subprocess.TimeoutExpired('fixture',.15)
            t.child=stuck
            self.assertEqual(t.password(True),'password')
            self.assertTrue(t.cleanup_pending); self.assertIsNotNone(t.lease)
            with self.transaction(job('raise SystemExit(0)')) as next_prompt:
                self.assertIsNone(next_prompt.child)
            stuck.poll.return_value=-signal.SIGKILL
            stuck.wait.side_effect=None
            self.assertTrue(t.poll_cleanup()); self.assertIsNone(t.lease)
    def test_single_use_generation(self):
        with self.transaction(job('raise SystemExit(0)')) as t:
            t.cancel()
        with self.assertRaises(RuntimeError):
            with t: pass
    def test_no_prompt_after_cancel_before_finger_commit(self):
        with self.transaction(job('raise SystemExit(0)')) as t:
            wait(t.finger_ready); t.cancel(); self.assertIsNone(t.finger())
    def test_lease_symlink_rejected(self):
        target=pathlib.Path(self.tmp.name)/'target'; target.write_text('fixture')
        self.lease.symlink_to(target)
        with self.transaction(job('raise SystemExit(0)')) as t:
            self.assertIsNone(t.child); self.assertEqual(t.password(True),'password')
        self.assertEqual(target.read_text(),'fixture')


class Terminal(unittest.TestCase):
    def setUp(self):
        import pty
        self.master,self.slave=pty.openpty()
        self.addCleanup(os.close,self.master)
        self.addCleanup(os.close,self.slave)
    def test_password_not_echoed_and_flags_restored(self):
        import select,termios
        from terminal import hidden_input
        initial=termios.tcgetattr(self.slave)
        with hidden_input(self.slave):
            self.assertFalse(termios.tcgetattr(self.slave)[3] & (termios.ECHO|termios.ECHONL))
            os.write(self.master,b'synthetic-input\n')
            self.assertEqual(os.read(self.slave,128),b'synthetic-input\n')
            self.assertFalse(select.select([self.master],[],[],.05)[0])
        self.assertEqual(termios.tcgetattr(self.slave),initial)
    def test_cancel_flushes_partial_input_and_restores_flags(self):
        import select,termios
        from terminal import hidden_input
        initial=termios.tcgetattr(self.slave)
        # Synchronize with line discipline: in noncanonical mode partial bytes
        # are readable, unlike canonical mode where delivery is not observable.
        initial[3] &= ~termios.ICANON
        termios.tcsetattr(self.slave,termios.TCSAFLUSH,initial)
        initial=termios.tcgetattr(self.slave)
        with self.assertRaises(KeyboardInterrupt):
            with hidden_input(self.slave):
                os.write(self.master,b'partial')
                self.assertTrue(select.select([self.slave],[],[],.5)[0])
                raise KeyboardInterrupt
        self.assertEqual(termios.tcgetattr(self.slave),initial)
        os.write(self.master,b'next\n')
        self.assertTrue(select.select([self.slave],[],[],.5)[0])
        self.assertEqual(os.read(self.slave,128),b'next\n')
    def test_noninteractive_modes_not_eligible(self):
        from terminal import eligible_terminal
        base=dict(input_is_terminal=True,ssh=False,noninteractive=False,background=False)
        for change in ({'input_is_terminal':False},{'ssh':True},{'noninteractive':True},{'background':True}):
            self.assertFalse(eligible_terminal(self.slave,**(base|change)))
        # This PTY is not a controlling terminal, so foreground ownership unproven.
        self.assertFalse(eligible_terminal(self.slave,**base))

if __name__=="__main__": unittest.main(verbosity=2)
