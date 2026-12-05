import json
import unittest
from mathos.research import bivariate_cad as c
from mathos.research.analytic_intervals import unpack


def t(i,j,z=1):
    return {"powers":[i,j],"coefficient":str(z)}


class BivariateCADTests(unittest.TestCase):
    def test_resultants(self):
        f=[t(0,2),t(1,0,-1)]
        self.assertEqual(c.resultant(f,[t(0,1),t(0,0,-1)]),
                         [{"powers":[0],"coefficient":"1"},{"powers":[1],"coefficient":"-1"}])
        self.assertEqual(c.resultant(f,[t(0,1,2)]),
                         [{"powers":[1],"coefficient":"-4"}])
        self.assertEqual(c.resultant(f,f),[])

    def test_alternating_quantifiers(self):
        f=[t(0,2),t(2,0,-1)]
        formula=[[[0,"="]]]
        q=["forall","exists"]
        w=c.decide([f],formula,q)
        self.assertTrue(w["truth"])
        self.assertTrue(c.verify([f],formula,q,8,json.loads(json.dumps(w))))
        f=[t(0,2),t(1,0,-1)]
        w=c.decide([f],formula,q)
        self.assertFalse(w["truth"])
        self.assertTrue(c.verify([f],formula,q,8,w))
        self.assertFalse(c.decide([f],formula,["exists","forall"])["truth"])
        f=[t(0,2),t(1,0)]
        self.assertTrue(c.decide([f],[[[0,">="]]],["exists","forall"])["truth"])

    def test_irrational_base_and_fiber(self):
        # x=sqrt(2), y=sqrt(x), both positive.
        fs=[[t(2,0),t(0,0,-2)], [t(0,2),t(1,0,-1)], [t(1,0)], [t(0,1)]]
        formula=[[[0,"="],[1,"="],[2,">"],[3,">"]]]
        q=["exists","exists"]
        w=c.decide(fs,formula,q,12)
        self.assertTrue(w["truth"])
        witnesses=[(s,v) for s in w["stacks"] for v in s["cells"] if v["truth"]]
        self.assertEqual(len(witnesses),1)
        s,v=witnesses[0]
        self.assertEqual(s["base_cell"]["kind"],"root")
        self.assertEqual(v["kind"],"root")
        self.assertEqual(v["signs"],[0,0,1,1])
        self.assertTrue(c.verify(fs,formula,q,12,w))
        v["signs"][0]=1
        self.assertFalse(c.verify(fs,formula,q,12,w))

    def test_degree_drop_and_nullification(self):
        fs=[[t(1,1)],[t(1,1),t(0,0,-1)],[t(1,0)]]
        q=["exists","forall"]
        f=[[[0,"="],[1,"<"],[2,"="]]]
        w=c.decide(fs,f,q)
        self.assertTrue(w["truth"])
        stack=next(s for s in w["stacks"] if s["truth"])
        self.assertEqual(stack["fiber_degrees"],[-1,0,-1])
        self.assertEqual(len(stack["cells"]),1)
        self.assertEqual(stack["cells"][0]["signs"],[0,-1,0])
        self.assertTrue(c.verify(fs,f,q,8,w))

    def test_shared_and_crossing_roots(self):
        # (y-x)^2 shares its root with y-x; y+x crosses at x=0.
        fs=[[t(0,2),t(1,1,-2),t(2,0)],[t(0,1),t(1,0,-1)],
            [t(0,1),t(1,0)]]
        f=[[[0,">"],[1,"!="]],[[0,"="],[1,"="]]]
        q=["forall","forall"]
        w=c.decide(fs,f,q)
        self.assertTrue(w["truth"])
        self.assertTrue(c.verify(fs,f,q,8,w))
        self.assertTrue(any(len(s["intervals"])==2 for s in w["stacks"]))
        self.assertTrue(any(len(s["intervals"])==1 for s in w["stacks"]))
        w["stacks"].pop()
        self.assertFalse(c.verify(fs,f,q,8,w))

    def test_semialgebraic_adapter(self):
        # On the unit circle x^2+y^2=1, x^2>=0.
        h=[[t(2,0),t(0,2),t(0,0,-1)]]
        f=[t(2,0)]
        w=c.nonnegative_on_set([],h,f)
        self.assertEqual(w["status"],"nonnegative_on_set")
        self.assertTrue(c.verify_nonnegative([],h,f,8,w))
        f=[t(2,0),t(0,0,-2)]
        w=c.nonnegative_on_set([],h,f)
        self.assertEqual(w["status"],"counterexample")
        self.assertTrue(c.verify_nonnegative([],h,f,8,w))

    def test_empty_constants_precision_and_validation(self):
        q=["forall","exists"]
        self.assertTrue(c.decide([], [[]],q)["truth"])
        self.assertFalse(c.decide([], [],q)["truth"])
        self.assertTrue(c.decide([[],[t(0,0,-1)]],[[[0,"="],[1,"<"]]],q)["truth"])
        f=[t(0,1),t(0,0,-10**80)]
        w=c.decide([f],[[[0,"="]]],q,100)
        l,r=map(unpack,w["stacks"][0]["intervals"][0])
        self.assertLess(l,10**80)
        self.assertGreater(r,10**80)
        self.assertTrue(c.verify([f],[[[0,"="]]],q,100,w))
        with self.assertRaises(ValueError):
            c.decide([],[],["exists"])
        with self.assertRaises(ValueError):
            c.decide([[t(0,1),t(0,1)]],[],q)
        self.assertFalse(c.verify([],[],q,8,{}))


if __name__=="__main__":
    unittest.main()
