import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from commercialization.funding_release import rehearse


class FundingReleaseTests(unittest.TestCase):
    def test_replay_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a", Path(tmp) / "b"
            first, second = rehearse(a), rehearse(b)
            self.assertEqual(first, second)
            self.assertEqual(first["status"], "SYNTHETIC_REHEARSAL_ONLY")
            self.assertFalse(first["verified_revenue"])
            for name, digest in first["outputs_sha256"].items():
                self.assertEqual(hashlib.sha256((a / name).read_bytes()).hexdigest(), digest)
            pending = json.loads((a / "pending-review.json").read_text())
            complete = json.loads((a / "synthetic-review.json").read_text())
            self.assertFalse(pending["review_complete"])
            self.assertTrue(complete["review_complete"])
            self.assertFalse(complete["spending_authorized"])
            self.assertFalse(complete["workflow_changes_authorized"])
            with self.assertRaises(FileExistsError):
                rehearse(a)


if __name__ == "__main__":
    unittest.main()
