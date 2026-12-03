import tempfile
import unittest
from pathlib import Path

from mathos.accessibility.assurance import (
    REQUIREMENTS, assess, contract_review_packet, digest,
)


class AccessibilityAssuranceTests(unittest.TestCase):
    def test_empty_register_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            report = assess("r1", {}, root)
            self.assertEqual(report["coverage_percent"], 0)
            self.assertEqual(report["release_gate"], "blocked")
            self.assertEqual(set(report["gaps"]), set(REQUIREMENTS))

    def test_evidence_integrity_and_release(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "test.txt"
            path.write_bytes(b"redacted test observation")
            item = dict(status="pass", reviewed=True, release="r1",
                        method="keyboard task test", artifact="test.txt",
                        sha256=digest(path.read_bytes()))
            self.assertEqual(assess("r1", {"keyboard": item}, root)["verified"], ["keyboard"])
            self.assertEqual(assess("r2", {"keyboard": item}, root)["verified"], [])
            self.assertEqual(assess("r1", {"keyboard": dict(item, reviewed=False)}, root)["verified"], [])
            path.write_bytes(b"modified")
            self.assertEqual(assess("r1", {"keyboard": item}, root)["verified"], [])

    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "evidence"
            root.mkdir()
            outside = Path(parent) / "outside"
            outside.write_bytes(b"data")
            item = dict(status="pass", reviewed=True, release="r1",
                        method="test", artifact="../outside", sha256=digest(b"data"))
            self.assertEqual(assess("r1", {"keyboard": item}, root)["verified"], [])

    def test_unknown_requirement(self):
        with self.assertRaises(ValueError):
            assess("r1", {"typo": {}}, ".")

    def test_contract_never_signs(self):
        text = "Full terms.\nPayment: $10."
        packet = contract_review_packet(text)
        self.assertEqual(packet["full_text"], text)
        self.assertEqual(len(packet["missing"]), 4)
        self.assertFalse(packet["signed"])
        packet = contract_review_packet(text, electronic_records_disclosed=True,
                                        access_confirmed=True, explicit_intent=True,
                                        retention_available=True)
        self.assertTrue(packet["ready_for_human_review"])
        self.assertFalse(packet["signed"])
        self.assertEqual(packet["legal_validity"], "not_determined")

    def test_reject_empty_contract(self):
        with self.assertRaises(ValueError):
            contract_review_packet(" ")


if __name__ == "__main__":
    unittest.main()
