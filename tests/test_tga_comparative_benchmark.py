import unittest
from unittest.mock import patch
from tools import tga_comparative_benchmark as b


class ComparativeBenchmarkTests(unittest.TestCase):
    def test_actual_solver_and_certificates(self):
        for cnf,expected in (([],"SAT"),([[]],"UNSAT"),([[1],[-1]],"UNSAT"),
                             ([[1,2],[-1,2]],"SAT")):
            row=b.evaluate("fixture","test",2,cnf,expected)
            for name in ("candidate","glucose4"):
                self.assertTrue(row[name]["verified"])
                self.assertEqual(row[name]["decision"],expected)

    def test_work_exhaustion_is_not_unsat(self):
        with patch.object(b,"CANDIDATE_LIMITS",b.c.Limits(max_work=1)):
            result=b.candidate(2,[[1,2],[-1,-2]])
        self.assertEqual(result["decision"],"UNKNOWN")
        self.assertFalse(result["verified"])

    def test_bad_reference_fails(self):
        with self.assertRaisesRegex(ValueError,"reference"):
            b.evaluate("fixture","test",1,[[1]],"UNSAT")

    def test_uncredited_report(self):
        rows=[{"group":"test","expected":"SAT",
              "candidate":{"decision":"SAT","verified":False,"search_ns":1},
              "glucose4":{"decision":"SAT","verified":True,"search_ns":2}}]
        result=b.summarize(rows)["test"]
        self.assertEqual(result["candidate"]["uncredited"],1)
        self.assertEqual(result["candidate"]["verified_sat"],0)
        self.assertEqual(result["glucose4"]["verified_sat"],1)


if __name__=="__main__":
    unittest.main()
