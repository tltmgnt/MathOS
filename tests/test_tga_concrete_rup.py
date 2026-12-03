import unittest
from tools import tga_concrete_rup as r


class ConcreteRupTests(unittest.TestCase):
    def test_nontrivial_addition(self):
        cnf=[[1,2],[1,-2],[-1,2],[-1,-2]]
        packet=r.witnesses(2,cnf,["1 0","d 1 2 0","0"])
        self.assertEqual(len(packet["additions"]),2)
        self.assertEqual(packet["deletions_ignored"],1)
        self.assertEqual(packet["finish"][-1][0],"conflict")
        source=r.translate(2,cnf,packet)
        self.assertIn("checkRUP db0 row4 trace0 = true := by decide",source)
        self.assertIn("checkUP db2 [] finish = true := by decide",source)
        self.assertNotIn("native_decide",source)

    def test_reject_invalid_and_truncated(self):
        for proof in (["0"],["-1 0"],["1"],[]):
            with self.subTest(proof=proof):
                with self.assertRaises(ValueError):
                    r.witnesses(1,[[1]],proof)

    def test_tautology_and_duplicate_literals(self):
        packet=r.witnesses(1,[[1,1],[-1]],["1 -1 0"])
        self.assertEqual(packet["additions"][0]["trace"][0][0],"clash")
        self.assertEqual(packet["finish"],[["unit",0,1],["conflict",1]])


if __name__=="__main__":
    unittest.main()
