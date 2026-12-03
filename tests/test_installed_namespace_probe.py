"""Validate temporary-wheel construction independently of the repository payload."""
import csv
import io
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools import installed_namespace_probe as probe


class WheelTests(unittest.TestCase):
    def test_deterministic_wheel_and_record(self):
        payload = {"remetheon/__init__.py": b"# canonical\n",
                   probe.OLD + "/__init__.py": b"# compatibility\n"}
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.whl", Path(tmp) / "b.whl"
            self.assertEqual(probe.build_wheel(a, payload), probe.build_wheel(b, payload))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as z:
                record = probe.INFO + "/RECORD"
                rows = list(csv.reader(io.StringIO(z.read(record).decode())))
                self.assertEqual({r[0] for r in rows}, set(z.namelist()))
                for name, digest, size in rows:
                    if name == record:
                        self.assertEqual((digest, size), ("", ""))
                    else:
                        self.assertEqual(digest, probe.record_hash(z.read(name)))
                        self.assertEqual(int(size), len(z.read(name)))

    def test_rejects_path_escape_and_unapproved_roots(self):
        for name in ("remetheon/../escape.py", "/remetheon/file.py",
                     "remetheon//file.py", "remetheon/a\\b.py", "tools/example.py"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                dest = Path(tmp) / "probe.whl"
                with self.assertRaisesRegex(ValueError, "invalid payload member"):
                    probe.build_wheel(dest, {name: b"bad"})
                self.assertFalse(dest.exists())

    def test_empty_payload_and_overwrite_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "probe.whl"
            with self.assertRaisesRegex(ValueError, "empty"):
                probe.build_wheel(dest, {})
            probe.build_wheel(dest, {"remetheon/__init__.py": b""})
            original = dest.read_bytes()
            with self.assertRaises(FileExistsError):
                probe.build_wheel(dest, {"remetheon/__init__.py": b"different"})
            self.assertEqual(dest.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
