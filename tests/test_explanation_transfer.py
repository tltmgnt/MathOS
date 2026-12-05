import copy
import json
from pathlib import Path
import unittest

from remetheon.memory.theorem_memory import _digest
from mathos.research.explanation_transfer import (
    DIMENSIONS, dataset_id, evaluate, prompts, validate,
)

ROOT=Path(__file__).resolve().parents[1]


class ExplanationTransferTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/"docs/portfolio/EXPLANATION_TRANSFER.v1.json").read_text())

    def submission(self,split="test"):
        return {"version":"mathos-explanation-submission/v1",
                "dataset":dataset_id(self.data),"split":split,"system":"oracle fixture",
                "answers":[{"id":r["id"],"status":"answered","answer":r["expected"],
                            "explanation":r["key"]}
                           for r in self.data["items"] if r["split"]==split]}

    def test_frozen_catalog_and_prompt_projection(self):
        validate(self.data)
        self.assertEqual(len(self.data["items"]),12)
        for split in ("dev","test"):
            p=prompts(self.data,split)
            self.assertEqual(len(p["items"]),6)
            self.assertTrue(all("key" not in r and "expected" not in r for r in p["items"]))
            self.assertEqual(sum(r["role"]=="transfer" for r in p["items"]),3)
        self.assertFalse(self.data["provenance"]["independent_held_out"])
        self.assertEqual(dataset_id(self.data),dataset_id(json.loads(json.dumps(self.data))))

    def test_split_integrity(self):
        for change in (
            lambda d:d["items"][1].update(split="test"),
            lambda d:d["items"][1].update(source_id="ET2A"),
            lambda d:d["items"][1].update(prompt=d["items"][0]["prompt"]),
            lambda d:d["items"][1].update(id="ET1A"),
            lambda d:d["provenance"].update(independent_held_out=True),
        ):
            broken=copy.deepcopy(self.data)
            change(broken)
            with self.assertRaises(ValueError):
                validate(broken)

    def test_exact_and_transfer_scoring(self):
        s=self.submission()
        perfect=evaluate(self.data,"test",s)
        self.assertEqual((perfect["correct"],perfect["transfer_pairs_correct"]),(6,3))
        self.assertEqual(perfect["reviewed"],0)
        self.assertIsNone(perfect["rubric_points"])
        s["answers"][0]["answer"]=1  # integer 1 must not match boolean true
        s["answers"][2].update(status="abstained",answer=None,explanation="")
        s["answers"].pop()
        report=evaluate(self.data,"test",s)
        self.assertEqual((report["total"],report["correct"],report["missing"],
                          report["abstained"]),(6,3,1,1))
        self.assertEqual(report["transfer_target_correct"],2)
        self.assertEqual(report["transfer_pairs_correct"],0)
        self.assertFalse(report["independent_held_out"])

    def test_review_is_bound_and_not_automatic(self):
        s=self.submission()
        review={"version":"mathos-explanation-review/v1","dataset":dataset_id(self.data),
                "submission":_digest(s),"reviewer":"test fixture reviewer","scores":[{
                    "id":s["answers"][0]["id"],"ratings":dict.fromkeys(DIMENSIONS,2),
                    "rationale":"Fixture rating; not external assessment."}]}
        result=evaluate(self.data,"test",s,review=review)
        self.assertEqual(result["reviewed"],1)
        self.assertEqual(result["rubric_points"],dict.fromkeys(DIMENSIONS,2))
        self.assertFalse(result["reviewer_authenticated"])
        s["answers"][0]["explanation"]="Changed explanation."
        with self.assertRaises(ValueError):
            evaluate(self.data,"test",s,review=review)

    def test_duplicate_and_wrong_split(self):
        s=self.submission()
        s["answers"].append(copy.deepcopy(s["answers"][0]))
        with self.assertRaises(ValueError):
            evaluate(self.data,"test",s)
        with self.assertRaises(ValueError):
            evaluate(self.data,"dev",self.submission())


if __name__=="__main__":
    unittest.main()
