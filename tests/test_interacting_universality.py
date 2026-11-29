import unittest
from fractions import Fraction as Q
from mathos.research import lattice_wick_counterterms as ct
from mathos.research import lattice_wick_universality as wu
from mathos.research import lattice_wick_gibbs as wg
from mathos.research.analytic_intervals import unpack


class CountertermTests(unittest.TestCase):
    def test_actual_lattice_variance(self):
        c=ct.renormalization(1,3)
        lo,hi=map(unpack,c["lattice_variance_interval"])
        self.assertGreater(lo,Q(13,3))
        self.assertLessEqual(lo,hi)
        self.assertEqual(unpack(c["continuum_square_variance"]),Q(13,3))
        self.assertTrue(ct.verify_renormalization(1,3,0,64,c))
        self.assertFalse(ct.verify_renormalization(1,3,0,64,dict(c,physical_mass_renormalization_certified=True)))

    def test_aliasing(self):
        c=ct.moments(1,3,4)
        self.assertGreater(unpack(c["alias_variance_interval"][0]),0)
        self.assertGreater(unpack(c["variance_interval"][0]),unpack(c["spectral_integral_variance_interval"][1]))
        self.assertTrue(ct.verify_moments(1,3,4,0,48,c))
        d=ct.moments(1,3,2)
        self.assertEqual(list(map(unpack,d["alias_variance_interval"])),[0,0])

    def test_zero_mode_and_rejection(self):
        c=ct.moments(2,3,1,1)
        lo,hi=map(unpack,c["variance_interval"])
        self.assertTrue(lo<=Q(1,2)<=hi)
        with self.assertRaises(ValueError):
            ct.moments(1,11,4)
        with self.assertRaises(ValueError):
            ct.renormalization(1,4)


class ChaosTests(unittest.TestCase):
    def test_modulus(self):
        a=wu.convergence(1,0,4,10)
        b=wu.convergence(1,1,4,100)
        self.assertLess(unpack(b["common_continuum_chaos_l2_upper"]),unpack(a["common_continuum_chaos_l2_upper"])/100)
        self.assertTrue(wu.verify_convergence(1,1,4,100,b))
        self.assertFalse(wu.verify_convergence(1,1,4,100,dict(b,includes_discrete_alias_terms=False)))
        with self.assertRaises(ValueError):
            wu.convergence(1,0,5,1)

    def test_field_rate(self):
        a=wu.convergence(1,1,2,4)
        b=wu.convergence(1,1,2,5)
        self.assertEqual(unpack(b["field_h_minus_one_l2_upper"]),unpack(a["field_h_minus_one_l2_upper"])/2)


class GibbsTests(unittest.TestCase):
    def test_uniform_nelson(self):
        c=wg.integrability(1,"1/100")
        k=c["initial_tail_level"]
        self.assertLessEqual(Q(1,100)*wg.threshold(1,k+1),Q(k**3,2))
        self.assertTrue(wg.verify_integrability(1,"1/100",c))

    def test_interacting_modulus(self):
        a=wg.universality(1,0,"1/100","1/10")
        b=wg.universality(1,1,"1/100","1/100")
        self.assertGreater(b["sufficient_dyadic_level"],a["sufficient_dyadic_level"])
        self.assertTrue(a["same_fixed_volume_phi4_limit"])
        self.assertFalse(a["projected_field_tv_certified"])
        self.assertTrue(wg.verify_universality(1,0,"1/100","1/10",a))
        self.assertFalse(wg.verify_universality(1,0,"1/100","1/10",dict(a,physical_mass_gap_certified=True)))

    def test_schwinger(self):
        c=wg.schwinger(1,1,"1/100","1/10",4,3)
        self.assertGreater(c["sufficient_dyadic_level"],3)
        self.assertTrue(wg.verify_schwinger(1,1,"1/100","1/10",4,3,c))
        self.assertEqual(wg.schwinger(1,1,0,"1/10",0,0)["sufficient_dyadic_level"],0)
        with self.assertRaises(ValueError):
            wg.schwinger(1,1,0,"1/10",9,0)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_interacting_universality"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
