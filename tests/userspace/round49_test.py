# SPDX-License-Identifier: GPL-2.0-only
"""Consume the exact accepted Boot summary in the unchanged Round 48 mock."""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import unittest

from round48_model import (BASE, OVERLAY, COMPAT, PREFIX, RELEASE, Session,
                           Observer, Udc, Gadget, HostEvent, fastboot_result)
from round49_consumer import (EvidenceError, StaticExpectation, load_pinned,
                              decode_static, SimulatedIdentity, SimulatedController,
                              apply_identity, apply_controller)

# Independent simulated live observations. Never construct these from the
# producer's static fields. No actual uname, OF, UDC, serial or Fastboot calls.
LIVE = SimulatedIdentity(RELEASE, (BASE, OVERLAY), COMPAT, True, True, True, False)
CONTROLLER = SimulatedController(
    "/soc@0/usb@a600000", b"qcom,sm8450-dwc3\0qcom,snps-dwc3\0",
    b"peripheral\0", 0x0a600000, "dwc3-qcom",
    Observer(True, True, True, "simulated-device-17"))
UDCS = [Udc("simulated-udc", "simulated-device-17")]
ACM = Gadget("simulated-udc", "configured", 7, True)
NONCE = "0123456789abcdef0123456789abcdef"
REPLY = f"{PREFIX} SHELL_RESPONSE {NONCE[::-1]} {RELEASE} 0\n"
MARKER_READ = f"{PREFIX} LIVE_MARKERS {BASE[1].hex()} {OVERLAY[1].hex()}\n"
RAW = None


