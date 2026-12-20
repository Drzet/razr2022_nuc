import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import kit

class PublicSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.contents = {n: ("verified-" + n).encode() for n in kit.LOCAL_PUBLIC}
        self.metadata = {n: (len(b), hashlib.sha256(b).hexdigest()) for n, b in self.contents.items()}
        for n, b in self.contents.items():
            self.put("public/" + n, b)
            self.put("public/" + str(kit.PUB / n), b)
        for n in kit.expected_paths("A").values():
            self.put(n, n.encode())
    def tearDown(self):
        self.tmp.cleanup()
    def put(self, rel, content):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
    def mock_git(self, root, args):
        if args[0] == "rev-parse":
            return (kit.REV + "\n").encode()
        return self.contents[args[1].split("/")[-1]]
    def test_both_sources_and_layouts(self):
        with patch.object(kit, "LOCAL_PUBLIC", self.metadata), patch.object(kit, "git_bytes", side_effect=self.mock_git):
            a = kit.make_manifest(self.root, public_source="checkout")
            b = kit.make_manifest(self.root, public_source="local-files")
            self.assertEqual(a["public_source"], "checkout")
            self.assertEqual(b["public_source"], "local-files")
            self.assertNotEqual(a["profiles"]["B"]["amss.bin"]["path"], b["profiles"]["B"]["amss.bin"]["path"])
            self.assertEqual(a["profiles"]["B"]["amss.bin"]["sha256"], b["profiles"]["B"]["amss.bin"]["sha256"])
            self.assertEqual(kit.validate(self.root, a), a)
            self.assertEqual(kit.validate(self.root, b), b)
            legacy = copy.deepcopy(a)
            del legacy["public_source"]
            legacy["schema"] = 1
            self.assertEqual(kit.validate(self.root, legacy), legacy)
    def test_local_files_no_git(self):
        with patch.object(kit, "LOCAL_PUBLIC", self.metadata), patch.object(kit, "git_bytes", side_effect=AssertionError("git used")):
            m = kit.make_manifest(self.root, public_source="local-files")
            self.assertEqual(kit.validate(self.root, m), m)
            result = kit.verify_local_public(self.root)
            self.assertFalse(result["checkout_verified"])
            stage = self.root / "staged"
            result = kit.stage(self.root, m, "B", stage)
            self.assertEqual(result["public_source"], "local-files")
            self.assertEqual((stage / kit.DEST / "amss.bin").read_bytes(), self.contents["amss.bin"])
            self.assertFalse(result["loaded_identity_proven"])
    def test_each_local_artifact_required(self):
        with patch.object(kit, "LOCAL_PUBLIC", self.metadata):
            for name in self.contents:
                with self.subTest(name=name):
                    p = self.root / "public" / name
                    p.unlink()
                    with self.assertRaises(ValueError):
                        kit.verify_local_public(self.root)
                    p.write_bytes(self.contents[name])
    def test_mixed_public_set_even_if_same_size(self):
        with patch.object(kit, "LOCAL_PUBLIC", self.metadata):
            m = kit.make_manifest(self.root, public_source="local-files")
            p = self.root / "public/m3.bin"
            p.write_bytes(b"X" * len(self.contents["m3.bin"]))
            with self.assertRaisesRegex(ValueError, "differs"):
                kit.validate(self.root, m)
    def test_no_checkout_fallback(self):
        with patch.object(kit, "LOCAL_PUBLIC", self.metadata), patch.object(kit, "git_bytes", return_value=b"wrong-revision"):
            with self.assertRaisesRegex(ValueError, "wrong public revision"):
                kit.make_manifest(self.root)
    def test_source_relabel_rejected(self):
        with patch.object(kit, "LOCAL_PUBLIC", self.metadata), patch.object(kit, "git_bytes", side_effect=self.mock_git):
            m = kit.make_manifest(self.root)
            m["public_source"] = "local-files"
            with self.assertRaisesRegex(ValueError, "mixed"):
                kit.validate(self.root, m)
    def test_local_notice_symlink_rejected(self):
        with patch.object(kit, "LOCAL_PUBLIC", self.metadata):
            p = self.root / "public/Notice.txt"
            p.unlink()
            p.symlink_to(self.root / "public" / kit.PUB / "Notice.txt")
            with self.assertRaisesRegex(ValueError, "symlink"):
                kit.verify_local_public(self.root)
