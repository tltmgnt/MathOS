import copy
import json
from pathlib import Path
import unittest

from mathos.research.roadmap_acceptance import audit, readme_objectives

ROOT = Path(__file__).resolve().parents[1]


class RoadmapAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.register = json.loads((ROOT / "docs/portfolio/ROADMAP_ACCEPTANCE.v1.json")
                                   .read_text(encoding="utf-8"))

    def test_repository_register(self):
        report = audit(self.readme, self.register, root=ROOT)
        self.assertEqual(report["objectives"], len(readme_objectives(self.readme)))
        self.assertEqual(report["readme_checked"],
                         sum(mark for _, mark in readme_objectives(self.readme)))
        self.assertEqual(sum(report["acceptance_counts"].values()), report["objectives"])
        self.assertFalse(report["external_validation_performed"])
        categories=report["categories"]
        self.assertEqual(sum(c["total"] for c in categories.values()),report["objectives"])
        self.assertEqual(sum(c["readme_checked"] for c in categories.values()),report["readme_checked"])
        for category,c in categories.items():
            self.assertEqual(sum(c["acceptance_counts"].values()),c["total"])
            expected=[o["id"] for o in self.register["objectives"]
                      if o["category"]==category and
                      (not o["readme_checked"] or o["acceptance_status"]!="accepted")]
            self.assertEqual(c["remaining_objectives"],expected)

    def test_missing_or_reordered_objective(self):
        broken = copy.deepcopy(self.register)
        broken["objectives"].pop()
        with self.assertRaises(ValueError):
            audit(self.readme, broken)
        broken = copy.deepcopy(self.register)
        broken["objectives"][:2] = reversed(broken["objectives"][:2])
        with self.assertRaises(ValueError):
            audit(self.readme, broken)

    def test_unsupported_acceptance(self):
        broken = copy.deepcopy(self.register)
        obj = broken["objectives"][0]
        obj["acceptance_status"] = "accepted"
        obj["review"] = None
        with self.assertRaises(ValueError):
            audit(self.readme, broken)
        obj["review"] = {"reviewer": "test fixture", "reference": "fixture",
                         "source_sha": broken["baseline_sha"]}
        obj["evidence"] = [{"kind": "source", "reference": "fixture",
                            "source_sha": broken["baseline_sha"], "scope": "test fixture"}]
        with self.assertRaises(ValueError):
            audit(self.readme, broken)

    def test_workflow_arithmetic(self):
        broken = copy.deepcopy(self.register)
        broken["integration"]["observations"][0]["passed"] += 1
        with self.assertRaises(ValueError):
            audit(self.readme, broken)

    def test_recorded_completion_is_not_external_validation(self):
        sha = "a" * 40
        readme = "Title\n## Roadmap\n- [x] Fixture objective\n## Other\n"
        register = {"schema_version": 1, "baseline_sha": sha, "scope": "fixture",
                    "objectives": [{"id": "R01", "title": "Fixture objective",
                        "readme_checked": True, "category": "software",
                        "acceptance": "fixture criterion", "acceptance_status": "accepted",
                        "review": {"reviewer": "fixture", "reference": "fixture", "source_sha": sha},
                        "evidence": [{"kind": "test_report", "reference": "fixture",
                                      "source_sha": sha, "scope": "fixture"}]}],
                    "integration": {"observed_on": "fixture", "scope": "fixture",
                        "observations": [{"pr": 1, "sha": sha, "merged": True, "passed": 1,
                                          "total": 1, "failed": [], "pending": 0}],
                        "blockers": []}}
        result = audit(readme, register)
        self.assertTrue(result["recorded_acceptance_complete"])
        self.assertFalse(result["external_validation_performed"])
        register["integration"]["observations"][0]["merged"] = False
        self.assertFalse(audit(readme, register)["recorded_acceptance_complete"])
        register["integration"]["observations"][0]["merged"] = True
        register["integration"]["blockers"] = ["unresolved fixture"]
        self.assertFalse(audit(readme, register)["recorded_acceptance_complete"])


if __name__ == "__main__":
    unittest.main()
