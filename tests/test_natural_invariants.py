import copy
import os
import unittest

from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure
from mathos.research import natural_invariants as n
from remetheon.memory.mathlib_adapter import contract


class NaturalInvariantTests(unittest.TestCase):
    def test_synthesis_nontrivial_weight_and_budget(self):
        A = [[0,2],[0,0]]
        b = [0,0]
        found = list(n.candidates(A,b,max_weight=2,budget=8))
        self.assertIn([1,2],[c["weights"] for c in found])
        self.assertNotIn([1,1],[c["weights"] for c in found])
        self.assertEqual(list(n.candidates(A,b,max_weight=2,budget=0)),[])
        self.assertEqual(list(n.candidates([[2]],[1],max_weight=4,budget=4)),[])

    def test_exact_certificate_and_universal_graph(self):
        A,b,w = [[0,2],[0,0]],[0,0],[1,2]
        c = n.certificate(A,b,w)
        self.assertTrue(n.verify(A,b,w,c))
        g = n.step_goal(A,b,w,c)
        self.assertIn("∀",contract(g)["goal"])
        bad = copy.deepcopy(c)
        bad["columns"][1] = 0
        self.assertFalse(n.verify(A,b,w,bad))
        with self.assertRaises(ValueError):
            n.step_goal(A,b,w,bad)
        with self.assertRaises(ValueError):
            n.certificate([[1]],[1],[1])
        with self.assertRaises(ValueError):
            n.certificate([[1]],[0],[0])

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_kernel_full_update(self):
        A,b,w = [[0,2],[0,0]],[0,0],[1,2]
        c = n.certificate(A,b,w)
        m = TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"],timeout=60)
        try:
            try:
                packet = n.prove(m,A,b,w,c)
            except ReplayFailure as exc:
                self.fail(str(exc.report))
            self.assertEqual(n.replay(m,A,b,w,c,packet)["evidence"]["status"],"kernel_checked")
            with self.assertRaises(ValueError):
                n.replay(m,A,b,[0,1],n.certificate(A,b,[0,1]),packet)
        finally:
            m.close()


if __name__ == "__main__":
    unittest.main()
