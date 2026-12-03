import copy
import json
from pathlib import Path
import unittest

from remetheon.memory.theorem_memory import _digest
from mathos.research.roadmap_reassessment import reassess

ROOT=Path(__file__).resolve().parents[1]


class RoadmapReassessmentTests(unittest.TestCase):
    def setUp(self):
        self.readme=(ROOT/"README.md").read_text(encoding="utf-8")
        self.register=json.loads((ROOT/"docs/portfolio/ROADMAP_ACCEPTANCE.v1.json").read_text(encoding="utf-8"))

    def test_repository_gap_report(self):
        original=copy.deepcopy(self.register)
        report=reassess(self.readme,self.register,root=ROOT)
        self.assertEqual(self.register,original)
        self.assertEqual(len(report["objectives"]),len(original["objectives"]))
        self.assertEqual(report["metrics"]["strictly_accepted"],report["structural"]["acceptance_counts"]["accepted"])
        self.assertFalse(report["automatic_promotion"])
        self.assertFalse(report["external_validation_performed"])
        self.assertEqual(report["digest"],_digest({k:v for k,v in report.items() if k!="digest"}))

    def test_source_only_never_counts_as_category_report(self):
        report=reassess(self.readme,self.register)
        for obj,row in zip(self.register["objectives"],report["objectives"]):
            if all(e["kind"]=="source" for e in obj["evidence"]):
                self.assertEqual(row["category_report_entries"],0)
                self.assertIn("category_report_missing",row["gaps"])
            if obj["acceptance_status"]=="blocked":
                self.assertIn("recorded_blocker",row["gaps"])

    def test_invalid_register_fails(self):
        broken=copy.deepcopy(self.register)
        broken["objectives"].pop()
        with self.assertRaises(ValueError):
            reassess(self.readme,broken)


if __name__=="__main__":
    unittest.main()
