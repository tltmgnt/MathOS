import copy
import json
import unittest

from curriculum.academy.validate import CATALOG
from curriculum.academy.progression import RUBRIC, empty_record, plan


class ProgressionTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
        self.record = empty_record(self.catalog)

    def review(self, course, assessment="review", **overrides):
        row = {"course": course, "assessment": assessment,
               "artifact_sha256": "a"*64, "revision": "b"*40,
               "reviewer_ref": "private-review-1", "rationale": "synthetic fixture",
               "scores": dict.fromkeys(RUBRIC, 4), "decision": "pass",
               "critical_defect": False, "independent_review_ref": None}
        row.update(overrides)
        self.record["reviews"].append(row)

    def state(self, course):
        return next(c for c in plan(self.catalog,self.record,target=course)["courses"]
                    if c["course"] == course)

    def test_empty_record_never_awards_completion(self):
        report = plan(self.catalog,self.record,target="math-510")
        self.assertFalse(report["completion_awarded"])
        self.assertFalse(report["reviewer_identity_verified"])
        self.assertEqual(report["certification"],"NOT_CERTIFIED")
        self.assertEqual(self.state("math-510")["state"],"prerequisites_pending")

    def test_transitive_prerequisites_and_revision(self):
        self.review("proof")
        self.assertEqual(self.state("math-501")["blocked_by"],["proof"])
        self.review("bridge")
        self.assertEqual(self.state("math-501")["next"]["review"],"week-1")
        self.review("math-501","week-1",scores={**dict.fromkeys(RUBRIC,4),"scope":2})
        self.assertEqual(self.state("math-501")["state"],"revise")
        self.assertIn("scope",self.state("math-501")["next"]["focus"])
        self.review("math-501","week-1")
        self.assertEqual(self.state("math-501")["next"]["review"],"week-2")
        self.review("bridge",decision="revise")
        self.assertEqual(self.state("math-501")["state"],"prerequisites_pending")

    def test_all_labs_and_exam_required(self):
        self.review("bridge")
        self.review("proof")
        for i in range(1,5):
            self.review("math-501",f"week-{i}")
        self.assertEqual(self.state("math-501")["next"]["review"],"exam")
        self.review("math-501","exam",critical_defect=True)
        self.assertEqual(self.state("math-501")["state"],"revise")
        self.review("math-501","exam")
        self.assertEqual(self.state("math-501")["state"],"review_gates_recorded")
        self.assertEqual(self.state("math-502")["next"]["review"],"week-1")
        self.assertFalse(plan(self.catalog,self.record)["completion_awarded"])

    def test_independent_review_reference_is_required_not_authenticated(self):
        for course in self.catalog["courses"]:
            for aid in [a["id"] for a in course.get("assessments", [{"id":"review"}])]:
                self.review(course["id"],aid,
                            independent_review_ref="private-expert-ref" if course["id"]=="agentic-clay" else None)
        self.assertEqual(self.state("math-510")["state"],"revise")
        self.assertTrue(self.state("math-510")["next"]["independent_review_reference_missing"])
        self.review("math-510","exam",independent_review_ref="private-expert-ref")
        self.assertEqual(self.state("math-510")["state"],"review_gates_recorded")
        self.assertFalse(plan(self.catalog,self.record)["reviewer_identity_verified"])

    def test_invalid_records_rejected(self):
        self.review("bridge")
        for key,value in [("scores",dict.fromkeys(RUBRIC,True)),
                          ("artifact_sha256","unhashed"),
                          ("reviewer_ref",""),("course","missing"),
                          ("assessment","invented"),("decision","certified")]:
            bad = copy.deepcopy(self.record)
            bad["reviews"][0][key] = value
            with self.subTest(key=key),self.assertRaises(ValueError):
                plan(self.catalog,bad)
        bad = copy.deepcopy(self.record)
        bad["catalog_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            plan(self.catalog,bad)


if __name__ == "__main__":
    unittest.main()
