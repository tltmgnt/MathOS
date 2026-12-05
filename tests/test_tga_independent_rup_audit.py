import itertools
import unittest
from tools import tga_independent_rup_audit as r


class IndependentRupTests(unittest.TestCase):
    def test_conflict_and_implicit_empty(self):
        self.assertTrue(r.replay(1,[[1],[-1]],["0"])["verified"])
        self.assertTrue(r.replay(1,[[1],[-1]],[])["implicit_empty"])
        self.assertTrue(r.replay(0,[[]],[])["verified"])

    def test_nontrivial_resolution(self):
        cnf=[[1,2],[1,-2],[-1,2],[-1,-2]]
        result=r.replay(2,cnf,["1 0","d 1 2 0","0"])
        self.assertEqual(result["rup_checks"],2)
        self.assertEqual(result["deletions_ignored"],1)

    def test_reject_invalid_proof(self):
        for cnf,lines in (([[1]],["0"]),([[1]],["-1 0","0"]),
                          ([[1],[-1]],["1"]),([[1]],[]),([[1]],["2 0"])):
            with self.subTest(cnf=cnf,lines=lines):
                with self.assertRaises(ValueError):
                    r.replay(1,cnf,lines)

    def test_budget_exhaustion(self):
        with self.assertRaises(r.ReplayLimit):
            r.replay(1,[[1],[-1]],["0"],max_work=1)

    def test_exhaustive_tiny_soundness(self):
        # Test all subsets of the nine canonical two-variable clauses.
        # Accepted root conflicts must have zero satisfying assignments.
        rows=[list(c) for c in itertools.product((0,1,-1),repeat=2)]
        rows=[[x*(i+1) for i,x in enumerate(c) if x] for c in rows]
        for mask in range(1<<len(rows)):
            cnf=[c for i,c in enumerate(rows) if mask&(1<<i)]
            try:
                r.replay(2,cnf,["0"])
            except ValueError:
                continue
            self.assertFalse(any(all(any(a[abs(l)-1]==(l>0) for l in c)
                                     for c in cnf)
                                 for a in itertools.product((False,True),repeat=2)))


if __name__=="__main__":
    unittest.main()