class Round49(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = RAW
        # Fail before any simulated transition on a wrong/missing producer.
        cls.expected = load_pinned(cls.raw)

    def setUp(self):
        self.s = Session(start=1000)

    def identity(self, observation=LIVE):
        return apply_identity(self.s, 1001, self.expected, observation)

    def controller(self, observation=CONTROLLER, first=UDCS, second=UDCS):
        return apply_controller(self.s, 1002, self.expected, observation, first, second)

    def failure(self, why):
        self.assertIn(f"{PREFIX} STOP {why}", self.s.records)
        self.assertFalse(self.s.shell_ready)
        self.assertNotIn(f"{PREFIX} SHELL_READY", self.s.records)

    def test_exact_input_decodes_expected_bytes(self):
        self.assertIsInstance(self.expected, StaticExpectation)
        self.assertEqual(self.expected.markers, (BASE, OVERLAY))
        self.assertEqual(tuple(len(v) for _, v in self.expected.markers), (23, 20))
        self.assertEqual(self.expected.controller_path, CONTROLLER.path)
        self.assertEqual(self.expected.controller_compatible, CONTROLLER.compatible)
        self.assertEqual(self.expected.controller_dr_mode, CONTROLLER.dr_mode)

    def test_hash_gate_rejects_even_semantically_identical_reformat(self):
        for raw in (b"", self.raw + b"\n", json.dumps(json.loads(self.raw)).encode()):
            with self.subTest(length=len(raw)):
                with self.assertRaisesRegex(EvidenceError, "producer SHA-256"):
                    load_pinned(raw)

    def test_semantic_parser_rejects_invalid_json_and_duplicates(self):
        duplicate = self.raw.replace(b'"bytes": 23,', b'"bytes": 23, "bytes": 23,', 1)
        self.assertNotEqual(duplicate, self.raw)
        for raw, diagnostic in ((b"{", "invalid JSON"), (b"\xff", "invalid JSON"),
                                (duplicate, "duplicate JSON property"),
                                (b'{"x": NaN}', "nonstandard JSON")):
            with self.subTest(raw=raw[:40]):
                with self.assertRaisesRegex(EvidenceError, diagnostic):
                    decode_static(raw)

    def mutated(self, mutate, reason):
        data = json.loads(self.raw)
        mutate(data)
        raw = json.dumps(data).encode()
        # A semantic negative deliberately bypasses the outer hash in the
        # parser unit test only. The consumer entrypoint still rejects it.
        with self.assertRaisesRegex(EvidenceError, reason):
            decode_static(raw)
        with self.assertRaisesRegex(EvidenceError, "producer SHA-256"):
            load_pinned(raw)

    def test_marker_schema_and_missing(self):
        for key in (BASE[0], OVERLAY[0]):
            with self.subTest(key=key):
                self.mutated(lambda d: d["markers"].pop(key), "marker keys")
                self.mutated(lambda d: d["markers"][key].pop("bytes"), "marker fields")
                self.mutated(lambda d: d["markers"][key].update(bytes=True), "marker byte length")
                self.mutated(lambda d: d["markers"][key].update(bytes_hex="not-hex"), "marker hex")

    def test_marker_bytes_and_length(self):
        for key, expected in (BASE, OVERLAY):
            for value in (expected[:-1], expected + b"\0", expected + expected,
                          b"stale\0", b""):
                with self.subTest(key=key, value=value):
                    self.mutated(lambda d: d["markers"][key].update(
                        bytes=len(value), bytes_hex=value.hex()), "marker (value|hex)")
            self.mutated(lambda d: d["markers"][key].update(bytes=1), "marker byte length")

    def test_swapped_producer_markers(self):
        def swap(d):
            m = d["markers"]
            m[BASE[0]], m[OVERLAY[0]] = m[OVERLAY[0]], m[BASE[0]]
        self.mutated(swap, "marker value")

    def test_controller_path_compatible_and_mode(self):
        for key, value, reason in (
                ("controller_path", "/soc@0/usb@b600000", "controller path"),
                ("controller_path", None, "controller path"),
                ("controller_compatible_hex", "zz", "controller hex"),
                ("controller_compatible_hex", b"snps,dwc3\0".hex(), "controller compatible"),
                ("controller_compatible_hex", CONTROLLER.compatible[:-1].hex(), "controller compatible"),
                ("controller_compatible_hex", (CONTROLLER.compatible + b"\0").hex(), "controller compatible"),
                ("controller_dr_mode_hex", b"host\0".hex(), "controller mode"),
                ("controller_dr_mode_hex", "7", "controller mode hex")):
            with self.subTest(key=key, value=value):
                self.mutated(lambda d: d["usb"].update({key: value}), reason)
        self.mutated(lambda d: d["usb"].pop("controller_path"), "controller path")

    def test_static_scope_and_comparison_mismatch(self):
        for mutate, reason in (
                (lambda d: d.update(deployable_images=True), "static scope"),
                (lambda d: d.update(scope="device-tested"), "static scope"),
                (lambda d: d["inputs"].update(kernel_comparison="wrong"), "comparison identity"),
                (lambda d: d["inputs"].update(dtb_sha256="wrong"), "comparison identity"),
                (lambda d: d["serialized"].update(stock_fixed_covered=34), "static coverage"),
                (lambda d: d["tests"].update(passed=21), "producer test count"),
                (lambda d: d["tests"]["cases"][0].update(outcome="fail"), "producer case evidence")):
            with self.subTest(reason=reason):
                self.mutated(mutate, reason)

    def test_ownership_case_must_pass(self):
        def reject(d):
            case = next(c for c in d["tests"]["cases"]
                        if c["name"] == "serialized-pair-usb-ownership")
            case.update(outcome="expected-rejection", reason="fixture failure")
        self.mutated(reject, "producer USB case")

    def test_producer_runtime_claims_rejected(self):
        runtime = json.loads(self.raw)["runtime"]
        for key in runtime:
            with self.subTest(key=key):
                self.mutated(lambda d: d["runtime"].update({key: True}), "unexpected runtime claim")
                self.mutated(lambda d: d["runtime"].pop(key), "unexpected runtime claim")
        self.mutated(lambda d: d["runtime"].update(shell_ready=True), "unexpected runtime claim")

    def test_static_only_cannot_advance_identity_or_controller(self):
        self.assertFalse(self.identity(None))
        self.assertEqual(self.s.stage, "identity")
        self.assertEqual(self.s.records, [])
        self.assertEqual(self.s.requests, [])
        self.assertFalse(self.s.shell_ready)
        self.assertTrue(self.identity())
        records = self.s.records.copy()
        self.assertFalse(self.controller(None))
        self.assertEqual(self.s.stage, "controller")
        self.assertEqual(self.s.records, records)
        self.assertEqual(self.s.requests, [])
        self.assertFalse(self.s.shell_ready)

    def test_wrong_live_release_or_native_markers(self):
        for observation, reason in (
                (replace(LIVE, release=RELEASE + "-stale"), "RELEASE"),
                (replace(LIVE, release=None), "RELEASE"),
                (replace(LIVE, release="wrong", properties=()), "RELEASE"),
                (replace(LIVE, properties=(BASE,)), "PRODUCER_MARKER_MISMATCH"),
                (replace(LIVE, properties=(BASE, BASE, OVERLAY)), "PRODUCER_MARKER_MISMATCH"),
                (replace(LIVE, properties=((BASE[0], OVERLAY[1]), OVERLAY)), "PRODUCER_MARKER_MISMATCH"),
                (replace(LIVE, properties=((BASE[0], BASE[1][:-1]), OVERLAY)), "PRODUCER_MARKER_MISMATCH"),
                (replace(LIVE, root_compatible=b"moto,oneli\0qcom,sm8475\0"), "NATIVE_MARKERS"),
                (replace(LIVE, adapter=True), "PREREQUISITES")):
            with self.subTest(reason=reason, observation=observation):
                self.s = Session(start=1000)
                self.assertFalse(self.identity(observation))
                self.failure(reason)

    def test_mismatched_live_controller(self):
        for change in ({"path": "/wrong"}, {"compatible": b"snps,dwc3\0"},
                       {"dr_mode": b"host\0"}, {"translated_address": 0x0b600000},
                       {"driver": "wrong"}):
            with self.subTest(change=change):
                self.s = Session(start=1000)
                self.assertTrue(self.identity())
                self.assertFalse(self.controller(replace(CONTROLLER, **change)))
                self.failure("PRODUCER_CONTROLLER_MISMATCH")

    def test_static_controller_does_not_prove_binding_or_stability(self):
        for change in ({"integrated": False}, {"bound": False}, {"stable": False}):
            with self.subTest(change=change):
                self.s = Session(start=1000)
                self.assertTrue(self.identity())
                obs = replace(CONTROLLER, observer=replace(CONTROLLER.observer, **change))
                self.assertFalse(self.controller(obs))
                self.failure("CONTROLLER")

    def test_missing_or_mismatched_live_udc(self):
        for first, second, reason in (
                ([], [], "UDC_ABSENT"),
                ([Udc("simulated-udc", CONTROLLER.path)],) * 2 + ("UDC_MISMATCH",),
                (UDCS, [Udc("another-udc", "simulated-device-17")], "UDC_UNSTABLE")):
            with self.subTest(reason=reason):
                self.s = Session(start=1000)
                self.assertTrue(self.identity())
                self.assertFalse(self.controller(first=first, second=second))
                self.failure(reason)

    def test_configured_is_not_shell_and_deadline_unchanged(self):
        self.assertTrue(self.identity())
        self.assertTrue(self.controller())
        self.assertTrue(self.s.gadget(1003, ACM))
        self.assertFalse(self.s.shell_ready)
        self.assertFalse(self.s.tick(1090))
        self.failure("TIMEOUT_CHALLENGE")

    def test_complete_simulated_sequence_and_separate_host_return(self):
        self.assertTrue(self.identity())
        self.assertTrue(self.controller())
        self.assertTrue(self.s.gadget(1003, ACM))
        self.assertTrue(self.s.issue(1004, NONCE))
        self.assertTrue(self.s.reply(1005, REPLY, MARKER_READ))
        self.assertTrue(self.s.shell_ready)
        self.assertTrue(self.s.exit(1006))
        self.assertEqual(self.s.requests, ["bootloader"])
        host = dict(port="simulated-port", identity="simulated-phone", generation="old")
        self.assertEqual(fastboot_result(50, [], **host), "REQUESTED_NOT_CONFIRMED")
        events = [HostEvent("detach", 51, "simulated-port", "simulated-phone", "old"),
                  HostEvent("attach", 52, "simulated-port", "simulated-phone", "new"),
                  HostEvent("protocol", 53, "simulated-port", "simulated-phone", "new",
                            "oneli", "A", "bootloader", True)]
        self.assertEqual(fastboot_result(50, events, **host), "FASTBOOT_RETURN_CONFIRMED")
        events[2] = replace(events[2], mode="fastbootd")
        self.assertEqual(fastboot_result(50, events, **host), "INCONCLUSIVE")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    RAW = args.summary.read_bytes()
    # Report exact pin before running tests; no fallback to embedded JSON.
    load_pinned(RAW)
    print("PINNED_PRODUCER_SHA256", hashlib.sha256(RAW).hexdigest(), flush=True)
    unittest.main(argv=[__file__], verbosity=2)
