import unittest
from remetheon.research.pnp_library_lemma_macros import compose,build
from remetheon.research.pnp_structural_kernel import Budget
from remetheon.research.pnp_library_ablation import independent_replay

A={"n":3,"axioms":((1,2,3),(-3,1,2)),"steps":((1,2),),"edges":()}
B={"n":4,"axioms":((1,2),(-1,2,4),(-4,-1,2)),
   "steps":((-1,2),(2,)),"edges":()}

class TestMacros(unittest.TestCase):
    def test_discharge(self):
        t=compose(A,B,(1,2),4,(1,2,3),Budget())
        self.assertNotIn((1,2),t["axioms"])
        self.assertTrue(all(len(c)==3 for c in t["axioms"]))
        self.assertEqual(t["steps"][-1],(2,))
        self.assertTrue(independent_replay(4,list(t["axioms"])+[(-2,)],list(t["steps"])+[()]))
        with self.assertRaises(ValueError):
            compose(A,B,(1,2),4,(1,-2,3),Budget())
        with self.assertRaises(ValueError):
            compose(A,B,(1,2),4,(1,2,2),Budget())

    def test_hierarchy(self):
        c={"n":2,"axioms":((1,2),(-1,2),(1,-2),(-1,-2)),
           "steps":((2,),(-2,),()),"edges":()}
        lib,lineage,stats=build((A,c),Budget(seconds=30,max_steps=30_000_000))
        self.assertGreater(stats[0]["admitted"],0)
        self.assertGreater(stats[1]["admitted"],0)
        self.assertEqual(lib[:2],(A,c))
        for r in lineage:
            self.assertLess(r["consumer"],r["id"])
            self.assertLess(r["producer"],r["id"])
            self.assertLess(r["narrow_after"],r["narrow_before"])
            t=lib[r["id"]]
            self.assertTrue(independent_replay(t["n"],list(t["axioms"])+[(-x,) for x in t["steps"][-1]],list(t["steps"])+[()]))

if __name__=="__main__":
    unittest.main()
