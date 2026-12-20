import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import kit
import model
import qualification as q


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.manifest = {"profiles": {"A": {}, "B": {}}}
        for profile in kit.VERSIONS:
            for name in kit.NAMES:
                data = self.data(profile, name)
                self.manifest["profiles"][profile][name] = {
                    "sha256": hashlib.sha256(data).hexdigest()}
        self.populate("lib/firmware", "base", "A")

    def tearDown(self):
        self.tmp.cleanup()

    def data(self, profile, name):
        return ((profile if name in kit.NAMES[:2] else "common") + ":" + name).encode()

    def put(self, root, relative, data):
        p = self.root / root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def populate(self, root, selector, profile):
        for n in kit.NAMES:
            rel = kit.DEST if n == "board.bin" or selector == "base" else kit.DEST / selector
            self.put(root, rel / n, self.data(profile, n))

    def predict(self, profile="A", selector="base", custom=None):
        return q.predict(self.root, "rel", custom, selector, profile, self.manifest)

    def test_clear_raw(self):
        r = self.predict()
        self.assertTrue(r["prediction_clear"])
        self.assertFalse(r["loaded_identity_proven"])

    def test_custom_precedes_updates(self):
        self.populate("alternative", "base", "B")
        self.populate("lib/firmware/updates/rel", "base", "A")
        r = self.predict("B", custom="/alternative")
        self.assertTrue(r["prediction_clear"])
        self.assertEqual(r["files"]["amss.bin"]["first_candidate"]["root"], "custom")

    def test_unexpected_fallback(self):
        self.assertFalse(self.predict("B")["prediction_clear"])

    def test_release_order(self):
        self.populate("lib/firmware/updates", "base", "B")
        self.populate("lib/firmware/rel", "base", "A")
        self.assertTrue(self.predict("B")["prediction_clear"])
        self.populate("lib/firmware/updates/rel", "base", "A")
        self.assertTrue(self.predict("A")["prediction_clear"])

    def test_raw_search_precedes_compressed(self):
        self.put("alternative", kit.DEST / "amss.bin.zst", b"unverified")
        r = self.predict(custom="/alternative")
        self.assertTrue(r["prediction_clear"])
        self.assertEqual(r["files"]["amss.bin"]["first_candidate"]["compression"], "raw")

    def test_compressed_only_inconclusive(self):
        (self.root / "lib/firmware" / kit.DEST / "amss.bin").unlink()
        self.put("alternative", kit.DEST / "amss.bin.zst", b"unverified")
        self.assertFalse(self.predict(custom="/alternative")["prediction_clear"])

    def test_api2_in_lower_root_blocks(self):
        self.populate("alternative", "base", "B")
        self.put("lib/firmware", kit.DEST / "firmware-2.bin", b"opaque")
        self.assertIn("firmware-2.bin: alternate API present",
                      self.predict("B", custom="/alternative")["blockers"])

    def test_board_api2_in_base_blocks_variant(self):
        self.populate("alternative", "nfa765", "B")
        self.put("lib/firmware", kit.DEST / "board-2.bin", b"opaque")
        r = self.predict("B", "nfa765", "/alternative")
        self.assertIn("board-2.bin: alternate API present", r["blockers"])

    def test_variant_preserves_board_and_moves_regdb(self):
        self.populate("alternative", "nfa765", "B")
        r = self.predict("B", "nfa765", "/alternative")
        self.assertTrue(r["prediction_clear"])
        self.assertEqual(r["files"]["board.bin"]["first_candidate"]["relative"],
                         str(kit.DEST / "board.bin"))
        self.assertEqual(r["files"]["regdb.bin"]["first_candidate"]["relative"],
                         str(kit.DEST / "nfa765/regdb.bin"))

    def test_wrong_regdb(self):
        self.populate("alternative", "nfa765", "B")
        self.put("alternative", kit.DEST / "nfa765/regdb.bin", b"wrong")
        self.assertFalse(self.predict("B", "nfa765", "/alternative")["prediction_clear"])

    def test_missing_file(self):
        (self.root / "lib/firmware" / kit.DEST / "m3.bin").unlink()
        self.assertIn("m3.bin: missing", self.predict()["blockers"])

    def test_broken_symlink(self):
        p = self.root / "lib/firmware" / kit.DEST / "m3.bin"
        p.unlink()
        p.symlink_to("absent")
        self.assertFalse(self.predict()["prediction_clear"])

    def test_internal_symlink(self):
        p = self.root / "lib/firmware" / kit.DEST / "m3.bin"
        p.rename(p.with_name("pair.bin"))
        p.symlink_to("pair.bin")
        self.assertTrue(self.predict()["prediction_clear"])

    def test_escape_symlink(self):
        p = self.root / "lib/firmware" / kit.DEST / "m3.bin"
        p.unlink()
        p.symlink_to("/etc/passwd")
        r = self.predict()
        self.assertFalse(r["prediction_clear"])
        self.assertNotIn("/etc/passwd", json.dumps(r))


