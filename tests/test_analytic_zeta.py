import unittest
from fractions import Fraction as Q
from mathos.research import zeta_rectangles as zr, zeta_winding as zw
from mathos.research import zeta_prime_side as zp, zeta_li_spectral as zl
from mathos.research.analytic_intervals import unpack


def interval(b):
    return list(map(unpack,b))


class RectangleTests(unittest.TestCase):
    def test_regularized_pole(self):
        B=[1,1,0,0]
        c=zr.enclose(B,8,32)
        self.assertEqual(interval(c["regularized_zeta_box"][0]),[1,1])
        self.assertEqual(interval(c["regularized_zeta_box"][1]),[0,0])
        self.assertTrue(zr.verify(B,8,32,c))

    def test_continuation_at_zero(self):
        c=zr.enclose([0,0,0,0],8,32)
        lo,hi=interval(c["regularized_zeta_box"][0])
        self.assertLessEqual(lo,Q(1,2))
        self.assertGreaterEqual(hi,Q(1,2))
        self.assertLess(hi-lo,Q(1,1000000))
        self.assertEqual(c["status"],"zero_excluded")
        with self.assertRaises(ValueError):
            zr.enclose([-1,0,0,0])

    def test_uniform_rectangle(self):
        B=["99/100","101/100","-1/100","1/100"]
        c=zr.enclose(B,8,32)
        self.assertEqual(c["status"],"zero_excluded")
        self.assertTrue(zr.verify(B,8,32,c))
        self.assertFalse(zr.verify(B,8,32,dict(c,status="inconclusive")))

    def test_winding_around_pole(self):
        B=["99/100","101/100","-1/100","1/100"]
        c=zw.count(B,8,32,4)
        self.assertEqual(c["status"],"certified_count")
        self.assertEqual(c["zero_count"],0)
        self.assertTrue(zw.verify(B,8,32,4,c))
        self.assertFalse(zw.verify(B,8,32,4,dict(c,zero_count=1)))

    def test_crossings(self):
        p=[(-1,-1),(1,-1),(1,1),(-1,1)]
        self.assertEqual(zw._winding(p),1)
        self.assertEqual(zw._winding(p[::-1]),-1)
        self.assertEqual(zw._winding([(1,-1),(2,-1),(2,1),(1,1)]),0)

    def test_inconclusive(self):
        B=[0,2,-10,10]
        c=zw.count(B,2,16,0)
        self.assertEqual(c["status"],"inconclusive")
        self.assertIsNone(c["zero_count"])
        self.assertTrue(zw.verify(B,2,16,0,c))


class PrimeTests(unittest.TestCase):
    def test_euler_tail(self):
        c=zp.euler(2,0,16,40)
        lo,hi=interval(c["zeta_box"][0])
        self.assertLess(lo,Q(1645,1000))
        self.assertGreater(hi,Q(1645,1000))
        self.assertTrue(zp.verify_euler(2,0,16,40,c))
        self.assertFalse(zp.verify_euler(2,0,16,40,dict(c,primes=[])))
        with self.assertRaises(ValueError):
            zp.euler(1,0,16)

    def test_prime_powers(self):
        c=zp.prime_powers(10)
        self.assertEqual(c["powers"],[[2,2],[3,3],[4,2],[5,5],[7,7],[8,2],[9,3]])
        self.assertTrue(zp.verify_prime_powers(10,c))
        d=zp.chebyshev(10,40)
        lo,hi=interval(d["psi_interval"])
        self.assertLess(lo,8)
        self.assertGreater(hi,7)
        self.assertTrue(zp.verify_chebyshev(10,40,d))


class LiSpectralTests(unittest.TestCase):
    def test_actual_first_li(self):
        c=zl.first_li(128,48)
        lo,hi=interval(c["lambda_one_interval"])
        self.assertGreater(lo,0)
        self.assertLess(lo,Q(24,1000))
        self.assertGreater(hi,Q(20,1000))
        self.assertEqual(c["status"],"strictly_positive")
        self.assertFalse(c["all_index_positivity_verified"])
        self.assertTrue(zl.verify_first_li(128,48,c))
        self.assertFalse(zl.verify_first_li(128,48,dict(c,all_index_positivity_verified=True)))

    def test_synthetic_determinant(self):
        c=zl.determinant([2,3,3])
        self.assertEqual(list(map(unpack,c["coefficients_ascending"])),[324,0,153,0,22,0,1])
        self.assertFalse(c["xi_correspondence_verified"])
        self.assertTrue(zl.verify_determinant([2,3,3],c))
        with self.assertRaises(ValueError):
            zl.determinant([0])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_analytic_zeta"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
