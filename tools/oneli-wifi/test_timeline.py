import json
import unittest
import kit
import qualification as q
import timeline as t

BDF = "0000:01:00.0"
ORIGIN = 100

def row(message, elapsed, bdf=BDF):
    return json.dumps({"MESSAGE": "ath11k_pci " + bdf + ": " + message,
                       "__MONOTONIC_TIMESTAMP": str(int((ORIGIN + elapsed) * 1_000_000))})

def version(profile):
    return "fw_version 0x123 fw_build_timestamp fixture fw_build_id " + kit.VERSIONS[profile]

def report(profile, fail=False, extra=None):
    messages = [row(t.MISSION, 1), row(version(profile), 2), row(t.READY, 3)]
    if fail:
        messages.append(row(t.RDDM, 65.8))
    if extra:
        messages.extend(extra)
    return {"driver_registration_observed": True, "trace_evidence": t.parse_journal("\n".join(messages).encode(), BDF, ORIGIN, ORIGIN+80),
            "observation_times": {"idle_start": 4, "idle_end": 64, "up_start": 65,
                                  "up_end": None if fail else 75, "owner_end": 66 if fail else 75},
            "status": "diagnostic marker; review required" if fail else "ordinary-use observation complete",
            "phase_evidence": {"idle": "pass", "interface up": "unknown" if fail else "pass"},
            "ordinary_evidence": {"association_observed": not fail}}

class TimelineTests(unittest.TestCase):
    def test_valid_ordered_comparison_with_scoped_rddm(self):
        a = t.build("A", report("A", fail=True), True, 82, True)
        b = t.build("B", report("B"), True, 82, True)
        result = q.compare(a, b)
        self.assertIn("different observed", result["verdict"])
        self.assertEqual(result["activation_evidence"]["A"], "activation failure; RDDM reported")
        self.assertEqual(result["activation_evidence"]["B"], "stable activation observed")
        self.assertNotIn(BDF, json.dumps(a))

    def test_generic_marker_not_confirmed_rddm(self):
        r = report("A", fail=True)
        r["trace_evidence"]["RDDM"] = []
        a = t.build("A", r, True, 82, True)
        self.assertEqual(kit.evaluate("A", a)["phases"]["interface up"]["status"], "unknown")
        self.assertTrue(q.compare(a, t.build("B", report("B"),True,82,True))["verdict"].startswith("inconclusive"))

    def test_missing_positive_mhi_prevents_promotion(self):
        r = report("A", fail=True)
        r["trace_evidence"]["MHI"] = None
        a = t.build("A", r, True, 82, True)
        evaluated = kit.evaluate("A", a)
        self.assertEqual(evaluated["phases"]["firmware ready"]["status"], "unknown")
        self.assertEqual(evaluated["phases"]["idle"]["status"], "unknown")
        self.assertEqual(evaluated["phases"]["interface up"]["status"], "unknown")

    def test_wrong_device_stale_or_negative_message_ignored(self):
        raw = "\n".join([row(t.RDDM, 4, "0000:02:00.0"), row(t.RDDM, -1),
                         row("no " + t.RDDM, 5), row(t.MISSION, 1),
                         row(version("B"), 2), row(t.READY, 3)]).encode()
        result = t.parse_journal(raw, BDF, ORIGIN, ORIGIN+10)
        self.assertEqual(result["RDDM"], [])
        self.assertEqual(result["identity"], kit.VERSIONS["B"])
        self.assertNotIn(BDF, json.dumps(result))

    def test_later_rddm_is_not_activation_failure(self):
        r = report("B", extra=[row(t.RDDM, 79)])
        result = kit.evaluate("B", t.build("B", r, True, 82, True))
        self.assertEqual(result["phases"]["interface up"]["status"], "pass")

    def test_rddm_before_observed_activation_not_attributed(self):
        r = report("A", fail=True)
        r["trace_evidence"]["RDDM"] = [10]
        result = kit.evaluate("A", t.build("A", r, True, 82, True))
        self.assertEqual(result["phases"]["interface up"]["status"], "unknown")

    def test_identity_ambiguity(self):
        r = report("B", extra=[row(version("A"), 5)])
        result = kit.evaluate("B", t.build("B", r, True, 82, True))
        self.assertEqual(result["firmware_identity"], "unknown")
        self.assertEqual(result["phases"]["idle"]["status"], "unknown")

    def test_ready_after_idle_start_is_inconclusive(self):
        r = report("B")
        r["trace_evidence"]["firmware ready"] = 5
        result = kit.evaluate("B", t.build("B", r, True, 82, True))
        self.assertEqual(result["phases"]["idle"]["status"], "unknown")

    def test_no_registration_timeline_valid(self):
        events = t.build("B", None, False, 5, False)
        result = kit.evaluate("B", events)
        self.assertEqual(result["phases"]["preflight"]["status"], "unknown")
        self.assertEqual(result["phases"]["cleanup"]["status"], "failure")

    def test_wrong_identity_no_following_operations(self):
        r = report("A")
        r["trace_evidence"]["identity"] = kit.VERSIONS["B"]
        events = t.build("A", r, True, 82, True)
        self.assertEqual(events[-2]["reason"], "identity mismatch")
        self.assertEqual(events[-1]["phase"], "cleanup")
