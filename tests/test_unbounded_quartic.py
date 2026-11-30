import unittest
from fractions import Fraction as Q
from mathos.research import sparse_quartic_stability as st
from mathos.research import sparse_quartic_limits as lm
from mathos.research import wick_connected_diagrams as wd
from mathos.research.analytic_intervals import unpack


class StabilityTests(unittest.TestCase):
    def test_uniform_criterion(self):
        c=st.criterion(1,"1/48")
        self.assertTrue(c["sufficient_condition_holds"])
        self.assertEqual(unpack(c["conditional_influence_row_upper"]),Q(2,7))
        self.assertLessEqual(unpack(c["weighted_offdiagonal_covariance_row_upper"]),Q(1,65536))
        self.assertTrue(st.verify_criterion(1,"1/48",None,c))
        self.assertFalse(st.verify_criterion(1,"1/48",None,dict(c,local_unsmeared_phi4_certified=True)))
        self.assertFalse(st.criterion(1,"1/47")["sufficient_condition_holds"])
        with self.assertRaises(ValueError):
            st.criterion(1,0,1)

    def test_large_field(self):
        a=st.moments(1,"1/96",2,4)
        b=st.moments(1,"1/96",2,8)
        self.assertEqual(unpack(a["absolute_moment_2degree_upper"]),96)
        self.assertLess(unpack(b["large_field_probability_upper"]),unpack(a["large_field_probability_upper"])/100)
        self.assertTrue(st.verify_moments(1,"1/96",2,8,None,64,b))
        with self.assertRaises(ValueError):
            st.moments(1,1,2,1)


class LimitTests(unittest.TestCase):
    def test_boundary(self):
        a=lm.boundary(1,"1/96",32)
        b=lm.boundary(1,"1/96",128)
        self.assertLess(unpack(b["one_site_wasserstein_error_upper"]),unpack(a["one_site_wasserstein_error_upper"])/100)
        self.assertTrue(lm.verify_boundary(1,"1/96",128,None,64,b))
        self.assertFalse(b["arbitrary_conditioned_boundary_certified"])
        c=lm.linear_response(1,"1/96",128)
        self.assertLess(unpack(c["coordinate_covariance_absolute_upper"]),Q(1,1000))
        self.assertTrue(lm.verify_linear_response(1,"1/96",128,None,64,c))

    def test_radius(self):
        a=lm.removal(1,"1/96",32)
        b=lm.removal(1,"1/96",256)
        self.assertLess(unpack(b["one_site_wasserstein_error_upper"]),unpack(a["one_site_wasserstein_error_upper"])/100)
        self.assertTrue(lm.verify_removal(1,"1/96",256,None,64,b))
        self.assertFalse(lm.verify_removal(1,"1/96",256,None,64,dict(b,fixed_positive_coupling_allowed=False)))

    def test_uv(self):
        a=lm.ultraviolet(1,"1/96",40)
        b=lm.ultraviolet(1,"1/96",41)
        self.assertEqual(unpack(b["covariance_row_difference_upper"]),unpack(a["covariance_row_difference_upper"])/2)
        self.assertEqual(unpack(b["one_site_wasserstein_error_upper"]),unpack(a["one_site_wasserstein_error_upper"])/2)
        self.assertTrue(lm.verify_ultraviolet(1,"1/96",41,None,b))
        with self.assertRaises(ValueError):
            lm.ultraviolet(1,0,3)


class DiagramTests(unittest.TestCase):
    def test_pair_and_triangle(self):
        a=wd.diagrams(2,4,"1/2")
        b=wd.diagrams(3,4,"1/2")
        self.assertEqual(unpack(a["connected_cumulant"]),Q(24,16))
        self.assertEqual(unpack(b["connected_pairing_count"]),1728)
        self.assertEqual(unpack(b["connected_cumulant"]),27)
        self.assertTrue(wd.verify_diagrams(3,4,"1/2",b))

    def test_disconnected(self):
        a=wd.diagrams(4,2,1)
        self.assertEqual(unpack(a["connected_pairing_count"]),48)
        self.assertEqual(unpack(a["disconnected_pairing_count"]),12)
        self.assertEqual(unpack(a["ordinary_moment"]),60)
        self.assertEqual(unpack(wd.diagrams(3,1,1)["ordinary_moment"]),0)
        self.assertFalse(wd.verify_diagrams(4,2,1,dict(a,vertices=3)))

    def test_perturbation(self):
        a=wd.perturbation(1,5)
        b=wd.perturbation(1,6)
        self.assertEqual(unpack(b["coefficient_lower"])/unpack(a["coefficient_lower"]),
                         unpack(a["successive_lower_bound_ratio"]))
        self.assertGreater(unpack(b["absolute_taylor_coefficient"]),unpack(b["coefficient_lower"]))
        self.assertTrue(wd.verify_perturbation(1,6,b))
        with self.assertRaises(ValueError):
            wd.perturbation(0,5)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_unbounded_quartic"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
