import unittest
from unittest.mock import patch
from tools import tga_search_portfolio as p


class PortfolioTests(unittest.TestCase):
    def test_verified_first_does_not_fallback(self):
        with patch.object(p.b,"comparator",side_effect=AssertionError("unexpected fallback")):
            row=p.portfolio(1,[[1]])
        self.assertEqual(row["stage"],"TGA")
        self.assertTrue(row["final"]["verified"])

    def test_actual_exhaustion_fallback(self):
        for cnf,expected in (([[1,2]],"SAT"),([[1],[-1]],"UNSAT")):
            row=p.portfolio(2,cnf,limits=p.c.Limits(max_work=1))
            self.assertEqual(row["first"]["decision"],"UNKNOWN")
            self.assertEqual(row["stage"],"GLUCOSE4")
            self.assertEqual(row["final"]["decision"],expected)
            self.assertTrue(row["final"]["verified"])

    def test_second_unsat_replay_required(self):
        from tools import tga_independent_rup_audit as rup
        result=p.portfolio(1,[[1],[-1]],limits=p.c.Limits(max_work=1))
        self.assertTrue(result["independent_rup_replay"]["verified"])
        with patch.object(p.rup,"replay",side_effect=rup.ReplayLimit("audit limit")):
            with self.assertRaises(rup.ReplayLimit):
                p.portfolio(1,[[1],[-1]],limits=p.c.Limits(max_work=1))

    def test_invalid_certificate_is_not_resource_failure(self):
        with patch.object(p.b,"candidate",side_effect=ValueError("invalid proof")), \
             patch.object(p.b,"comparator",side_effect=AssertionError("must not fallback")):
            with self.assertRaisesRegex(ValueError,"invalid proof"):
                p.portfolio(1,[[1]])

    def test_unclassified_failure_rejected(self):
        with patch.object(p.b,"candidate",return_value={"decision":"UNKNOWN","verified":False,"reason":"other"}):
            with self.assertRaisesRegex(ValueError,"unclassified"):
                p.portfolio(1,[[1]])

    def test_wrong_formula_binding(self):
        fixture=("fixture","test",1,[[1]],"SAT",{})
        row={"case":"fixture","group":"test","n":1,"clauses":[[-1]],
             "cnf_sha256":p.c.digest([[-1]]),"expected":"SAT"}
        with self.assertRaisesRegex(ValueError,"baseline input mismatch"):
            p.evaluate(fixture,row)


if __name__=="__main__":
    unittest.main()