class ModelTests(unittest.TestCase):
    def test_each_scenario_both_profiles(self):
        expected = {"success": None, "missing": "preflight", "fallback": "preflight",
                    "early activation": "idle", "SBL stall": "MHI",
                    "RDDM": "interface up", "timeout": "MHI",
                    "interruption": "idle", "restoration failure": "cleanup"}
        for profile in kit.VERSIONS:
            for name, phase in expected.items():
                with self.subTest(profile=profile, scenario=name):
                    r = model.scenario(profile, name, optional=True)
                    self.assertTrue(r["synthetic"])
                    self.assertTrue(r["wired_preserved"])
                    self.assertEqual(r["restored"], name != "restoration failure")
                    self.assertEqual(r["evaluation"]["first_failed_phase"], phase)
                    if phase and phase != "cleanup":
                        self.assertNotIn("mock scan", r["actions"])
                        self.assertNotIn("mock association", r["actions"])
                        self.assertNotIn("mock coexistence", r["actions"])
                    self.assertEqual(r["events"][-1]["phase"], "cleanup")

    def test_optional_skipped_default(self):
        r = model.scenario("B", "success")
        for phase in ("scan", "association", "traffic", "coexistence"):
            self.assertEqual(r["evaluation"]["phases"][phase]["status"], "skipped")

    def test_safe_comparison_outcomes(self):
        a = model.scenario("A", "RDDM")["events"]
        b = model.scenario("B", "success")["events"]
        self.assertIn("different observed", q.compare(a, b)["verdict"])
        b = model.scenario("B", "SBL stall")["events"]
        self.assertIn("different failure phases", q.compare(a, b)["verdict"])
        b = model.scenario("B", "RDDM")["events"]
        self.assertIn("both failed", q.compare(a, b)["verdict"])
        b = model.scenario("B", "fallback")["events"]
        self.assertIn("inconclusive", q.compare(a, b)["verdict"])
        b = model.scenario("B", "restoration failure")["events"]
        self.assertIn("inconclusive", q.compare(a, b)["verdict"])

    def test_control_stable(self):
        a = model.scenario("A", "success")["events"]
        b = model.scenario("B", "success")["events"]
        self.assertIn("control stable", q.compare(a, b)["verdict"])

    def test_no_raw_log_fields(self):
        a = model.scenario("A", "success")["events"]
        b = model.scenario("B", "success")["events"]
        a[0]["raw"] = "private"
        with self.assertRaises(ValueError):
            q.compare(a, b)


class PublicProvenanceTests(unittest.TestCase):
    def test_notice_required_and_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "public"
            variant = repo / kit.PUB
            variant.mkdir(parents=True)
            data = {name: name.encode() for name in (*kit.NAMES[:2], "Notice.txt")}
            for name, contents in data.items():
                (variant / name).write_bytes(contents)
            def git_bytes(root, args):
                if args[0] == "rev-parse":
                    return (kit.REV + "\n").encode()
                return data[args[1].split("/")[-1]]
            with patch.object(kit, "git_bytes", side_effect=git_bytes):
                r = kit.verify_public(root)
                self.assertEqual(set(r["files"]), set(data))
                self.assertTrue(r["licence_review_required"])
                (variant / "Notice.txt").write_text("changed")
                with self.assertRaisesRegex(ValueError, "differs"):
                    kit.verify_public(root)
                (variant / "Notice.txt").unlink()
                with self.assertRaisesRegex(ValueError, "missing"):
                    kit.verify_public(root)


if __name__ == "__main__":
    unittest.main()


class ComparisonRegressionTests(unittest.TestCase):
    def test_incomplete_activation_failure_is_inconclusive(self):
        events = [{"phase": "preflight", "status": "pass", "elapsed": 0},
                  {"phase": "interface up", "status": "failure", "elapsed": 1},
                  {"phase": "cleanup", "status": "pass", "elapsed": 2}]
        result = q.compare(events, events)
        self.assertTrue(result["verdict"].startswith("inconclusive"))
        self.assertEqual(result["activation_evidence"], {"A": "inconclusive", "B": "inconclusive"})

    def test_matching_identity_without_idle_still_inconclusive(self):
        a = model.scenario("A", "RDDM")["events"]
        b = [e for e in model.scenario("B", "RDDM")["events"] if e["phase"] != "idle"]
        result = q.compare(a, b)
        self.assertTrue(result["verdict"].startswith("inconclusive"))
        self.assertEqual(result["activation_evidence"]["B"], "inconclusive")

    def test_activation_failure_is_not_automatically_rddm(self):
        a = model.scenario("A", "RDDM")["events"]
        b = model.scenario("B", "RDDM")["events"]
        for e in b:
            if e["phase"] == "interface up":
                e["reason"] = "timeout"
        result = q.compare(a, b)
        self.assertIn("both failed at activation", result["verdict"])
        self.assertEqual(result["activation_evidence"]["A"], "activation failure; RDDM reported")
        self.assertEqual(result["activation_evidence"]["B"], "activation failure; RDDM unverified")

    def test_alternate_early_failure_is_inconclusive(self):
        result = q.compare(model.scenario("A","RDDM")["events"],
                           model.scenario("B","SBL stall")["events"])
        self.assertTrue(result["verdict"].startswith("inconclusive"))
        self.assertIn("different failure phases", result["verdict"])
