import json
import unittest
from fractions import Fraction as Q

from mathos.research import constructive_real_strategies as s
from mathos.research import parameter_real_qe as qe
from mathos.research import recursive_real_cad as cad
from mathos.research.analytic_intervals import unpack


def t(k,c=1):
    return {"powers":list(k),"coefficient":str(c)}


def rat(x):
    return {"rational":str(x)}


def root(f,l,r):
    return {"polynomial":f,"interval":[str(l),str(r)]}


class ConstructiveTests(unittest.TestCase):
    def test_algebraic_parameter_and_dependent_section(self):
        # exists y: y=x+1, evaluated at x=sqrt(2).
        fs=[[t((0,1)),t((1,0),-1),t((0,0),-1)]]
        phi=[[[0,"="]]]
        q=["exists"]
        c=qe.eliminate(fs,phi,1,q,4)
        x=[root([t((2,)),t((0,),-2)],1,2)]
        w=s.play(fs,phi,1,q,4,c,x,[])
        self.assertEqual(w["status"],"complete")
        self.assertTrue(w["terminal_truth"])
        self.assertEqual(w["trace"][-1]["coordinate"]["section"],0)
        l,r=map(unpack,w["trace"][-1]["coordinate"]["interval"])
        self.assertGreater(l,2)
        self.assertLess(r,3)
        self.assertTrue(s.verify_play(fs,phi,1,q,4,c,x,[],json.loads(json.dumps(w))))
        w["trace"][-1]["coordinate"]["section"]=1
        self.assertFalse(s.verify_play(fs,phi,1,q,4,c,x,[],w))

    def test_adversarial_moves_and_resume(self):
        # forall y exists z: z=x+y. The witness must depend on actual y.
        fs=[[t((0,0,1)),t((1,0,0),-1),t((0,1,0),-1)]]
        phi=[[[0,"="]]]
        q=["forall","exists"]
        c=qe.eliminate(fs,phi,1,q,3)
        x=[rat(7)]
        w=s.play(fs,phi,1,q,3,c,x,[])
        self.assertEqual(w["status"],"awaiting_opponent")
        self.assertEqual(w["next_quantifier"],"forall")
        self.assertTrue(s.verify_play(fs,phi,1,q,3,c,x,[],w))
        for y in (-100,0,100):
            z=s.resume(fs,phi,1,q,3,c,x,[],w,[rat(y)])
            self.assertTrue(z["terminal_truth"])
            l,r=map(unpack,z["trace"][-1]["coordinate"]["interval"])
            self.assertLess(l,7+y)
            self.assertGreater(r,7+y)
            self.assertTrue(s.verify_play(fs,phi,1,q,3,c,x,[rat(y)],z))
        w["truth"]=False
        with self.assertRaises(ValueError):
            s.resume(fs,phi,1,q,3,c,x,[],w,[rat(0)])

    def test_counterstrategy(self):
        # exists y forall z: z=y+x is false for every x.
        fs=[[t((0,0,1)),t((0,1,0),-1),t((1,0,0),-1)]]
        phi=[[[0,"="]]]
        q=["exists","forall"]
        c=qe.eliminate(fs,phi,1,q,3)
        x=[rat(2)]
        w=s.play(fs,phi,1,q,3,c,x,[rat(9)])
        self.assertEqual(w["winner"],"universal")
        self.assertFalse(w["terminal_truth"])
        self.assertIn("sector",w["trace"][-1]["coordinate"])
        self.assertNotEqual(unpack(w["trace"][-1]["coordinate"]["rational"]),11)
        self.assertTrue(s.verify_play(fs,phi,1,q,3,c,x,[rat(9)],w))

    def test_dependent_algebraic_input_and_boundary(self):
        # Two free coordinates: y is defined using x, then z=y.
        fs=[[t((0,0,1)),t((0,1,0),-1)]]
        phi=[[[0,"="]]]
        q=["exists"]
        c=qe.eliminate(fs,phi,2,q,3)
        x=[rat(2),root([t((0,2)),t((1,0),-1)],1,2)]
        w=s.play(fs,phi,2,q,3,c,x,[])
        self.assertTrue(w["terminal_truth"])
        self.assertTrue(s.verify_play(fs,phi,2,q,3,c,x,[],w))
        # Root exactly on a CAD section is located without comparing
        # unrelated algebraic extension objects at equal depths.
        u={2:Q(1),0:Q(-2)}
        alpha=cad._Tower(u,Q(1),Q(2),1).make({1:Q(1)})
        self.assertEqual(s._cell_index(u,alpha),3)
        self.assertEqual(s._cell_index(u,Q(0)),2)

    def test_sector_and_strict_sign(self):
        fs=[[t((0,1)),t((1,0),-1)]]
        phi=[[[0,">"]]]
        q=["exists"]
        c=qe.eliminate(fs,phi,1,q,3)
        w=s.play(fs,phi,1,q,3,c,[rat(10**80)],[])
        self.assertTrue(w["terminal_truth"])
        self.assertGreater(unpack(w["trace"][-1]["coordinate"]["rational"]),10**80)
        self.assertTrue(s.verify_play(fs,phi,1,q,3,c,[rat(10**80)],[],w))

    def test_invalid_inputs(self):
        fs=[[t((0,1)),t((1,0),-1)]]
        phi=[[[0,"="]]]
        q=["exists"]
        c=qe.eliminate(fs,phi,1,q,3)
        for x in [root([t((2,)),t((0,),-2)],-2,2),
                  root([t((2,)),t((0,),-2)],2,3),
                  root([t((1,))],0,1)]:
            with self.assertRaises(ValueError):
                s.play(fs,phi,1,q,3,c,[x],[])
        with self.assertRaises(ValueError):
            s.play(fs,phi,1,q,3,c,[rat(1)],[rat(2)])
        self.assertFalse(s.verify_play(fs,phi,1,q,3,c,[rat(1)],[],{}))


if __name__=="__main__":
    unittest.main()
