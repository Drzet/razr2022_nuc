#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host checks only. Never call SSH, fastboot, Kbuild or a real device."""
from pathlib import Path
from unittest.mock import patch
import contextlib
import io
import os
import runpy
import subprocess
import tempfile
import unittest

import charge
import observe
import stop

D = Path(__file__).resolve().parent
RUN = (D / "run-margay4-flip").read_text()
OFF = [10, 128, 164, 108, 143, 161, 0]


class Check(unittest.TestCase):
    def test_off(self):
        pins = [1, 0, 0]
        with contextlib.redirect_stdout(io.StringIO()):
            observe.check_off("after", pins, OFF)
            for bad in ([0, 0, 0], [1, 1, 0], [1, 0, 1], [1, None, 0]):
                self.assertRaises(ValueError, observe.check_off, "after", bad, OFF)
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
        for fail in ("arm", "cable", "interrupt", "fault", "ok"):
            ticks = [0.]
            controls = []
            def contact():
                if ticks[0] > 12 and fail == "cable":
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
                                contact=contact, state=lambda: [1, 1, 300, 0, 0] if controls else [0, 0, 0, 0, 1]), \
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

    def test_cat5(self):
        functions = RUN[RUN.index("supervise() ("):RUN.index('case "${1:-}"')]
        with tempfile.TemporaryDirectory() as tmp:
            script = '''
set -uo pipefail
trial_boot=abc
boot_uuid() { echo abc; }
S() { return 0; }
halt() { exit 5; }
inspect() { [ "$ok" = yes ]; }
P() {
  echo ACK 0123456789abcdef0123456789abcdef
  read -rt 2 token && [ "$token" = 0123456789abcdef0123456789abcdef ] || exit 4
  echo "STOP VERIFIED, watchcat off"
}
''' + functions + '\nfirst_charge'
            for ok, answer, code, charged in [('no','y',5,False), ('yes','yes',0,False),
                                              ('yes','Y',0,False), ('yes','y',0,True)]:
                tty = Path(tmp) / 'choice'
                tty.write_text(answer+'\n')
                r = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=5,
                                   env=dict(os.environ, TTY=str(tty), WAYBACK="", ok=ok))
                self.assertEqual(r.returncode, code, r.stderr)
                self.assertEqual("STOP VERIFIED" in r.stdout, charged)


if __name__ == "__main__":
    unittest.main()
