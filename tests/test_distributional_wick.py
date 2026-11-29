import unittest
from fractions import Fraction as Q
from mathos.research import torus_gaussian_field as gf
from mathos.research import torus_wick_chaos as wc
from mathos.research import wick_gibbs_limit as gl
from mathos.research.analytic_intervals import unpack


class GaussianTests(unittest.TestCase):
    def test_variance_and_tail(self):
        c=gf.estimates(1,1,"1/10")
        self.assertEqual(unpack(c["point_variance"]),Q(13,3))
        self.assertEqual(unpack(c["compact_h_minus_one_radius_squared"]),130)
        self.assertEqual(unpack(c["h_minus_one_tail_squared_upper"]),4)
        self.assertTrue(gf.verify_estimates(1,1,"1/10",c))
        self.assertGreater(unpack(gf.estimates(1,8,"1/10")["point_variance"]),Q(13,3))
        self.assertFalse(gf.verify_estimates(1,1,"1/10",dict(c,point_variance_diverges=False)))

    def test_covariance(self):
        fs=[[[[0,0],"constant",1],[[2,0],"cos",2]],[[[2,0],"cos",1]]]
        c=gf.covariance(1,fs,1)
        self.assertEqual(unpack(c["limit"]["entries"][0][0]),Q(9,5))
        self.assertEqual(unpack(c["omitted"]["entries"][0][1]),Q(2,5))
        self.assertTrue(gf.verify_covariance(1,fs,1,c))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            gf.estimates(0,1,"1/10")
        with self.assertRaises(ValueError):
            gf.covariance(1,[[[[-1,0],"cos",1]]],1)


class ChaosTests(unittest.TestCase):
    def test_integrated_square(self):
        c=wc.moments(1,2,1,2)
        self.assertEqual(unpack(c["variances"][0]),Q(44,9))
        self.assertEqual(c["cross_covariance"],c["variances"][0])
        self.assertGreater(unpack(c["difference_variance"]),0)
        self.assertTrue(wc.verify_moments(1,2,1,2,c))

    def test_quartic(self):
        c=wc.moments(1,4,1,2)
        self.assertGreater(unpack(c["variances"][0]),0)
        self.assertGreater(unpack(c["difference_variance"]),0)
        self.assertEqual(unpack(wc.moments(1,4,1,1)["difference_variance"]),0)
        self.assertFalse(wc.verify_moments(1,4,1,2,dict(c,cross_covariance=["0","1"])))

    def test_modulus(self):
        a=wc.modulus(1,4,10)
        b=wc.modulus(1,4,100)
        self.assertLess(unpack(b["wick_difference_l2_upper"]),unpack(a["wick_difference_l2_upper"])/100)
        self.assertTrue(wc.verify_modulus(1,4,100,1,b))
        with self.assertRaises(ValueError):
            wc.modulus(1,5,1)


class GibbsTests(unittest.TestCase):
    def test_nelson_tail(self):
        c=gl.integrability(1,"1/100")
        k=c["initial_tail_level"]
        self.assertGreaterEqual(k,80)
        self.assertLessEqual(Q(1,100)*gl._threshold(Q(1),k+1),Q(k**3,2))
        self.assertTrue(gl.verify_integrability(1,"1/100",c))

    def test_gibbs_limit(self):
        c=gl.gibbs_limit(1,"1/100","1/10")
        d=gl.gibbs_limit(1,"1/100","1/100")
        self.assertGreater(d["sufficient_dyadic_level"],c["sufficient_dyadic_level"])
        self.assertTrue(c["reflection_positive_via_spatial_cutoff"])
        self.assertFalse(c["sharp_time_fourier_cutoff_reflection_certified"])
        self.assertTrue(gl.verify_limit(1,"1/100","1/10",c))
        self.assertFalse(gl.verify_limit(1,"1/100","1/10",dict(c,infinite_volume_or_gauge_mass_gap_certified=True)))
        self.assertEqual(gl.gibbs_limit(1,0,"1/10")["sufficient_dyadic_level"],0)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_distributional_wick"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
