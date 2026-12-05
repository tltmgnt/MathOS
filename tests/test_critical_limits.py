import itertools
import unittest
from fractions import Fraction

from mathos.research import concentration_profiles as cp
from mathos.research import critical_sobolev as cs
from mathos.research import nonlinear_limit_bounds as nl
from mathos.research.analytic_intervals import unpack


class ConcentrationTests(unittest.TestCase):
    def test_alternatives(self):
        c=cp.alternatives(6,2,100,3)
        self.assertEqual(unpack(c["tight"]["concentration_function"]),6)
        self.assertEqual(unpack(c["vanishing"]["concentration_function"]),Fraction(9,100))
        self.assertEqual(unpack(c["dichotomy"]["one_cluster_bound"]),3)
        self.assertTrue(cp.verify_alternatives(6,2,100,3,c))
        self.assertIsNone(cp.alternatives(6,2,100,200)["dichotomy"]["one_cluster_bound"])
        with self.assertRaises(ValueError):
            cp.alternatives(6,2,True,3)

    def test_atomic_mass_and_overlap(self):
        p=[[0,2,1],[0,3,2],[5,1,4]]
        c=cp.atomic_limit(p,100,2)
        self.assertEqual(c["atoms"],[[["0","1"],["5","1"]],[["5","1"],["1","1"]]])
        self.assertEqual(unpack(c["mass"]),6)
        self.assertEqual(unpack(c["test_error"]),Fraction(3,25))
        self.assertTrue(cp.verify_atomic(p,100,2,c))
        c["atoms"]=[]
        self.assertFalse(cp.verify_atomic(p,100,2,c))
        with self.assertRaises(ValueError):
            cp.atomic_limit([[0,-1,2]],100,2)

    def test_defect_sequence(self):
        for n in (1,2,10**50):
            c=cp.defect_sequence(n)
            self.assertEqual(unpack(c["amplitude"])**2*unpack(c["support_length"]),1)
            self.assertEqual(unpack(c["l1_norm"]),Fraction(1,n))
            self.assertTrue(cp.verify_defect(n,c))
            self.assertFalse(cp.verify_defect(n,dict(c,strong_l2=True)))


class CriticalTests(unittest.TestCase):
    def test_invariant_norms(self):
        a=cs.profile(3,1)
        for s in ("1/1000",2,"3/7"):
            b=cs.profile(3,s)
            self.assertEqual(a["gradient_squared"],b["gradient_squared"])
            self.assertEqual(a["l4_fourth"],b["l4_fourth"])
            self.assertEqual(unpack(b["l2_squared"]),unpack(a["l2_squared"])*Fraction(s)**2)
            self.assertTrue(cs.verify_profile(3,s,b))
        self.assertEqual(cs.profile(0,1)["gradient_squared"],["0","1"])
        with self.assertRaises(ValueError):
            cs.profile(1,0)

    def test_disjoint_bubbles(self):
        p=[[[0,0,0,0],1,"1/2"],[[2,0,0,0],-2,"1/2"]]
        c=cs.bubbles(p,1)
        a=cs.profile(1,1)
        self.assertEqual(unpack(c["gradient_squared"]),5*unpack(a["gradient_squared"]))
        self.assertEqual(unpack(c["l4_fourth"]),17*unpack(a["l4_fourth"]))
        self.assertEqual(unpack(c["l4_dirac_test_error"]),unpack(c["l4_fourth"])/2)
        self.assertTrue(cs.verify_bubbles(p,1,c))
        with self.assertRaises(ValueError):
            cs.bubbles(p+[[[0,0,0,0],1,"1/10"]],1)
        # Touching boundary cubes are disjoint up to null sets.
        self.assertTrue(cs.bubbles([p[0],[[1,0,0,0],1,"1/2"]],1)["profiles"])

    def test_monotonicity(self):
        previous=Fraction(0)
        for i in range(11):
            R=Fraction(i,10)
            c=cs.cube_energy(1,1,R)
            self.assertGreaterEqual(unpack(c["energy"]),previous)
            self.assertTrue(cs.verify_cube(1,1,R,c))
            previous=unpack(c["energy"])
        self.assertEqual(previous,unpack(cs.profile(1,1)["gradient_squared"]))
        w=cs.monotonicity(2,"1/3","1/10","1/5")
        self.assertTrue(cs.verify_monotonicity(2,"1/3","1/10","1/5",w))
        with self.assertRaises(ValueError):
            cs.monotonicity(1,1,1,0)


class LimitTests(unittest.TestCase):
    def test_uniform_integrability(self):
        c=nl.uniform_integrability(2,4,16,2,"1/4")
        self.assertEqual(unpack(c["integral_upper"]),5)
        self.assertTrue(nl.verify_uniform(2,4,16,2,"1/4",c))
        with self.assertRaises(ValueError):
            nl.uniform_integrability(2,2,16,2,1)

    def test_vitali_budget(self):
        for p,q in ((1,2),(2,4),(5,6)):
            for M,V,e in ((0,0,1),(1,1,"1/100"),(100,1000,"1/1000")):
                c=nl.vitali(p,q,M,V,e)
                self.assertLess(unpack(c["lp_error_power_upper"]),Fraction(e)**p)
                self.assertTrue(nl.verify_vitali(p,q,M,V,e,c))
                self.assertFalse(nl.verify_vitali(p,q,M,V,e,dict(c,lp_error_power_upper=["0","1"])))

    def test_power_and_smallness_gate(self):
        c=nl.power_limit(4,2,"1/100")
        self.assertEqual(unpack(c["l1_power_error"]),Fraction(8,25))
        self.assertTrue(nl.verify_power(4,2,"1/100",c))
        self.assertEqual(unpack(nl.power_limit(1,0,1)["l1_power_error"]),1)
        gate=nl.critical_excess("1/100",1,"1/2",2)
        self.assertTrue(gate["strictly_below_threshold"])
        self.assertFalse(gate["regularity_certified"])
        self.assertFalse(nl.verify_excess("1/100",1,"1/2",2,dict(gate,regularity_certified=True)))
        self.assertFalse(nl.critical_excess(1,1,1,2)["strictly_below_threshold"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_critical_limits"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
