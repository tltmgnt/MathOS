import unittest
from fractions import Fraction as Q
from mathos.research import plane_wick_local as wl
from mathos.research import plane_wick_decoupling as wd
from mathos.research import continuum_gap_diagnostics as gd
from mathos.research.analytic_intervals import unpack


class LocalTests(unittest.TestCase):
    def test_heat_cutoff(self):
        a=wl.cutoff(1,2,4,3)
        b=wl.cutoff(1,2,4,4)
        self.assertEqual(unpack(a["heat_cutoff"]),Q(1,2**24))
        self.assertEqual(unpack(a["point_variance_upper"]),25)
        self.assertEqual(unpack(b["local_chaos_difference_l2_squared_upper"]),
                         unpack(a["local_chaos_difference_l2_squared_upper"])/4)
        self.assertTrue(wl.verify_cutoff(1,2,4,3,a))
        self.assertFalse(wl.verify_cutoff(1,2,4,3,dict(a,translation_uniform=False)))

    def test_area_and_degree(self):
        a=wl.cutoff(1,1,1,0)
        b=wl.cutoff(1,2,1,0)
        self.assertEqual(unpack(a["local_chaos_difference_l2_squared_upper"]),4)
        self.assertEqual(unpack(b["local_chaos_difference_l2_squared_upper"]),8)
        with self.assertRaises(ValueError):
            wl.cutoff(1,2,5,1)
        with self.assertRaises(ValueError):
            wl.cutoff(0,2,4,1)

    def test_nelson(self):
        c=wl.integrability(1,2,"1/100")
        k=c["initial_tail_level"]
        self.assertLessEqual(Q(1,100)*wl.threshold(1,2,k+1),Q(k**3,2))
        self.assertTrue(wl.verify_integrability(1,2,"1/100",c))
        self.assertFalse(wl.verify_integrability(1,2,"1/100",dict(c,exponent=pack_zero())))
        with self.assertRaises(ValueError):
            wl.integrability(1,2,-1)


def pack_zero():
    return ["0","1"]


class DecouplingTests(unittest.TestCase):
    def test_kernel(self):
        c=wd.kernel("1/4",2,4,8)
        self.assertEqual(unpack(c["decay_rate"]),Q(1,16))
        self.assertEqual(unpack(c["covariance_ld_prefactor"]),48)
        self.assertTrue(wd.verify_kernel("1/4",2,4,8,c))
        with self.assertRaises(ValueError):
            wd.kernel(1,1,4,0)

    def test_separation(self):
        a=wd.separation(1,1,"1/100","1/10")
        b=wd.separation(1,1,"1/100","1/100")
        self.assertGreater(unpack(b["localization_radius"]),unpack(a["localization_radius"]))
        self.assertEqual(unpack(a["strict_support_separation_required"]),2*unpack(a["localization_radius"]))
        self.assertTrue(wd.verify_separation(1,1,"1/100","1/10",a))
        self.assertFalse(wd.verify_separation(1,1,"1/100","1/10",dict(a,homogeneous_infinite_volume_certified=True)))

    def test_zero_coupling(self):
        c=wd.separation(1,1,0,"1/10")
        self.assertEqual(unpack(c["weight_exponent"]),0)
        self.assertGreater(unpack(c["expectation_error_prefactor"]),0)
        with self.assertRaises(ValueError):
            wd.separation(1,33,0,"1/10")


class SpectralTests(unittest.TestCase):
    def test_visibility(self):
        c=gd.spectral_window(1,2,1,"1/2",2)
        self.assertGreater(unpack(c["spectral_weight_in_budget_lower"]),Q(2,5))
        self.assertTrue(c["finite_energy_visible_if_input_bounds_hold"])
        self.assertFalse(c["inconsistent_with_conditional_gap"])
        self.assertTrue(gd.verify_window(1,2,1,"1/2",2,64,c))
        self.assertFalse(gd.verify_window(1,2,1,"1/2",2,64,dict(c,dense_family_exponential_decay_established=True)))

    def test_inconsistent_and_inconclusive(self):
        self.assertTrue(gd.spectral_window(3,2,1,"1/2",2)["inconsistent_with_conditional_gap"])
        self.assertFalse(gd.spectral_window(1,1,1,0,2)["finite_energy_visible_if_input_bounds_hold"])
        with self.assertRaises(ValueError):
            gd.spectral_window(1,1,1,2,1)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_localized_continuum_clusters"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
