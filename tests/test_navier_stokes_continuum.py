import copy
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_continuum as ns


def row(k,j,u):
    return {"k":list(k),"j":j,"u":[[a,0] for a in u]}


SHEAR=[row((-1,0,0),0,[0,"1/100",0]),
       row((1,0,0),0,[0,"1/100",0])]
PARAM=(1,"1/16","1/100","3/2",2)


class ContinuumTests(unittest.TestCase):
    def test_shear_and_exact_residual(self):
        v=ns.taylor(SHEAR,1,2)
        c=ns.certify(SHEAR,v,*PARAM)
        self.assertEqual(c["status"],"local_mild_solution")
        self.assertTrue(ns.verify(SHEAR,v,*PARAM,json.loads(json.dumps(c))))
        self.assertEqual({r["j"] for r in c["residual"]},{2})
        self.assertEqual({tuple(r["k"]) for r in c["residual"]},{(-1,0,0),(1,0,0)})
        self.assertEqual(unpack(c["residual_bound"]),Q(1,6400))
        self.assertLess(unpack(c["contraction_factor"]),1)
        bad=copy.deepcopy(c)
        bad["residual"]=[]
        self.assertFalse(ns.verify(SHEAR,v,*PARAM,bad))

    def test_full_residual_includes_discarded_modes(self):
        initial=[row((1,0,0),0,[0,"1/1000",0]),
                 row((-1,0,0),0,[0,"1/1000",0]),
                 row((0,2,0),0,["1/1000",0,0]),
                 row((0,-2,0),0,["1/1000",0,0])]
        # A degree-zero approximation retains no interaction frequencies.
        c=ns.certify(initial,initial,1,"1/100","1/100","3/5",1)
        self.assertEqual(c["status"],"local_mild_solution")
        self.assertIn((1,2,0),{tuple(r["k"]) for r in c["residual"]})
        v=ns.taylor(initial,1,1,cutoff=1)
        self.assertTrue(all(max(map(abs,r["k"]))<=1 for r in v))
        full=ns.taylor(initial,1,1)
        self.assertIn((1,2,0),{tuple(r["k"]) for r in full})
        self.assertTrue(ns.verify(initial,initial,1,"1/100","1/100","3/5",1,c))

    def test_uniform_galerkin_rate_and_modulus(self):
        v=ns.taylor(SHEAR,1,2)
        c=ns.certify(SHEAR,v,*PARAM)
        previous=None
        for n in (1,2,8,100):
            w=ns.convergence(SHEAR,v,*PARAM,c,n)
            self.assertTrue(ns.verify_convergence(SHEAR,v,*PARAM,c,n,0,w))
            err=unpack(w["uniform_error_bound"])
            if previous is not None:
                self.assertLess(err,previous)
            previous=err
        eps=Q(1,10**80)
        w=ns.convergence_modulus(SHEAR,v,*PARAM,c,eps)
        self.assertTrue(ns.verify_modulus(SHEAR,v,*PARAM,c,eps,0,w))
        n=w["convergence"]["cutoff"]
        self.assertGreater(n,10**38)
        self.assertLess(unpack(w["convergence"]["uniform_error_bound"]),eps)
        self.assertGreaterEqual(unpack(ns.convergence(SHEAR,v,*PARAM,c,n-1)["uniform_error_bound"]),eps)
        w["convergence"]["cutoff"]+=1
        self.assertFalse(ns.verify_modulus(SHEAR,v,*PARAM,c,eps,0,w))
        with self.assertRaises(ValueError):
            ns.convergence(SHEAR,v,*PARAM,c,0)
        with self.assertRaises(ValueError):
            ns.convergence(SHEAR,v,*PARAM,c,1,2)

    def test_initial_projection_and_failure(self):
        c=ns.certify(SHEAR,[],1,"1/100","1/10","3/5",1)
        self.assertEqual(c["status"],"local_mild_solution")
        self.assertEqual(unpack(c["initial_error"]),Q(1,25))
        self.assertTrue(ns.verify_convergence(SHEAR,[],1,"1/100","1/10","3/5",1,c,0,0,
            ns.convergence(SHEAR,[],1,"1/100","1/10","3/5",1,c,0)))
        bad=ns.certify(SHEAR,[],1,1,1,6,1)
        self.assertEqual(bad["status"],"inconclusive")
        with self.assertRaises(ValueError):
            ns.convergence(SHEAR,[],1,1,1,6,1,bad,1)
        with self.assertRaises(ValueError):
            ns.certify(SHEAR,[],1,1,1,5,1)
        with self.assertRaises(ValueError):
            ns.taylor([row((1,0,0),0,[1,0,0])],1,2)
        with self.assertRaises(ValueError):
            ns.taylor(SHEAR[:1],1,2)

    def test_unbounded_time_degree_and_frequency(self):
        v=ns.taylor(SHEAR,1,70)
        self.assertEqual(max(r["j"] for r in v),70)
        self.assertEqual(ns.certify(SHEAR,v,*PARAM)["status"],"local_mild_solution")
        k=10**8
        initial=[row((-k,0,0),0,[0,1,0]),row((k,0,0),0,[0,1,0])]
        c=ns.certify(initial,initial,1,Q(1,10**20),1,Q(6,10**10),0)
        self.assertEqual(c["status"],"local_mild_solution")


if __name__=="__main__":
    unittest.main()
