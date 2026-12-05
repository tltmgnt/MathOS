import tempfile
import unittest
from pathlib import Path
from tools import tga_kernel_batch_audit as a


class BatchAuditTests(unittest.TestCase):
    def test_manifest_exact_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/"fixture").write_bytes(b"evidence")
            manifest=folder/"SHA256SUMS"
            manifest.write_text(a.sha(b"evidence")+"  fixture\n")
            self.assertEqual(a.read_members(folder)["fixture"],b"evidence")
            (folder/"fixture").write_bytes(b"tamper")
            with self.assertRaisesRegex(ValueError,"manifest hash"):
                a.read_members(folder)
            (folder/"fixture").write_bytes(b"evidence")
            (folder/"extra").write_bytes(b"")
            with self.assertRaisesRegex(ValueError,"manifest coverage"):
                a.read_members(folder)
            (folder/"extra").unlink()
            manifest.write_text(manifest.read_text()*2)
            with self.assertRaisesRegex(ValueError,"manifest duplicate"):
                a.read_members(folder)

    def test_incomplete_and_missing_members(self):
        with self.assertRaisesRegex(ValueError,"incomplete batch"):
            a.audit_batch({"incomplete.json":b"{}"},"smoke",[],{}, {},{}, {})
        with self.assertRaisesRegex(ValueError,"missing batch member"):
            a.audit_batch({},"smoke",[],{}, {},{}, {})


if __name__=="__main__":
    unittest.main()
