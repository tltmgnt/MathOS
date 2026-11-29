import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_near_invariant as n


def pair(k,v):
    return [{"k":[sign*x for x in k],"j":0,
             "u":[[str(Q(a)),str(sign*Q(b))] for a,b in v]} for sign in (-1,1)]


def shear(A=1,k=1):
    return pair((k,0,0),[(0,0),(A,0),(0,0)])


def perturb(A):
    return pair((0,2,0),[(A,0),(0,0),(0,0)])


class NearInvariantTests(unittest.TestCase):
    def test_global_perturbation_beyond_small_data(self):
        v=shear(1)
        u=v+perturb(Q(1,2**20))
        c=n.certify(u,v,1)
        self.assertEqual(c["status"],"global_perturbation_criterion")
        self.assertEqual(unpack(c["initial_critical_distance"]["upper"]),Q(1,2**20))
        self.assertEqual(unpack(c["initial_l2_distance_squared"]),Q(2,2**40))
        e=c["envelope"]
        self.assertEqual(unpack(e["reference_integrated_Y0_squared"]),2)
        self.assertEqual(unpack(e["gronwall_exponent"]),8)
        self.assertEqual(e["dyadic_exponent"],16)
        self.assertTrue(e["strict_barrier"])
        self.assertTrue(n.verify(u,v,1,None,64,None,json.loads(json.dumps(c))))
        c["envelope"]["dyadic_exponent"]=0
        self.assertFalse(n.verify(u,v,1,None,64,None,c))

    def test_huge_reference_symbolic_growth(self):
        v=shear(10**100)
        c=n.certify(v,v,1)
        self.assertEqual(c["status"],"global_perturbation_criterion")
        self.assertEqual(c["envelope"]["dyadic_exponent"],16*10**200)
        self.assertEqual(unpack(c["envelope"]["perturbation_integrated_Y1_bound"]),0)
        u=v+perturb(Q(1,10**100))
        c=n.certify(u,v,1)
        self.assertEqual(c["status"],"inconclusive")
        self.assertFalse(c["envelope"]["strict_barrier"])
        self.assertEqual(c["envelope"]["higher_order_bounds"],[])
        self.assertTrue(n.verify(u,v,1,None,64,None,c))

    def test_strict_barrier_and_refuted_reference(self):
        v=shear()
        u=v+perturb(Q(1,2**17))
        self.assertEqual(n.certify(u,v,1)["status"],"inconclusive")
        self.assertFalse(n._strict_dyadic(Q(1,2**17),16,Q(1,2)))
        self.assertTrue(n._strict_dyadic(Q(1,2**18),16,Q(1,2)))
        bad=shear()+perturb(1)
        c=n.certify(bad,bad,1)
        self.assertEqual(c["status"],"reference_heat_refuted")
        self.assertIsNone(c["envelope"])
        self.assertTrue(n.verify(bad,bad,1,None,64,None,c))

    def test_discovery_and_strategy(self):
        u=shear()+perturb(Q(1,2**20))
        c=n.discover(u,1)
        self.assertEqual(c["status"],"sufficient_criterion_found")
        self.assertEqual(c["attempts"][c["selected"]]["method"],"laplacian_shell")
        self.assertTrue(n.verify_discovery(u,1,None,64,None,c))
        s=n.assess_strategy(u,1,1,[])
        self.assertEqual(s["status"],"global_near_invariant")
        self.assertTrue(n.verify_strategy(u,1,1,[],s))
        s["status"]="global_exact_heat"
        self.assertFalse(n.verify_strategy(u,1,1,[],s))

    def test_multishell_integral_and_precision(self):
        v=shear(1,1)+shear(1,2)
        c=n.certify(v,v,1)
        self.assertEqual(unpack(c["envelope"]["reference_integrated_Y0_squared"]),Q(41,10))
        # A sparse high-frequency reference never allocates its full cube.
        v=shear(10**80,10**80)
        c=n.certify(v,v,1,bits=500,orders=[0,1000])
        self.assertEqual(unpack(c["envelope"]["reference_integrated_Y0_squared"]),2)
        self.assertEqual(c["status"],"global_perturbation_criterion")
        self.assertTrue(n.verify(v,v,1,None,500,[0,1000],c))

    def test_lazy_refinement_and_validation(self):
        u=shear()+perturb(Q(1,2**20))
        c=next(n.refine(u,1,bits=16))
        self.assertEqual(c["status"],"sufficient_criterion_found")
        for r in (0,1,2):
            with self.assertRaises(ValueError):
                n.certify([],[],1,r)
        with self.assertRaises(ValueError):
            n.certify([],[],0)
        with self.assertRaises(ValueError):
            n.certify([],[],1,bits=0)
        with self.assertRaises(ValueError):
            n.certify([], [{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}],1)


if __name__=="__main__":
    unittest.main()
