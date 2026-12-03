"""Regression checks for the strict paired evidence comparator."""
from copy import deepcopy
import unittest

from tools import namespace_execution_equivalence as eq


def fixture():
    source = {"rows": [{"plans": [{"elapsed_ns": 10, "proof": {"model": [1]}}]}],
              "manifest_sha256": "fixed"}
    scheduler = {"source_sha256": eq.digest(source),
                 "rows": [{"baseline": {"elapsed_ns": 20, "decision": "sat"},
                           "learned": {"elapsed_ns": 30, "decision": "sat"}}],
                 "summary": {"arms": {"baseline": {"elapsed_ns": 20},
                                       "learned": {"elapsed_ns": 30}}}}
    failures = {"source_sha256": eq.digest(source), "scheduler_sha256": eq.digest(scheduler),
                "evaluation": [{"proof": {"steps": [1, 2]}, "status": "refuted"}]}
    return [source, scheduler, failures]


def relink(pipeline):
    source, scheduler, failures = pipeline
    scheduler["source_sha256"] = eq.digest(source)
    failures["source_sha256"] = eq.digest(source)
    failures["scheduler_sha256"] = eq.digest(scheduler)


class PairedEvidenceTests(unittest.TestCase):
    def test_only_reviewed_timing_and_verified_links_may_differ(self):
        left, right = fixture(), fixture()
        right[0]["rows"][0]["plans"][0]["elapsed_ns"] = 123
        right[1]["rows"][0]["baseline"]["elapsed_ns"] = 456
        right[1]["summary"]["arms"]["baseline"]["elapsed_ns"] = 456
        relink(right)
        original = deepcopy(right)
        result = eq.compare(left, right)
        self.assertEqual(result["elapsed_fields_per_pipeline"], 5)
        self.assertEqual(result["verified_rebound_links_per_pipeline"], 3)
        self.assertEqual(len(result["files"]), 3)
        self.assertEqual(right, original)

    def test_stale_digest_rejected_before_normalizing(self):
        left, right = fixture(), fixture()
        right[0]["rows"][0]["plans"][0]["elapsed_ns"] = 99
        with self.assertRaisesRegex(ValueError, "scheduler source digest"):
            eq.compare(left, right)

    def test_failure_digest_rejected(self):
        right = fixture()
        right[2]["scheduler_sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "failure scheduler digest"):
            eq.compare(fixture(), right)

    def test_proof_mutation_rejected(self):
        right = fixture()
        right[2]["evaluation"][0]["proof"]["steps"][0] = 99
        with self.assertRaisesRegex(ValueError, "nonvolatile evidence mismatch"):
            eq.compare(fixture(), right)

    def test_unreviewed_elapsed_field_is_not_ignored(self):
        right = fixture()
        right[2]["evaluation"][0]["proof"]["elapsed_ns"] = 99
        with self.assertRaisesRegex(ValueError, "nonvolatile evidence mismatch"):
            eq.compare(fixture(), right)

    def test_invalid_elapsed_rejected(self):
        for value in (True, -1, 0.5):
            with self.subTest(value=value):
                right = fixture()
                right[0]["rows"][0]["plans"][0]["elapsed_ns"] = value
                relink(right)
                with self.assertRaisesRegex(ValueError, "invalid elapsed observation"):
                    eq.compare(fixture(), right)

    def test_decision_type_and_manifest_change_rejected(self):
        for value in (True, "unknown"):
            right = fixture()
            right[1]["rows"][0]["baseline"]["decision"] = value
            relink(right)
            with self.assertRaisesRegex(ValueError, "nonvolatile evidence mismatch"):
                eq.compare(fixture(), right)
        right = fixture()
        right[0]["manifest_sha256"] = "different"
        relink(right)
        with self.assertRaisesRegex(ValueError, "nonvolatile evidence mismatch"):
            eq.compare(fixture(), right)


if __name__ == "__main__":
    unittest.main()
