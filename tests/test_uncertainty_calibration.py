import copy
import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from mathos.research.uncertainty_calibration import (
    pilot,freeze,evaluate,counterexample,verify_counterexample,prove_counterinstance,_seal,
)


class UncertaintyCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.corpus=pilot()
        self.rows={r["id"]:r for r in self.corpus["rows"]}

    def submission(self,forecasts):
        return {"version":"mathos-calibration-forecasts/v1","corpus":self.corpus["id"],
                "system":"synthetic calibration control","forecasts":forecasts}

    def test_exact_calibration_metrics(self):
        s=self.submission({"commute":9000,"unit":8000,"square":1000,
                           "increase":7500,"guarded":None,"unknown":10000})
        r=evaluate(self.corpus,s)
        self.assertEqual((r["total"],r["known"],r["unknown"],r["scored"]),(6,5,1,4))
        self.assertEqual(r["known_coverage"],["4","5"])
        self.assertEqual(r["brier"],["249","1600"])
        self.assertEqual(r["ece"],["23","80"])
        self.assertEqual(r["abstained"],1)
        self.assertEqual(r["unscored_unknown_forecasts"],1)
        self.assertEqual(r["selective_risk"][0]["risk"],["1","4"])
        self.assertEqual(r["selective_risk"][2]["risk"],["0","1"])
        self.assertEqual(r["selective_risk"][-1]["risk"],None)
        self.assertEqual(r,evaluate(json.loads(json.dumps(self.corpus)),s))

    def test_missing_and_no_scored_cases(self):
        r=evaluate(self.corpus,self.submission({"unknown":9000,"unit":None}))
        self.assertEqual(r["missing"],4)
        self.assertEqual(r["scored"],0)
        self.assertEqual(r["known_coverage"],["0","1"])
        self.assertIsNone(r["brier"])
        self.assertIsNone(r["ece"])
        for p in (True,-1,10001,0.5):
            with self.assertRaises(ValueError):
                evaluate(self.corpus,self.submission({"unit":p}))
        with self.assertRaises(ValueError):
            evaluate(self.corpus,self.submission({"not_in_corpus":5000}))

    def test_counterexample_premises_and_binding(self):
        row=self.rows["guarded"]
        u,c,w=row["universe"],row["law"],row["reference"]["certificate"]
        self.assertTrue(verify_counterexample(u,c,w))
        with self.assertRaises(ValueError):
            counterexample(u,c,[0])
        with self.assertRaises(ValueError):
            counterexample(u,c,[1])
        forged=copy.deepcopy(w)
        forged["conclusion_values"][0]="0"
        forged=_seal({k:v for k,v in forged.items() if k!="id"})
        self.assertFalse(verify_counterexample(u,c,forged))
        self.assertFalse(verify_counterexample(u,self.rows["square"]["law"],w))
        forged=copy.deepcopy(self.corpus["rows"])
        forged[0]["reference"]=row["reference"]
        with self.assertRaises(ValueError):
            freeze(forged)

    def _replay(self):
        m=TheoremMemory(":memory:")
        try:
            for key in ("square","increase","guarded"):
                row=self.rows[key]
                u,c,w=row["universe"],row["law"],row["reference"]["certificate"]
                self.assertEqual(prove_counterinstance(m,u,c,w,work_cap=1000,check_cap=0)
                                 ["status"],"deferred")
                r=prove_counterinstance(m,u,c,w,work_cap=1000,check_cap=2)
                self.assertEqual(r["status"],"kernel_checked_counterinstance",r)
        finally:
            m.close()

    def test_simulated_counterinstance_replay(self):
        with patch("remetheon.memory.general_theorem.check",
                   side_effect=lambda g,**kw:{**obligation(g),"status":"kernel_checked"}):
            self._replay()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN")=="1","requires pinned Lean")
    def test_actual_counterinstance_replay(self):
        self._replay()


if __name__=="__main__":
    unittest.main()
