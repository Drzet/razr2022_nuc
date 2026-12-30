#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host checks only. Never call SSH, fastboot, Kbuild or a real device."""
from pathlib import Path
from unittest.mock import patch
import contextlib
import io
import json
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
from types import SimpleNamespace
stop = SimpleNamespace(**runpy.run_path(str(Path(__file__).resolve().parent / "../margay4-flip/stop.py")))

D = Path(__file__).resolve().parent
OFF = [10, 128, 164, 108, 143, 161, 0]


class Check(unittest.TestCase):
    def test_stage_releases(self):
        trial = next(line.split("=")[1] for line in (D / "common.sh").read_text().splitlines()
                     if line.startswith("R4="))
        base = trial.removesuffix("-flip3")
        self.assertEqual(charge.TRIAL_RELEASE, trial)
        with patch.object(observe.os, "uname") as uname, \
             patch.object(observe, "outputs", return_value=[1, 0, 0]), \
             patch.object(observe, "registers", return_value=OFF) as reads, \
             patch.object(observe, "recent", return_value=[4035, 0, 349, 72]), \
             patch.object(Path, "read_text", return_value="4035 0 349 72"), \
             contextlib.redirect_stdout(io.StringIO()):
            for stage in ("before", "rehearsal", "trial", "last", "after"):
                ram = stage in ("trial", "last")
                uname.return_value.release = trial if ram else base
                observe.main(stage)
                reads.assert_called_with(ram)
                for wrong in (base + "-flip2", base + "-flip", base if ram else trial):
                    uname.return_value.release = wrong
                    self.assertRaisesRegex(ValueError, "wrong kernel", observe.main, stage)

    def test_first_driver_stop(self):
        def row(t, reason, err, limit):
            return json.dumps({"__MONOTONIC_TIMESTAMP": str(t),
                               "MESSAGE": f"oneli-flip: flip-stop reason={reason} err={err} "
                                          f"inhibit=0 requested={limit} applied=300 watch_ms=2513 "
                                          "main_mV_mA_dC=4421/869/310"})
        rows = [row(1, "main-too-high", -125, 300), "broken",
                row(3, "watchcat-stale", -125, 300), row(4, "locked", -1, 0),
                row(5, "supervisor", 0, 0)]
        reason = charge.first_stop(rows, 2)
        self.assertIn("watchcat", reason)
        self.assertIn("2513 ms", reason)
        self.assertIn("-125", reason)
        self.assertIn("4421 mV", charge.first_stop(rows, 1))
        self.assertIsNone(charge.first_stop(rows, 4))
        self.assertIsNone(charge.first_stop([row(5, "supervisor", 0, 300)], 2))

    def test_combined_stop(self):
        rows = [json.dumps({"__MONOTONIC_TIMESTAMP": "10", "MESSAGE":
                f"flip-stop reason={why} next={step} err=-125 requested=300"})
                for why, step in (("ten-minutes", 2), ("use-time", 4), ("power-returned", 7))]
        self.assertIn("external power", charge.first_stop(rows, 1))
        self.assertIsNone(charge.first_stop(rows[:2], 1))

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
            subprocess.run(["bash", D / "readers", tmp], check=True)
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

    def test_corrupt_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["bash", D / "readers", tmp], check=True)
            reader = runpy.run_path(tmp + "/reader")
            log = Path(tmp) / "2026-12-29.csv"
            row = dict.fromkeys(reader["FIELDS"], "")
            row.update(time="2026-12-29T22:00:01", uptime_s=31, flip_c=35, flip_mv=4200,
                       flip_ma=291, flip_pct=74, charger="fast", main_c=31)
            reader["write"](Path(tmp), row)
            with log.open("ab") as stream:
                stream.write(b'\x00\xffjunk\n"broken,quote\ncut\x00')
            row["uptime_s"] = 41
            reader["write"](Path(tmp), row)
            good = list(observe.complete_rows(log, observe.COLUMNS))
            self.assertEqual([r["uptime_s"] for r in good], ["31", "41"])
            self.assertTrue(reader["summary"](good))
            self.assertIn(b"\x00\xff", log.read_bytes())

    def test_loop(self):
        # Voltages of 29 December (#58): main 3991 at 69 %, flip 4077 at 75 %.
        # Currents during use are from the model in sim.c, not measured.
        for fail in ("arm", "closed", "interrupt", "fault", "early", "off", "replug", "lower",
                     "level", "decline", "nocharger", "ok"):
            ticks = [0.]
            controls = []
            starts = {}
            plugged = []
            def terminal():
                if ticks[0] > 12 and fail == "closed":
                    raise ValueError
                if ticks[0] > 12 and fail == "interrupt":
                    raise InterruptedError
            def feed(fd):
                if fail == "arm":
                    raise ValueError
            def running():
                if not controls:
                    return 0, 0.
                cmd = controls[-1]
                step, seconds = {"resistor": (1,35), "paired": (3,210), "start": (5,600)}[cmd]
                gone = ticks[0] - starts[cmd]
                return (step + 1, gone) if gone >= seconds else (step, gone)
            def control(cmd):
                if cmd != "ping":
                    controls.append(cmd)
                    starts[cmd] = ticks[0]
                elif fail == "fault" and ticks[0] > 15:
                    raise PermissionError
            def phase():
                step, gone = running()
                if fail == "early" and step == 3 and gone > 60:
                    raise ValueError("driver ended the session")
                usb = int(bool(plugged))
                if not step % 2:
                    return step, 0, 1, usb, usb, 3991, -188, 310, 4077, 0, 351, 75
                if step == 5:
                    return 5, 0, 1, 1, 1, 4335, 1985, 310, 4273, 291, 351, 46
                path = 0 if gone < 5 else 2 if step == 3 and gone >= 15 else 1
                return (step, path, 1, 0, int(fail == "replug" and path), 3991, -188, 310,
                        4060, (0, -25, -170)[path], 351, 60)
            def state():
                step, _ = running()
                active = step in (1, 3, 5)
                able = 2 if plugged else 1
                if fail == "lower" or fail == "nocharger" and plugged or fail == "level" and step == 2 and not plugged:
                    able = 0
                return [1, int(active), 300 if step == 5 else 0, 0, 0 if active else able]
            def pins():
                return [1, int(bool(controls) and fail == "off"), 0]
            def plug(_):
                if fail == "decline":
                    return False
                plugged.append(1)
                return True
            with patch.multiple(charge, now=lambda: ticks[0], control=control, feed=feed,
                                sample=lambda limit=330: [291, 4273, 351, 75, 2], outputs=pins,
                                registers=lambda _: OFF, phase=phase, plug_consent=plug,
                                numbers=lambda: None, terminal=terminal, state=state), \
                 patch.object(charge.time, "sleep", lambda s: ticks.__setitem__(0, ticks[0]+s)), \
                 contextlib.redirect_stdout(io.StringIO()) as log:
                if fail in ("ok", "level", "decline", "nocharger"):
                    result = charge.supervise(99)
                    self.assertIn("gave up to 25 mA", result)
                    self.assertEqual("gave up to 170 mA" in result, fail != "level")
                    self.assertEqual("Charge: up to 291 mA" in result, fail in ("ok", "level"))
                    self.assertEqual(controls, ["resistor", "paired", "start"][:3 if fail == "ok" else 2]
                                     if fail != "level" else ["resistor", "start"])
                    if fail == "ok":
                        self.assertIn("Connected directly", log.getvalue())
                        self.assertIn("300 mA allowed", log.getvalue())
                else:
                    self.assertRaises((ValueError, InterruptedError, PermissionError), charge.supervise, 99)
                    self.assertNotIn("start", controls)
                    if fail in ("arm", "lower"):
                        self.assertEqual(controls, [])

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
        # A refusal must come before the question and must not use up the start.
        good = [0, 0, 1, 0, 0, 3991, -188, 310, 4077, 0, 351, 75]
        with patch.object(charge, "terminal"), patch.object(charge, "sample", return_value=[0,4077,351,75,0]), \
             patch.object(charge, "state", return_value=[0,0,0,0,1]) as state, \
             patch.object(charge, "phase", return_value=good) as phase, \
             patch("builtins.input") as reply, patch.object(charge, "numbers"), \
             contextlib.redirect_stdout(io.StringIO()) as out:
            for value in ["", "y ", "Y", "yes", "y"]:
                reply.return_value = value
                self.assertEqual(charge.consent(), value == "y")
            self.assertIn("86 mV higher", out.getvalue())
            reply.reset_mock()
            for busy in ([0,0,0,0,0], [0,0,0,0,2], [1,1,300,0,1], [0,0,0,1,1]):
                state.return_value = busy
                self.assertRaisesRegex(ValueError, "not ready", charge.consent)
            phase.return_value = good[:5] + [4070] + good[6:]
            state.return_value = [0,0,0,0,0]
            self.assertRaisesRegex(ValueError, "far enough above", charge.consent)
            state.return_value = [0,0,0,0,1]
            phase.return_value = good[:3] + [1, 1] + good[5:]
            self.assertRaisesRegex(ValueError, "unplug every cable", charge.consent)
            reply.assert_not_called()

    def test_pins_left_loaded(self):
        # Review: after Ctrl+C in a reading the next one, in stop(), must work.
        for loaded in (False, True):
            with patch.object(observe.Path, "exists", return_value=loaded), \
                 patch.object(observe.Path, "read_text", return_value="16 16 1 0 128 2 128\n16 17 1 0 0 2 128\n16 17 1 0 0 2 128\n"), \
                 patch.object(observe.subprocess, "run") as run, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(observe.outputs(), [1, 0, 0])
                self.assertEqual([c.args[0][0] for c in run.call_args_list],
                                 ["rmmod"] * loaded + ["insmod", "rmmod"])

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
