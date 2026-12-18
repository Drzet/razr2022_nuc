import io
import zipfile
import unittest
from verify_components import path_ok, entries, zip_data, match, check_id, RELEASE, KERNEL, sha

class TestBoundaries(unittest.TestCase):
    def test_paths(self):
        for name in ("../bad", "/absolute", "a/../b", "./a", "a//b", "a\\b", "."):
            with self.subTest(name=name), self.assertRaises(ValueError):
                path_ok(name)
        self.assertEqual(path_ok("opt/oneli-dp/bin/dp-ready"),"opt/oneli-dp/bin/dp-ready")
    def test_duplicates(self):
        with self.assertRaises(ValueError):
            entries([{"path":"a"},{"path":"a"}])
    def test_corruption(self):
        with self.assertRaises(ValueError):
            match(b"wrong", {"path":"fixture", "bytes":5, "sha256":sha(b"right")})
    def test_identity(self):
        check_id({"release":RELEASE,"kernel":KERNEL})
        for m in ({"release":"older","kernel":KERNEL},{"release":RELEASE,"kernel":"wrong"}):
            with self.assertRaises(ValueError): check_id(m)
    def test_zip_traversal(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b,"w") as z: z.writestr("../outside",b"fixture")
        with self.assertRaises(ValueError): zip_data(b.getvalue())
    def test_zip_special_type(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            i=zipfile.ZipInfo("link")
            i.external_attr = 0o120777 << 16
            z.writestr(i,b"fixture")
        with self.assertRaises(ValueError): zip_data(b.getvalue())
if __name__ == "__main__":
    unittest.main(verbosity=2)
