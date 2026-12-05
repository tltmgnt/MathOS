import json
import unittest
from fractions import Fraction as Q

from mathos.research import parameter_real_qe as qe
from mathos.research import recursive_real_cad as cad


def t(k,z=1):
    return {"powers":list(k),"coefficient":str(z)}


class ParameterQETests(unittest.TestCase):
    def test_square_root_region_and_exact_specialization(self):
        f=[[t((0,2)),t((1,0),-1)]]
        phi=[[[0,"="]]]
        q=["exists"]
        c=qe.eliminate(f,phi,1,q,4)
        self.assertTrue(qe.verify(f,phi,1,q,4,json.loads(json.dumps(c))))
        for x in (-2,0,2,Q(1,3)):
            self.assertEqual(qe.evaluate(c,[x])["truth"],x>=0)
        w=qe.instantiate(f,phi,1,q,4,c,[2])
        self.assertTrue(w["truth"])
        choice=w["strategies"][0]["children"][0]
        self.assertEqual(w["cad"]["stacks"][0]["cells"][choice]["kind"],"root")
        self.assertTrue(qe.verify_instance(f,phi,1,q,4,c,[2],w))
        w["strategies"][0]["children"]=[0]
        self.assertFalse(qe.verify_instance(f,phi,1,q,4,c,[2],w))

    def test_two_free_coordinates(self):
        f=[[t((0,0,2)),t((1,0,0),-1),t((0,1,0))]]
        phi=[[[0,"="]]]
        c=qe.eliminate(f,phi,2,["exists"],3)
        for x,y in [(-2,-3),(-1,1),(0,0),(3,2),(2,3)]:
            self.assertEqual(qe.evaluate(c,[x,y])["truth"],x>=y)
        self.assertTrue(qe.verify(f,phi,2,["exists"],3,c))

    def test_derivative_sign_distinguishes_disconnected_sectors(self):
        # Both unbounded sectors have x^2-1>0, but are distinct cells.
        f=[[t((0,1)),t((2,0),-1),t((0,0))],
           [t((0,1))]]
        c=qe.eliminate(f,[[[0,"="],[1,">"]]],1,["exists"],3)
        a=qe.evaluate(c,[-2])
        b=qe.evaluate(c,[2])
        self.assertTrue(a["truth"] and b["truth"])
        self.assertNotEqual(a["region"],b["region"])
        self.assertFalse(qe.evaluate(c,[0])["truth"])
        self.assertFalse(qe.evaluate(c,[1])["truth"])
        self.assertTrue(qe.verify(f,[[[0,"="],[1,">"]]],1,["exists"],3,c))

    def test_quantifier_alternation_and_counterstrategy(self):
        # forall y exists z: z=x+y AND z>=y
        f=[[t((0,0,1)),t((1,0,0),-1),t((0,1,0),-1)],
           [t((0,0,1)),t((0,1,0),-1)]]
        phi=[[[0,"="],[1,">="]]]
        q=["forall","exists"]
        c=qe.eliminate(f,phi,1,q,3)
        self.assertTrue(qe.evaluate(c,[0])["truth"])
        self.assertFalse(qe.evaluate(c,[-1])["truth"])
        self.assertTrue(qe.verify(f,phi,1,q,3,c))
        w=qe.instantiate(f,phi,1,q,3,c,[-1])
        self.assertFalse(w["truth"])
        self.assertEqual(w["strategies"][0]["rule"],"select_one")
        self.assertTrue(qe.verify_instance(f,phi,1,q,3,c,[-1],w))

    def test_constants_and_no_dimension_cap(self):
        c=qe.eliminate([], [[]],24,["forall","exists"],1)
        self.assertEqual(c["output_polynomials"],[])
        self.assertEqual(c["output_formula"],[[]])
        self.assertTrue(qe.evaluate(c,[0]*24)["truth"])
        self.assertTrue(qe.verify([], [[]],24,["forall","exists"],1,c))
        c=qe.eliminate([], [],1,["forall"],1)
        self.assertEqual(c["output_formula"],[])
        self.assertFalse(qe.evaluate(c,[0])["truth"])

    def test_tamper_and_legacy_replay(self):
        f=[[t((0,1)),t((1,0),-1)]]
        phi=[[[0,"="]]]
        old=cad.decide(f,phi,["forall","exists"],3)
        self.assertEqual(old["version"],"recursive-real-cad/v1")
        self.assertTrue(cad.verify(f,phi,["forall","exists"],3,old))
        c=qe.eliminate(f,phi,1,["exists"],3)
        c["output_formula"]=[]
        self.assertFalse(qe.verify(f,phi,1,["exists"],3,c))
        with self.assertRaises(ValueError):
            qe.instantiate(f,phi,1,["exists"],3,c,[1])
        with self.assertRaises(ValueError):
            qe.eliminate(f,phi,0,["exists"])
        with self.assertRaises(ValueError):
            qe.eliminate(f,phi,1,[])
        with self.assertRaises(ValueError):
            qe.eliminate(f,phi,1,["unknown"])


if __name__=="__main__":
    unittest.main()
