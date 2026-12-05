import unittest
from fractions import Fraction as Q
from mathos.research import xi_zero_isolation as zi, prime_zero_explicit as pe, weil_li_forms as wf
from mathos.research.analytic_intervals import unpack


class ZeroDistributionTests(unittest.TestCase):
    def test_actual_first_zero_isolation(self):
        c=zi.isolate("14.134725","1/10000")
        self.assertEqual(c["status"],"unique_simple_critical_line_zero")
        self.assertEqual(c["zero_count"],1)
        self.assertLess(unpack(c["remainder_upper"]),unpack(c["linear_boundary_lower"]))
        self.assertFalse(c["global_census_verified"])

    def test_inconclusive_isolation(self):
        c=zi.isolate(10,"1/10000",terms=1,end=2,degree=4,bits=32)
        self.assertIsNone(c["zero_count"])
        self.assertTrue(zi.verify_isolation(10,"1/10000","1/100000",1,2,4,32,c))
        self.assertFalse(zi.verify_isolation(10,"1/10000","1/100000",1,2,4,32,dict(c,zero_count=1)))
        with self.assertRaises(ValueError):
            zi.isolate(16,"1/100")

    def test_bounded_census_empty(self):
        bounds=["99/100","101/100","-1/100","1/100"]
        c=zi.census(bounds,[],8,32,4)
        self.assertTrue(c["all_zeros_in_contour_on_line"])
        self.assertEqual(c["unaccounted_multiplicity"],0)
        self.assertFalse(c["global_rh_certified"])
        with self.assertRaises(ValueError):
            zi.census(bounds,[[14,"1/10"]])

    def test_prime_difference(self):
        c=pe.prime_difference(5,1)
        a,b=map(unpack,c["interval"])
        self.assertLess(a,Q(161,100))
        self.assertGreater(b,Q(160,100))
        self.assertTrue(pe.verify_prime(5,1,64,c))

    def test_conditional_explicit_formula(self):
        rows=[["14.1347","14.1348",1]]
        c=pe.comparison(5,1,20,1,rows,8,64)
        self.assertTrue(c["intervals_overlap"])
        self.assertFalse(c["low_zero_census_verified"])
        self.assertFalse(c["global_count_majorant_verified"])
        self.assertTrue(pe.verify_comparison(5,1,20,1,rows,8,64,c))
        self.assertFalse(pe.verify_comparison(5,1,20,1,rows,8,64,dict(c,global_rh_certified=True)))
        with self.assertRaises(ValueError):
            pe.comparison(5,1,10,1,rows)

    def test_weil_positive_and_off_line(self):
        c=wf.finite_weil([-1,1],[[1,"3/5","4/5",2]])
        self.assertEqual(unpack(c["quadratic_value"]),Q(8,5))
        self.assertTrue(wf.verify_weil([-1,1],[[1,"3/5","4/5",2]],c))
        d=wf.finite_weil([-1,1],[[2,1,0,1],["1/2",1,0,1]])
        self.assertEqual(unpack(d["quadratic_value"]),-1)
        self.assertFalse(d["actual_zeta_spectrum_verified"])
        with self.assertRaises(ValueError):
            wf.finite_weil([1],[[1,1,1,1]])

    def test_third_li(self):
        c=wf.third_li()
        a,b=map(unpack,c["lambda_three_interval"])
        self.assertGreater(a,0)
        self.assertLess(a,Q(208,1000))
        self.assertGreater(b,Q(207,1000))
        self.assertFalse(c["all_index_positivity_verified"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_zero_distribution"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
