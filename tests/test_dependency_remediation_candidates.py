import json
import tempfile
import unittest
from pathlib import Path
import zipfile

from tools import dependency_remediation_candidates as c


class CandidateTests(unittest.TestCase):
    def test_reported_target_plan(self):
        plan = c.load_plan()
        self.assertEqual(set(plan["candidates"]), {"pillow", "pip", "setuptools", "wheel"})
        self.assertEqual(c.numeric_release("26.2"), c.numeric_release("26.2.0"))
        with self.assertRaises(ValueError):
            c.numeric_release("26.2rc1")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            plan["candidates"]["pillow"]["target"] = "12.0.0"
            path.write_text(json.dumps(plan))
            with self.assertRaises(ValueError):
                c.load_plan(path)

    def test_candidate_identity_and_no_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "demo-1.2-py3-none-any.whl"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("demo-1.2.dist-info/METADATA",
                           "Metadata-Version: 2.4\nName: demo\nVersion: 1.2\n"
                           "License-Expression: MIT\n\n")
            result = c.inspect_candidate("demo", "1.2.0", folder)
            self.assertEqual(result["license_disposition"], "manual_review_required")
            with self.assertRaises(ValueError):
                c.inspect_candidate("demo", "1.3", folder)
            with self.assertRaises(ValueError):
                c.inspect_candidate("other", "1.2", folder)
            (folder / "extra.txt").write_text("unexpected")
            with self.assertRaises(ValueError):
                c.inspect_candidate("demo", "1.2", folder)


if __name__ == "__main__":
    unittest.main()
