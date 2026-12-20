import hashlib
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent
names = ("README.md", "example-A.json", "example-B.json", "kit.py", "package.py", "test_kit.py", "qualification.py", "model.py", "summarize.py",
         "test_qualification.py", "test_summarize.py", "runtime.py",
         "test_public_sources.py", "test_runtime.py", "maintenance.py", "test_maintenance.py", "lifecycle.py", "test_lifecycle.py", "timeline.py", "test_timeline.py", "test_full_session.py")
out = root / "oneli-wifi-kit.zip"
with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
    for name in sorted(names):
        info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        archive.writestr(info, (root / name).read_bytes())
digest = hashlib.sha256(out.read_bytes()).hexdigest()
(root / "oneli-wifi-kit.zip.sha256").write_text(f"{digest}  {out.name}\n")
print(digest)
