import unittest
from itertools import product
from remetheon.research.pnp_budget_scheduler import Slice,plan,solve,verify,POLICIES
from remetheon.research.pnp_structural_kernel import Budget,Exhausted
from remetheon.research.pnp_proof_library import Index
from remetheon.research.pnp_library_ablation import independent_replay,oracle

class TestBudgetScheduler(unittest.TestCase):
    def test_slice_accounting(self):
        parent=Budget(max_steps=10)
        child=Slice(parent,3)
        child.tick(2)
        with self.assertRaises(Exhausted):
            child.tick(2)
        self.assertEqual((parent.steps,child.steps),(2,2))
        child.tick()
        self.assertEqual(parent.steps,3)
        with self.assertRaises(Exhausted):
            child.cells(1)

    def test_order(self):
        t={"n":2,"axioms":((1,),(-1,)),"steps":((),),"edges":()}
        index=Index([t])
        for policy,expected in (("raw_first","raw"),("augmented_first","augmented"),("adaptive","augmented")):
            order,f=plan(3,[(1,2,3)],index,[(1,)],policy,Budget())
            self.assertEqual(order[0],expected)
            self.assertEqual(f,{"new_cores":1,"new_units":1})
        order,_=plan(3,[(1,2,3)],Index([]),[(1,)],"adaptive",Budget())
        self.assertEqual(order,("raw","augmented"))

    def test_verified_and_budget(self):
        f=[list(xs) for xs in product((1,-1),(2,-2))]
        for policy in POLICIES:
            b=Budget()
            r=solve(2,f,Index([]),b,policy=policy)
            self.assertEqual(r["status"],"verified")
            self.assertTrue(independent_replay(2,f,r["proof"]))
            self.assertLessEqual(sum(x["work"] for x in r["attempts"]),r["initial"]-r["reserve"])
            self.assertEqual(sum(x["work"] for x in r["attempts"])+r["replay_work"],b.steps)
            with self.assertRaises(ValueError):
                verify(2,f,Index([]),{**r["recipe"],"kind":"augmented"},Budget())
            b=Budget(max_steps=2)
            self.assertEqual(solve(2,f,Index([]),b,policy=policy)["status"],"resource_exhausted")
            self.assertLessEqual(b.steps,2)
            self.assertTrue(oracle(2,f[:-1]))
            self.assertNotEqual(solve(2,f[:-1],Index([]),Budget(),policy=policy)["status"],"verified")

if __name__=="__main__":
    unittest.main()
