# SPDX-License-Identifier: GPL-2.0-only
"""Round 48 host fixture regression, no handset or deployment operations."""
import dataclasses
from pathlib import Path
import subprocess
import tempfile
import unittest

import test_usb_acm as acm
from round48_model import (BASE, OVERLAY, COMPAT, PREFIX, RELEASE, Session,
                           Observer, Udc, Gadget, HostEvent, fastboot_result)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NONCE = "0123456789abcdef0123456789abcdef"
PROPS = [BASE, OVERLAY]
REPLY = f"{PREFIX} SHELL_RESPONSE {NONCE[::-1]} {RELEASE} 0\n"
MARKER_READ = f"{PREFIX} LIVE_MARKERS {BASE[1].hex()} {OVERLAY[1].hex()}\n"


class Round48(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse actual Round 31 snapshot implementation and fixture builders.
        # The old timed-reboot main remains compiled but is never entered.
        temp = tempfile.TemporaryDirectory(prefix="round48-observer-")
        cls.addClassCleanup(temp.cleanup)
        work = Path(temp.name)
        old = (HERE / "test_usb_tree_observe.c").read_text()
        anchor = "int main(void)\n"
        if old.count(anchor) != 1:
            raise RuntimeError("Round 31 fixture entry changed")
        src = work / "bridge.c"
        src.write_text(old.replace(anchor, "int round31_fixture_main(void)\n")
                       + "\n" + (HERE / "round48_observer_bridge.c").read_text())
        cls.bridge = work / "observer"
        wraps = ("getpid uname clock_gettime clock_nanosleep nanosleep reboot "
                 "pause fstatfs statx mount readdir open pipe2 fork poll read "
                 "kill waitpid __read_chk __poll_chk").split()
        subprocess.run(["cc", "-std=c11", "-Os", "-Wall", "-Wextra", "-Werror",
                        "-fno-ident", "-I", str(HERE), "-o", str(cls.bridge),
                        str(src), "-Wl," + ",".join("--wrap=" + w for w in wraps)],
                       cwd=ROOT, check=True, timeout=60)

    def setUp(self):
        self.s = Session(start=1000)

    def observer(self, scenario="bound"):
        line = subprocess.check_output([str(self.bridge), scenario],
                                       text=True, timeout=5).strip()
        integrated, bound, stable, identity = line.split()
        return Observer(integrated == "1", bound == "1", stable == "1", identity)

    def identity(self, **kw):
        args = dict(now=1001, release=RELEASE, properties=PROPS,
                    compatible=COMPAT)
        args.update(kw)
        return self.s.identity(**args)

    def to_controller(self):
        self.assertTrue(self.identity())
        o = self.observer()
        udcs = [Udc("fixture-controller", o.controller)]
        return o, udcs

    def to_acm(self):
        o, udcs = self.to_controller()
        self.assertTrue(self.s.controller(1002, o, udcs, udcs))

    def to_challenge(self):
        self.to_acm()
        self.assertTrue(self.s.gadget(1003, Gadget("fixture-controller",
                                                   "configured", 7, True)))

    def to_ready(self):
        self.to_challenge()
        self.assertTrue(self.s.issue(1004, NONCE))
        self.assertTrue(self.s.reply(1005, REPLY, MARKER_READ))
        self.assertTrue(self.s.shell_ready)

    def failed(self, reason):
        self.assertFalse(self.s.shell_ready)
        self.assertIn(f"{PREFIX} STOP {reason}", self.s.records)
        self.assertEqual(self.s.requests, ["bootloader"])
        self.assertEqual(self.s.stage, "requested")

    def fixture(self, method):
        # Only selected old temp-directory fixture methods. No old runtime
        # case that opens /dev/null, no gadget run loop or real devices.
        case = acm.Runtime(method)
        case.setUp()
        self.addCleanup(case.doCleanups)
        getattr(case, method)()
        return case

    def test_end_to_end_mock_reuses_real_observer_and_acm_fixture(self):
        self.to_acm()
        old = self.fixture("test_setup")
        g = old.root / "sys/kernel/config/usb_gadget/oneli_diag"
        bound = (g / "UDC").read_text().strip()
        state = (old.root / "sys/class/udc" / bound / "state").read_text().strip()
        port = int((g / "functions/acm.diag/port_num").read_text())
        descriptor = tuple((g / name).read_text().strip() for name in
                           ("bDeviceClass", "bDeviceSubClass", "bDeviceProtocol", "max_speed"))
        # Regular placeholder file, explicitly simulated tty identity.
        evidence = Gadget(bound, state, port, (old.root / f"dev/ttyGS{port}").is_file(),
                          tuple(p.name for p in (g / "functions").iterdir()), descriptor)
        self.assertTrue(self.s.gadget(1003, evidence))
        self.assertFalse(self.s.shell_ready)
        self.assertTrue(self.s.issue(1004, NONCE))
        self.assertTrue(self.s.reply(1005, REPLY, MARKER_READ))
        self.assertTrue(self.s.exit(1006))
        self.assertEqual(self.s.requests, ["bootloader"])
        self.assertEqual([x.split()[1] for x in self.s.records],
                         ["RELEASE", "NATIVE_MARKERS", "CONTROLLER_BOUND", "ACM_BOUND",
                          "ACM_CONFIGURED", "SHELL_OFFER", "SHELL_READY", "STOP",
                          "WORKERS_CANCELLED", "BOOTLOADER_RESTART_REQUESTED"])
        self.assertEqual(self.host([], 50), "REQUESTED_NOT_CONFIRMED")
        self.assertEqual(self.host(self.events(), 50), "FASTBOOT_RETURN_CONFIRMED")

    def test_wrong_release(self):
        self.assertFalse(self.identity(release=RELEASE + "-stale"))
        self.failed("RELEASE")
        self.assertFalse(any("NATIVE_MARKERS" in x for x in self.s.records[:-3]))

    def test_marker_negatives(self):
        variants = [[], [BASE], [OVERLAY], [BASE, BASE, OVERLAY],
                    [BASE, OVERLAY, OVERLAY],
                    [(BASE[0], OVERLAY[1]), (OVERLAY[0], BASE[1])],
                    [(BASE[0], b"old\0"), OVERLAY],
                    [(BASE[0], BASE[1][:-1]), OVERLAY],
                    [BASE, (OVERLAY[0], OVERLAY[1] + b"\0")],
                    [(BASE[0], BASE[1] + BASE[1]), OVERLAY],
                    [BASE, (OVERLAY[0], OVERLAY[1] + b"extra")],
                    [("motorola,oneli-native-base-id", BASE[1]), OVERLAY]]
        for props in variants:
            with self.subTest(props=props):
                self.s = Session(start=1000)
                self.assertFalse(self.identity(properties=props,
                    bootargs=" ".join(v.decode().rstrip("\0") for _, v in PROPS)))
                self.failed("NATIVE_MARKERS")
                self.assertNotIn(f"{PREFIX} ACM_CONFIGURED", self.s.records)

    def test_stock_root_rejected(self):
        self.assertFalse(self.identity(compatible=b"moto,oneli\0qcom,sm8475\0"))
        self.failed("NATIVE_MARKERS")

    def test_prerequisites(self):
        for flag, value in (("pid1", False), ("ram", False), ("modules", False),
                            ("adapter", True)):
            with self.subTest(flag=flag):
                self.s = Session(start=1000)
                self.assertFalse(self.identity(**{flag: value}))
                self.failed("PREREQUISITES")

    def test_controller_negatives_reuse_observer(self):
        for scenario in ("stock", "unbound", "wrong-driver", "unstable"):
            with self.subTest(scenario=scenario):
                self.s = Session(start=1000)
                self.assertTrue(self.identity())
                o = self.observer(scenario)
                if scenario == "stock":
                    self.assertFalse(o.integrated)
                if scenario == "unstable":
                    self.assertFalse(o.stable)
                u = [Udc("fixture-controller", o.controller)]
                self.assertFalse(self.s.controller(1002, o, u, u))
                self.failed("CONTROLLER")

    def test_udc_negatives(self):
        for variant in ("absent", "ambiguous", "unstable", "mismatch", "busy"):
            with self.subTest(variant=variant):
                self.s = Session(start=1000)
                o, u = self.to_controller()
                a, b = {
                    "absent": ([], []),
                    "ambiguous": (u + [Udc("other", o.controller)], u),
                    "unstable": (u, [Udc("other", o.controller)]),
                    "mismatch": ([Udc("fixture-controller", "wrong")],) * 2,
                    "busy": ([Udc("fixture-controller", o.controller, False)],) * 2,
                }[variant]
                self.assertFalse(self.s.controller(1002, o, a, b))
                self.failed("UDC_" + variant.upper())

    def test_old_acm_negative_fixtures(self):
        for name in ("test_absent", "test_ambiguous", "test_bind_failure",
                     "test_missing_module", "test_no_host", "test_shell_rejected"):
            with self.subTest(name=name):
                self.fixture(name)

    def test_acm_bad_evidence(self):
        good = Gadget("fixture-controller", "configured", 7, True)
        for kwargs in ({"bound": "wrong"}, {"tty_verified": False}, {"port": -1},
                       {"functions": ("acm.diag", "ncm.usb0")},
                       {"descriptor": ("0x00", "0x02", "0x01", "high-speed")}):
            with self.subTest(kwargs=kwargs):
                self.s = Session(start=1000)
                self.to_acm()
                self.assertFalse(self.s.gadget(1003, dataclasses.replace(good, **kwargs)))
                self.failed("ACM_BIND")

    def test_configured_no_challenge(self):
        self.to_challenge()
        self.assertFalse(self.s.shell_ready)
        self.assertTrue(self.s.tick(1089))
        self.assertFalse(self.s.tick(1090))
        self.failed("TIMEOUT_CHALLENGE")

    def test_unconfigured_never_extends_deadline(self):
        self.to_acm()
        evidence = Gadget("fixture-controller", "not-attached", 7, True)
        for now in (1003, 1040, 1059):
            self.assertFalse(self.s.gadget(now, evidence))
            self.assertEqual(self.s.stage, "acm")
        self.assertFalse(self.s.gadget(1060, dataclasses.replace(evidence, state="configured")))
        self.failed("TIMEOUT_ACM")

    def test_shell_echo_stale_partial_or_wrong_host(self):
        for response, marker, host in (
            (NONCE + "\n", MARKER_READ, True),
            (REPLY.replace(NONCE[::-1], "f" * 32), MARKER_READ, True),
            (REPLY[:-1], MARKER_READ, True),
            (REPLY.replace(" 0\n", " 1000\n"), MARKER_READ, True),
            (REPLY, "", True), (REPLY, MARKER_READ, False)):
            with self.subTest(response=response, marker=marker, host=host):
                self.s = Session(start=1000)
                self.to_challenge()
                self.assertTrue(self.s.issue(1004, NONCE))
                self.assertFalse(self.s.reply(1005, response, marker, host_match=host))
                self.failed("SHELL_RESPONSE")

    def test_nonce_replay_rejected(self):
        self.s = Session(start=1000, used={NONCE})
        self.to_challenge()
        self.assertFalse(self.s.issue(1004, NONCE))
        self.failed("NONCE")

    def test_response_without_issued_challenge(self):
        self.to_challenge()
        self.assertFalse(self.s.reply(1004, REPLY, MARKER_READ))
        self.failed("SHELL_RESPONSE")

    def test_absolute_identity_deadline(self):
        self.assertTrue(self.s.tick(1029))
        self.assertFalse(self.identity(now=1030))
        self.failed("TIMEOUT_IDENTITY")

    def test_absolute_controller_deadline(self):
        o, u = self.to_controller()
        self.assertTrue(self.s.tick(1059))
        self.assertFalse(self.s.controller(1060, o, u, u))
        self.failed("TIMEOUT_CONTROLLER")

    def test_late_valid_challenge(self):
        self.to_challenge()
        self.assertTrue(self.s.issue(1089, NONCE))
        self.assertFalse(self.s.reply(1090, REPLY, MARKER_READ))
        self.failed("TIMEOUT_CHALLENGE")

    def test_hard_session_limit_and_no_retry(self):
        self.to_ready()
        self.assertTrue(self.s.tick(1179))
        self.assertFalse(self.s.tick(1180))
        self.assertIn(f"{PREFIX} STOP TIMEOUT_READY", self.s.records)
        self.s.restart_returned()
        self.assertEqual(self.s.stage, "hold")
        self.assertFalse(self.s.tick(1300))
        self.assertEqual(self.s.requests, ["bootloader"])

    def test_clock_regression_and_order(self):
        self.assertTrue(self.s.tick(1001))
        self.assertFalse(self.s.tick(1000))
        self.failed("CLOCK")
        self.s = Session(start=1000)
        self.assertFalse(self.s.reply(1001, REPLY, MARKER_READ))
        self.failed("OUT_OF_ORDER")

    def test_unavailable_recovery_backend_holds(self):
        for kwargs in ({"backend": False}, {"recovery": False}):
            with self.subTest(kwargs=kwargs):
                self.s = Session(start=1000, **kwargs)
                self.assertFalse(self.identity())
                self.assertEqual(self.s.stage, "hold")
                self.assertEqual(self.s.requests, [])
                self.assertIn(f"{PREFIX} MANUAL_RECOVERY_REQUIRED", self.s.records)

    @staticmethod
    def events():
        return [HostEvent("detach", 51, "fixture-port", "fixture-phone", "old"),
                HostEvent("attach", 52, "fixture-port", "fixture-phone", "new"),
                HostEvent("protocol", 53, "fixture-port", "fixture-phone", "new",
                          "oneli", "A", "bootloader", True)]

    @staticmethod
    def host(events, request=50, manual=False):
        return fastboot_result(request, events, port="fixture-port",
                               identity="fixture-phone", generation="old", manual=manual)

    def test_fastboot_manual_not_automatic(self):
        self.assertEqual(self.host(self.events(), manual=True), "MANUAL_FASTBOOT")

    def test_fastboot_false_positives(self):
        valid = self.events()
        variants = [valid[:1], valid[:2], valid[1:], valid + [valid[-1]],
                    [valid[1], valid[0], valid[2]]]
        for index, changes in (
            (0, {"time": 50}), (1, {"time": 51}), (1, {"generation": "old"}),
            (1, {"port": "wrong"}), (1, {"identity": "other"}),
            (2, {"generation": "old"}), (2, {"ok": False}),
            (2, {"product": "other"}), (2, {"slot": "B"}),
            (2, {"mode": "fastbootd"}), (2, {"mode": "Android"}),
            (2, {"mode": ""})):
            v = valid.copy()
            v[index] = dataclasses.replace(v[index], **changes)
            variants.append(v)
        for events in variants:
            with self.subTest(events=events):
                self.assertEqual(self.host(events), "INCONCLUSIVE")
        self.assertEqual(self.host(valid, request=None), "NO_OBSERVED_REQUEST")


if __name__ == "__main__":
    unittest.main(verbosity=2)
