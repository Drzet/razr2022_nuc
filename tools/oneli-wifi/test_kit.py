import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import kit

class KitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for profile in kit.VERSIONS:
            for rel in kit.expected_paths(profile).values():
                p = self.root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(rel.encode())
        self.manifest = kit.make_manifest(self.root, True)
    def tearDown(self):
        self.temp.cleanup()
    def test_valid(self):
        self.assertEqual(kit.validate(self.root, self.manifest, True), self.manifest)
    def test_synthetic_rejected(self):
        with self.assertRaisesRegex(ValueError, "synthetic"):
            kit.validate(self.root, self.manifest)
        with self.assertRaisesRegex(ValueError, "synthetic"):
            kit.stage(self.root, self.manifest, "A", self.root / "staged")
    def test_missing(self):
        (self.root / "stock/m3.bin").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            kit.validate(self.root, self.manifest, True)
    def test_corrupt(self):
        (self.root / "stock/amss20.bin").write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "corrupt"):
            kit.validate(self.root, self.manifest, True)
    def test_mixed(self):
        m = copy.deepcopy(self.manifest)
        m["profiles"]["B"]["m3.bin"] = m["profiles"]["A"]["m3.bin"]
        with self.assertRaisesRegex(ValueError, "mixed"):
            kit.validate(self.root, m, True)
    def test_symlink(self):
        p = self.root / "stock/m3.bin"
        p.unlink()
        p.symlink_to(self.root / "stock/amss20.bin")
        with self.assertRaisesRegex(ValueError, "symlink"):
            kit.validate(self.root, self.manifest, True)
    def test_fallback(self):
        base = self.root / "lib/firmware/updates" / kit.DEST
        base.mkdir(parents=True)
        (base / "firmware-2.bin.xz").symlink_to("missing")
        (base / "board-2.bin").write_bytes(b"board")
        result = kit.audit(self.root, "test")
        self.assertTrue(result["ambiguous"])
        self.assertEqual(len(result["candidates"]), 2)
        self.assertFalse(result["live_selection_proven"])
    def test_loaded(self):
        (self.root / "sys/module/ath11k").mkdir(parents=True)
        self.assertTrue(kit.audit(self.root, "test")["ambiguous"])
    def test_stage_and_cleanup_on_error(self):
        m = copy.deepcopy(self.manifest)
        m["synthetic"] = False # stage unit test only; never publish fixture as firmware
        dest = self.root / "stage"
        kit.stage(self.root, m, "A", dest)
        self.assertEqual(kit.sha(dest / kit.DEST / "amss.bin"), m["profiles"]["A"]["amss.bin"]["sha256"])
        with self.assertRaisesRegex(ValueError, "destination"):
            kit.stage(self.root, m, "A", dest)
        with patch("kit.shutil.copyfile", side_effect=OSError("simulated")):
            with self.assertRaises(OSError):
                kit.stage(self.root, m, "B", self.root / "failed")
        self.assertFalse((self.root / "failed").exists())
        self.assertEqual(list(self.root.glob(".oneli-stage-*")), [])
    def ready(self, profile="A"):
        return [{"phase":"preflight","status":"pass","elapsed":0},
                {"phase":"PCIe","status":"pass","elapsed":1},
                {"phase":"MHI","status":"pass","elapsed":2},
                {"phase":"QMI","status":"pass","elapsed":3},
                {"phase":"firmware ready","status":"pass","elapsed":4,"identity":kit.VERSIONS[profile]}]
    def test_success(self):
        e = self.ready() + [
            {"phase":"idle","status":"pass","elapsed":64},
            {"phase":"interface up","status":"pass","elapsed":74},
            {"phase":"scan","status":"skipped","elapsed":74},
            {"phase":"cleanup","status":"pass","elapsed":75}]
        self.assertIsNone(kit.evaluate("A",e)["first_failed_phase"])
    def test_early(self):
        with self.assertRaisesRegex(ValueError, "idle shorter"):
            kit.evaluate("A",self.ready()+[{"phase":"idle","status":"pass","elapsed":63}])
        with self.assertRaisesRegex(ValueError, "before stable"):
            kit.evaluate("A",self.ready()+[{"phase":"scan","status":"pass","elapsed":63}])
    def test_sbl(self):
        e=self.ready()[:2]+[{"phase":"MHI","status":"failure","elapsed":40,"reason":"SBL stall"}]
        self.assertEqual(kit.evaluate("A",e)["first_failed_phase"],"MHI")
    def test_rddm(self):
        e=self.ready()+[{"phase":"idle","status":"pass","elapsed":64},
            {"phase":"interface up","status":"failure","elapsed":65,"reason":"RDDM"},
            {"phase":"cleanup","status":"pass","elapsed":66}]
        self.assertEqual(kit.evaluate("A",e)["first_failed_phase"],"interface up")
        with self.assertRaises(ValueError):
            kit.evaluate("A",e[:-1]+[{"phase":"scan","status":"pass","elapsed":65}])
    def test_timeout(self):
        e=[{"phase":"preflight","status":"pass","elapsed":0},
           {"phase":"PCIe","status":"failure","elapsed":60,"reason":"timeout"}]
        self.assertEqual(kit.evaluate("B",e)["first_failed_phase"],"PCIe")
    def test_identity(self):
        self.assertEqual(kit.evaluate("B",self.ready("A"))["first_failed_phase"],"firmware ready")
    def test_redaction(self):
        with self.assertRaisesRegex(ValueError, "unknown evidence"):
            kit.evaluate("A",[{"phase":"preflight","status":"pass","elapsed":0,"serial":"private"}])
        with self.assertRaisesRegex(ValueError,"unknown reason"):
            kit.evaluate("A",[{"phase":"preflight","status":"failure","elapsed":0,"reason":"secret"}])

if __name__ == "__main__":
    unittest.main()
