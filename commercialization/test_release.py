import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from commercialization.release import build, gate_status


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path(__file__).with_name("release.preview.json").read_text())

    def test_preview_allowlist_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "site"
            manifest = build(self.config, dest)
            self.assertEqual(manifest["status"], "PREVIEW_ONLY")
            self.assertFalse(manifest["payments_enabled"])
            self.assertFalse(manifest["deployment_performed"])
            self.assertEqual({p.name for p in dest.iterdir()}, {
                "index.html", "pilot-brief.html", "pilot-scope.html",
                "synthetic-evidence.html", "synthetic-evidence.json", "manifest.json"})
            for name, digest in manifest["files_sha256"].items():
                self.assertEqual(hashlib.sha256((dest / name).read_bytes()).hexdigest(), digest)
            page = (dest / "index.html").read_text()
            self.assertIn("PREVIEW ONLY", page)
            self.assertNotIn("mailto:", page)
            self.assertNotIn("href=\"../", page)
            for name in ("pilot-brief.html", "pilot-scope.html", "synthetic-evidence.html"):
                self.assertIn(name, page)
            with self.assertRaises(FileExistsError):
                build(self.config, dest)

    def test_inquiry_blocks_open_gates(self):
        self.config["mode"] = "inquiry"
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "site"
            with self.assertRaises(ValueError):
                build(self.config, dest)
            self.assertFalse(dest.exists())

    def test_review_requires_reference(self):
        self.config["gates"]["offer_review"]["status"] = "reviewed"
        with self.assertRaises(ValueError):
            gate_status(self.config)

    def test_inquiry_still_no_checkout_and_no_private_refs(self):
        self.config["mode"] = "inquiry"
        self.config["public_business_email"] = "pilot@example.invalid"
        for gate in self.config["gates"].values():
            gate.update(status="reviewed", evidence_ref="PRIVATE-TEST-REFERENCE")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "site"
            result = build(self.config, dest)
            self.assertFalse(result["payments_enabled"])
            self.assertIn("mailto:pilot@example.invalid", (dest / "index.html").read_text())
            for p in dest.iterdir():
                self.assertNotIn("PRIVATE-TEST-REFERENCE", p.read_text())

    def test_inquiry_rejects_injected_contact(self):
        self.config["mode"] = "inquiry"
        self.config["public_business_email"] = "bad@example.invalid?body=secret"
        for gate in self.config["gates"].values():
            gate.update(status="reviewed", evidence_ref="test")
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                build(self.config, Path(tmp) / "site")


if __name__ == "__main__":
    unittest.main()
