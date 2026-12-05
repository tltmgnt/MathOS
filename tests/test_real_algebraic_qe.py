import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import real_algebraic_qe as a


def t(k,c=1):
    return {"powers":[k],"coefficient":str(c)}


class RealAlgebraicTests(unittest.TestCase):
    def test_irrational_witness(self):
        fs=[[t(2),t(0,-2)],[t(1)]]
        formula=[[[0,"="],[1,">"]]]
        c=a.decide(fs,formula,"exists",80)
        self.assertTrue(c["truth"])
        w=c["cells"][c["witness_cell"]]
        self.assertEqual(w["kind"],"root")
        self.assertEqual(w["signs"],[0,1])
        lo,hi=map(unpack,w["interval"])
        self.assertGreater(lo,0)
        self.assertLess(lo*lo,2)
        self.assertGreater(hi*hi,2)
        self.assertLessEqual(hi-lo,Q(1,2**80))
        self.assertTrue(a.verify(fs,formula,"exists",80,json.loads(json.dumps(c))))
        c["cells"][c["witness_cell"]]["signs"][0]=1
        self.assertFalse(a.verify(fs,formula,"exists",80,c))

    def test_repeated_shared_roots_and_sign_cells(self):
        # (x-1)^2, x-1, (x-1)(x+2), zero, negative constant
        fs=[[t(2),t(1,-2),t(0)], [t(1),t(0,-1)],
            [t(2),t(1),t(0,-2)], [], [t(0,-3)]]
        formula=[[[0,">="],[3,"="],[4,"<"]]]
        c=a.decide(fs,formula,"forall")
        self.assertTrue(c["truth"])
        self.assertIsNone(c["witness_cell"])
        self.assertEqual(len(c["isolating_intervals"]),2)
        self.assertEqual([w["signs"] for w in c["cells"]],
                         [[1,-1,1,0,-1],[1,-1,0,0,-1],[1,-1,-1,0,-1],
                          [0,0,0,0,-1],[1,1,1,0,-1]])
        self.assertTrue(a.verify(fs,formula,"forall",16,c))
        c["isolating_intervals"].pop()
        self.assertFalse(a.verify(fs,formula,"forall",16,c))

    def test_dnf_strict_and_disequality(self):
        fs=[[t(2),t(0,-2)],[t(1)]]
        f=[[[0,"!="]],[[1,"<"]]]
        c=a.decide(fs,f,"forall")
        self.assertFalse(c["truth"])
        self.assertEqual(c["cells"][c["witness_cell"]]["signs"],[0,1])
        self.assertTrue(a.verify(fs,f,"forall",16,c))
        self.assertFalse(a.decide(fs,[[[0,"="],[0,"!="]]])["truth"])
        self.assertTrue(a.decide([], [[]],"forall")["truth"])
        self.assertFalse(a.decide([], [],"exists")["truth"])
        self.assertTrue(a.decide([[t(2),t(0)]],[[[0,">"]]],"forall")["truth"])

    def test_close_roots_and_nonroot_endpoints(self):
        e=Q(1,2**80)
        fs=[[t(2),t(1,-e)]]
        f=[[[0,"="]]]
        c=a.decide(fs,f,"exists",100)
        self.assertEqual(len(c["isolating_intervals"]),2)
        (l,r),(L,R)=[list(map(unpack,w)) for w in c["isolating_intervals"]]
        self.assertLess(l,0)
        self.assertGreater(r,0)
        self.assertLess(L,e)
        self.assertGreater(R,e)
        self.assertLessEqual(r,L)
        self.assertTrue(a.verify(fs,f,"exists",100,c))
        c["isolating_intervals"][0][0]=["0","1"]
        self.assertFalse(a.verify(fs,f,"exists",100,c))

    def test_semialgebraic_adapter_algebraic_counterexample(self):
        h=[[t(2),t(0,-2)]]
        f=[t(2),t(0,-3)]
        c=a.nonnegative_on_set([],h,f)
        self.assertEqual(c["status"],"counterexample")
        q=c["counterexample_search"]
        self.assertEqual(q["cells"][q["witness_cell"]]["kind"],"root")
        self.assertTrue(a.verify_nonnegative([],h,f,16,c))
        g=[[t(1)],[t(0),t(1,-1)]]
        f=[t(1),t(2,-1)]
        c=a.nonnegative_on_set(g,[],f)
        self.assertEqual(c["status"],"nonnegative_on_set")
        self.assertTrue(a.verify_nonnegative(g,[],f,16,c))
        c=a.nonnegative_on_set([[t(0,-1)]],[],[t(0,-1)])
        self.assertEqual(c["status"],"nonnegative_on_set")

    def test_large_coefficients_and_precision(self):
        N=10**80
        fs=[[t(2),t(0,-N*N)]]
        formula=[[[0,"="]]]
        c=a.decide(fs,formula,"exists",500)
        self.assertEqual(len(c["isolating_intervals"]),2)
        for row,x in zip(c["isolating_intervals"],[-N,N]):
            l,r=map(unpack,row)
            self.assertLess(l,x)
            self.assertLess(x,r)
            self.assertLessEqual(r-l,Q(1,2**500))
        self.assertTrue(a.verify(fs,formula,"exists",500,c))

    def test_validation(self):
        with self.assertRaises(ValueError):
            a.decide([[t(1),t(1,2)]],[])
        with self.assertRaises(ValueError):
            a.decide([[t(1)]],[[[1,"="]]])
        with self.assertRaises(ValueError):
            a.decide([],[],"forall",0)
        with self.assertRaises(ValueError):
            a.decide([],[],"unknown")
        self.assertFalse(a.verify([],[],"exists",16,{}))


if __name__=="__main__":
    unittest.main()
