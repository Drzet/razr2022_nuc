#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host checks only. Never call SSH, fastboot, Kbuild or a real device."""
from pathlib import Path
from unittest.mock import patch
import contextlib
import io
import os
import pty
import select
import signal
import runpy
import subprocess
import tempfile
import unittest

import charge
import observe
import stop

D = Path(__file__).resolve().parent
OFF = [10, 128, 164, 108, 143, 161, 0]


class Check(unittest.TestCase):
    def test_installed_return(self):
        # #58, installed margay4 on 29 December. CE_N low, neither switch driven.
        pins = [0, None, None]
        regs = [0x0a, 0x80, 0xa4, *OFF[3:]]
        with contextlib.redirect_stdout(io.StringIO()):
            for stage in ("rehearsal", "after"):
                observe.check_off(stage, pins, regs)
                for bad in ([0, 1, None], [0, None, 1], [0, None]):
                    self.assertRaises(ValueError, observe.check_off, stage, bad, regs)
                for i, bit in ((0, 0x10), (0, 0x20), (1, 1), (2, 8), (2, 16)):
                    active = regs.copy()
                    active[i] |= bit
                    self.assertRaises(ValueError, observe.check_off, stage, pins, active)
            for stage in ("trial", "last"):
                self.assertRaises(ValueError, observe.check_off, stage, pins, regs)

    def test_off(self):
        pins = [1, 0, 0]
        with contextlib.redirect_stdout(io.StringIO()):
            observe.check_off("after", pins, OFF)
            for bad in ([0, 0, 0], [1, 1, 0], [1, 0, 1], [1, None, 0]):
                self.assertRaises(ValueError, observe.check_off, "last", bad, OFF)
            for i, bit in [(0, 16), (0, 32), (1, 1), (2, 8), (3, 8)]:
                regs = OFF.copy()
                regs[i] ^= bit
                self.assertRaises(ValueError, observe.check_off, "trial", pins, regs)
            old = [4047, 5, 310, 73]
            observe.compare(old, [4050, 0, 312, 73])
            for i, delta in enumerate([101, 31, 31, 3]):
                new = old.copy()
                new[i] += delta
                self.assertRaises(ValueError, observe.compare, old, new)

    def test_pin(self):
        row = [16, 18, 1, 0, 128, 2, 128]
        self.assertEqual(observe.decode(row), 1)
        row[4] = 0
        self.assertEqual(observe.decode(row), 0)
        for i, wrong in enumerate([0, 0, 2, 1, 1, 16, 0]):
            bad = row.copy()
            bad[i] = wrong
            self.assertIsNone(observe.decode(bad))

    def test_startup_stop(self):
        for fail in (None, 1, 2, 11, 8):
            regs = {1: 0x1a, 2: 0x85, 11: 0 if fail == 11 else 108, 8: 8 if fail == 8 else 0}
            seen = []
            def write(reg, val):
                seen.append(reg)
                if reg != fail:
                    regs[reg] = val
            with contextlib.redirect_stdout(io.StringIO()):
                if fail:
                    self.assertRaises(ValueError, stop.inhibit, type("B", (), {"byte": regs.get}), write)
                else:
                    bus = type("B", (), {"byte": regs.get})
                    self.assertFalse(stop.inhibit(bus, write))
                    self.assertTrue(stop.inhibit(bus, write))
                    seen.clear()
                    self.assertTrue(stop.inhibit(bus, write))
                    self.assertEqual((regs[1], regs[2]), (10, 128))
            self.assertEqual(seen, [] if fail == 11 else [1, 2])

    def test_monitor(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = (D / "build").read_text().split("# Build a separate copy")[1]
            script = script[script.index("cp "):script.index("(cd \"$OUT\" && sha256sum")]
            subprocess.run(["bash", "-eo", "pipefail", "-c", script], check=True,
                           env=dict(os.environ, D=str(D), OUT=tmp))
            (Path(tmp) / "oneli-packs").write_bytes((D / "../pack-telemetry/oneli-packs").read_bytes())
            for filename in ("monitor", "reader"):
                m = runpy.run_path(tmp + "/" + filename)
                r = dict.fromkeys(m["FIELDS"], "")
                r.update(flip_c=31, main_c=32, charger="no")
                n = 0
                for v in [5, 5, 0, 15, 20, 5, 20, 20, 20]:
                    r["flip_ma"] = v
                    n = m["streak"](r, n)
                    if v == 5:
                        self.assertIn("charger off, small current", m["line"](r))
                    self.assertEqual(bool(m["alarm"](r, 0, n)), n == 3)
                self.assertEqual(n, 3)
                r.update(charger="fast", flip_ma=0)
                self.assertEqual(m["alarm"](r)[0], "charging")

    def test_loop(self):
        for fail in ("arm", "closed", "interrupt", "fault", "ok"):
            ticks = [0.]
            controls = []
            def terminal():
                if ticks[0] > 12 and fail == "closed":
                    raise ValueError
                if ticks[0] > 12 and fail == "interrupt":
                    raise InterruptedError
            def feed(fd):
                if fail == "arm":
                    raise ValueError
            def sample():
                if ticks[0] > 15 and fail == "fault":
                    raise ValueError
                return [250, 4050, 310, 73, 2 if controls else 0]
            with patch.multiple(charge, now=lambda: ticks[0], control=controls.append, feed=feed,
                                sample=sample, outputs=lambda: [1, 0, 0], registers=lambda _: OFF,
                                terminal=terminal, main_capacity=lambda: 50, state=lambda: [1, 1, 300, 0, 0] if controls else [0, 0, 0, 0, 1]), \
                 patch.object(charge.time, "sleep", lambda s: ticks.__setitem__(0, ticks[0]+s)), \
                 contextlib.redirect_stdout(io.StringIO()) as log:
                if fail == "ok":
                    charge.supervise(99)
                    self.assertEqual(log.getvalue().count(" mV "), 60)
                    self.assertAlmostEqual(ticks[0], 601.1)
                else:
                    self.assertRaises((ValueError, InterruptedError), charge.supervise, 99)
                self.assertEqual(controls.count("start"), int(fail != "arm"))

    def test_no_disarm_on_bad_stop(self):
        for bad in [True, False]:
            with patch.multiple(charge, control=lambda _: None, state=lambda: [1, 0, 0, 0],
                                outputs=lambda: [int(not bad), 0, 0], registers=lambda _: OFF), \
                 patch.object(charge.signal, "signal"), patch.object(charge.time, "sleep"), \
                 patch.object(charge.os, "write", return_value=1) as write:
                if bad:
                    self.assertRaises(ValueError, charge.stop, 99)
                    write.assert_not_called()
                else:
                    charge.stop(99)
                    write.assert_called_once_with(99, b"V")

    def test_consent(self):
        with patch.object(charge, "terminal"), patch.object(charge, "sample", return_value=[5,4047,310,73,0]), \
             patch.object(charge, "state", return_value=[0,0,0,0,1]) as state, \
             patch.object(charge, "main_capacity", return_value=50), patch("builtins.input") as reply, patch.object(charge, "numbers") as numbers, \
             contextlib.redirect_stdout(io.StringIO()):
            state.return_value = [0]*5
            self.assertRaises(ValueError, charge.consent)
            reply.assert_not_called()
            numbers.assert_called_once()
            state.return_value[-1] = 1
            for value in ["", "y ", "Y", "yes", "y"]:
                reply.return_value = value
                self.assertEqual(charge.consent(), value == "y")

    def test_start_capacity(self):
        with patch.object(charge, "state", return_value=[0,0,0,0,1]), patch.object(charge, "numbers"), \
             patch.object(charge, "main_capacity") as capacity, contextlib.redirect_stdout(io.StringIO()):
            for pct in (40, 60):
                capacity.return_value = pct
                charge.eligible()
            for pct in (39, 61, 100):
                capacity.return_value = pct
                self.assertRaises(ValueError, charge.eligible)

    def test_wall_temperature(self):
        old = [4047, 5, 310, 73]
        warm = [4047, 5, 355, 73]
        with contextlib.redirect_stdout(io.StringIO()):
            observe.compare(old, warm, compare_temp=False)
            self.assertRaises(ValueError, observe.compare, old, warm)
            for i, v in [(0, 4200), (1, -30), (2, 450), (2, -1), (3, 76)]:
                bad = warm.copy()
                bad[i] = v
                self.assertRaises(ValueError, observe.compare, old, bad, compare_temp=False)

    def test_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            root = Path(tmp)
            for name, items in [("qcom-battmgr-usb", dict(current_now=397000, current_max=100000,
                                                           input_current_limit=100000)),
                                ("qcom-battmgr-bat", dict(current_now=-188000)),
                                ("oneli-flip", dict(monitor="v1", registers="10 128"))]:
                (root/name).mkdir()
                for k,v in items.items():
                    (root/name/k).write_text(str(v))
            charge.numbers(root)
            self.assertIn("spare -297 mA", out.getvalue())
            self.assertIn("Main -188 mA", out.getvalue())
            self.assertIn("4400 mV", out.getvalue())

    def test_terminal_signals(self):
        # Real controlling pty, isolated child. No watchdog or sysfs.
        for key in (b"\x03", None):
            pid, master = pty.fork()
            if not pid:
                try:
                    signal.signal(signal.SIGHUP, charge.interrupt)
                    signal.signal(signal.SIGINT, charge.interrupt)
                    charge.terminal()
                    os.write(1, b"ready")
                    select.select([], [], [], 3)
                except InterruptedError:
                    os._exit(0)
                except BaseException:
                    os._exit(2)
                os._exit(1)
            try:
                self.assertTrue(select.select([master], [], [], 2)[0])
                self.assertIn(b"ready", os.read(master, 128))
                if key:
                    os.write(master, key)
                else:
                    os.close(master)
                    master = None
            finally:
                _, status = os.waitpid(pid, 0)
                if master is not None:
                    os.close(master)
            self.assertEqual(status, 0)

    def test_terminal(self):
        with patch.object(os, "isatty", return_value=True), \
             patch.object(os, "tcgetpgrp", return_value=os.getpgrp()), patch.object(charge.select, "poll") as poll:
            poll.return_value.poll.return_value = []
            charge.terminal()
            poll.return_value.poll.return_value = [(1, charge.select.POLLHUP)]
            self.assertRaises(ValueError, charge.terminal)


if __name__ == "__main__":
    unittest.main()
