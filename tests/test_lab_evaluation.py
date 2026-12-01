import copy
import json
from pathlib import Path
import unittest

from mathos.research import domain_router
from mathos.research.lab_evaluation import (
    freeze, run, invoke, validate_plan, ARMS,
)

ROOT=Path(__file__).resolve().parents[1]
SHA="a"*40


class LabEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.plan=json.loads((ROOT/"docs/portfolio/LAB_PLAN.v1.json").read_text())
        self.rows=[{"id":str(n),"obligation":domain_router.request("prime.count",{"n":n}),
                    "expected":v} for n,v in [(10,4),(20,8),(30,10)]]

    def test_frozen_inputs(self):
        frozen=freeze(self.plan,self.rows,SHA)
        self.assertEqual(frozen,freeze(copy.deepcopy(self.plan),self.rows,SHA))
        def no_run(*args):
            self.fail("must not execute changed inputs")
        for rows,sha in [(self.rows[::-1],SHA),(self.rows,"b"*40)]:
            with self.assertRaises(ValueError):
                run(frozen,rows,source_sha=sha,runner=no_run)
        with self.assertRaises(ValueError):
            freeze(self.plan,self.rows+[self.rows[0]],SHA)
        broken=copy.deepcopy(self.plan)
        broken["scope"]="external_candidate"
        with self.assertRaises(ValueError):
            validate_plan(broken)

    def test_all_failures_retained_and_matched_budgets(self):
        frozen=freeze(self.plan,self.rows,SHA)
        seen=[]
        def worker(body,arm,budget,sha):
            self.assertNotIn("expected",body)
            self.assertEqual(budget,self.plan["budget"])
            self.assertEqual(sha,SHA)
            n=body["arguments"]["n"]
            seen.append((n,arm))
            status,observation=(
                ("resolved",4) if n==10 else
                ("timeout",None) if n==20 and arm==ARMS[0] else
                ("resolved",8) if n==20 else
                ("error",None) if arm==ARMS[0] else ("resolved",-1))
            return {"status":status,"observation":observation,"elapsed_wall_ns":10}
        report=run(frozen,self.rows,source_sha=SHA,runner=worker)
        self.assertEqual(len(seen),6)
        self.assertEqual(seen[:4],[(10,ARMS[0]),(10,ARMS[1]),(20,ARMS[1]),(20,ARMS[0])])
        self.assertEqual(report["summary"][ARMS[0]]["outcome_counts"],
                         {"matched":1,"timeout":1,"error":1})
        self.assertEqual(report["summary"][ARMS[1]]["outcome_counts"],{"matched":2,"mismatch":1})
        self.assertEqual(report["paired_match_difference"],{"numerator":1,"denominator":3})
        self.assertEqual(report["discordant_cases"],["20"])
        self.assertIsNone(report["preparation"]["seconds"])
        self.assertFalse(report["independent_held_out_verified"])
        self.assertFalse(report["registration_authenticated"])

    def test_real_prime_worker(self):
        for arm in ARMS:
            result=invoke(self.rows[0]["obligation"],arm,self.plan["budget"],SHA)
            self.assertEqual(result["status"],"resolved",result)
            self.assertEqual(result["observation"],4)
            self.assertEqual(result["usage"]["checker_calls"],1)


if __name__=="__main__":
    unittest.main()
