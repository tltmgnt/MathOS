import unittest
from fractions import Fraction as Q
from mathos.research import theta_gamma as tg, completed_xi as cx
from mathos.research import xi_li_determinant as ld
from mathos.research.analytic_intervals import unpack


def interval(b):
    return tuple(map(unpack,b))


class ThetaGammaTests(unittest.TestCase):
    def test_theta_transform(self):
        c=tg.theta("1/2",6,48)
        a,b=interval(c["direct"])
        x,y=interval(c["transformed"])
        self.assertLessEqual(max(a,x),min(b,y))
        self.assertGreater(a,1)
        self.assertTrue(tg.verify_theta("1/2",6,48,c))
        self.assertFalse(tg.verify_theta("1/2",6,48,dict(c,direct_tail=["0","1"])))

    def test_gamma_integer(self):
        c=tg.gamma(5,16,48)
        self.assertEqual(interval(c["interval"]),(24,24))
        self.assertTrue(tg.verify_gamma(5,16,48,c))

    def test_gamma_half(self):
        c=tg.gamma("1/2",64,48)
        a,b=interval(c["interval"])
        self.assertLess(a,Q(1773,1000))
        self.assertGreater(b,Q(1772,1000))
        self.assertLess(b-a,Q(1,20))
        with self.assertRaises(ValueError):
            tg.gamma(0)


class CompletedXiTests(unittest.TestCase):
    def test_endpoints(self):
        for s in (0,1):
            c=cx.xi(s,0,1,2,4,32)
            self.assertEqual(interval(c["xi_box"][0]),(Q(1,2),Q(1,2)))
            self.assertEqual(interval(c["xi_box"][1]),(0,0))

    def test_functional_symmetry(self):
        c=cx.symmetry("1/4",2,1,3,8,48)
        self.assertTrue(cx.verify_symmetry("1/4",2,1,3,8,48,c))
        self.assertEqual(c["direct"]["xi_box"],c["reflected"]["xi_box"])

    def test_actual_critical_sign_change(self):
        c=cx.critical_sign_change(14,15)
        self.assertEqual(c["signs"],[1,-1])
        self.assertEqual(c["status"],"at_least_one_critical_line_zero")
        self.assertFalse(c["uniqueness_certified"])
        self.assertFalse(c["global_zero_count_certified"])

    def test_inconclusive(self):
        c=cx.critical_sign_change(14,15,1,2,4,32)
        self.assertEqual(c["status"],"inconclusive")
        self.assertFalse(cx.verify_sign_change(14,15,1,2,4,32,dict(c,status="at_least_one_critical_line_zero")))

    def test_invalid_window(self):
        with self.assertRaises(ValueError):
            cx.xi(5,0)
        with self.assertRaises(ValueError):
            cx.xi(0,33)


class LiDeterminantTests(unittest.TestCase):
    def test_second_li(self):
        c=ld.second_li()
        a,b=interval(c["lambda_two_interval"])
        self.assertGreater(a,0)
        self.assertLess(a,Q(93,1000))
        self.assertGreater(b,Q(92,1000))
        self.assertFalse(c["all_index_positivity_verified"])

    def test_trace_class_determinant(self):
        c=ld.determinant("1/4","1/4",32,48)
        d=ld.determinant("1/4","1/4",64,48)
        self.assertLess(unpack(d["absolute_tail_upper"]),unpack(c["absolute_tail_upper"]))
        self.assertTrue(ld.verify_determinant("1/4","1/4",32,48,c))
        self.assertFalse(ld.verify_determinant("1/4","1/4",32,48,dict(c,xi_correspondence_verified=True)))
        self.assertEqual(interval(ld.determinant(0,0,4)["determinant_box"][0]),(1,1))

    def test_overlay(self):
        from mathos.research import topological_gaps as t
        c=t.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_completed_xi"]["track_relevance"]),set(t.TRACKS))


if __name__=="__main__":
    unittest.main()
