import unittest
from fractions import Fraction as Q
from mathos.research import split_two_descent as sd
from mathos.research import elliptic_torsion_extensions as et
from mathos.research import congruent_lfunction as lf
from mathos.research import bsd_engine as ec
from mathos.research.analytic_intervals import unpack


class DescentTests(unittest.TestCase):
    def test_rank_zero(self):
        c=sd.rank_bounds([-1,0,1],[],[[2,4]])
        self.assertEqual((c["rank_lower"],c["rank_upper"]),(0,0))
        self.assertEqual(c["candidate_count"],4)
        self.assertTrue(sd.verify_rank([-1,0,1],[],[[2,4]],c))
        self.assertFalse(sd.verify_rank([-1,0,1],[],[[2,4]],dict(c,rank_upper=1)))
        self.assertFalse(c["full_selmer_group_computed"])

    def test_rank_one(self):
        pts=[["25/4","75/8"]]
        c=sd.rank_bounds([-5,0,5],pts,[[2,4],[3,3],[5,2]])
        self.assertEqual((c["rank_lower"],c["rank_upper"]),(1,1))
        self.assertEqual(c["candidate_count"],8)
        self.assertIn([5,1,5],c["point_images"])
        self.assertTrue(sd.verify_rank([-5,0,5],pts,[[2,4],[3,3],[5,2]],c))

    def test_invalid_points_and_local_tests(self):
        for roots in ([0,0,0],[-1,0,2],[1,0,-1]):
            with self.assertRaises(ValueError):
                sd.rank_bounds(roots,[],[])
        with self.assertRaises(ValueError):
            sd.rank_bounds([-1,0,1],[[2,1]],[])
        with self.assertRaises(ValueError):
            sd.rank_bounds([-1,0,1],[],[[4,1]])

    def test_incomplete_lower_bound(self):
        c=sd.rank_bounds([-5,0,5],[],[[2,4]])
        self.assertEqual((c["rank_lower"],c["rank_upper"]),(0,1))
        self.assertFalse(c["rank_exact"])


class TorsionExtensionTests(unittest.TestCase):
    def test_full_torsion(self):
        E=ec.curve(-1,0)
        ps=[None,[-1,0],[0,0],[1,0]]
        c=et.torsion_subgroup(E,ps,[7,11,19])
        self.assertEqual(c["order"],4)
        self.assertTrue(c["full_torsion_certified"])
        self.assertTrue(et.verify_torsion(E,ps,[7,11,19],c))
        self.assertFalse(et.verify_torsion(E,ps,[7,11,19],dict(c,order=8)))
        self.assertFalse(et.torsion_subgroup(E,[None],[7,11,19])["full_torsion_certified"])
        with self.assertRaises(ValueError):
            et.torsion_subgroup(E,[None,[-1,0],[0,0]],[7,11,19])

    def test_extension_counts(self):
        E=ec.curve(-1,0)
        c=et.extension_counts(E,5,3)
        self.assertEqual(c["frobenius_power_traces"],[-2,-6,22])
        self.assertEqual(c["extension_point_counts"],[8,32,104])
        self.assertTrue(et.verify_extension(E,5,3,c))
        with self.assertRaises(ValueError):
            et.extension_counts(E,2,3)


class LFunctionTests(unittest.TestCase):
    def test_coefficients_and_bad_primes(self):
        c=lf.coefficients(1,25)
        self.assertEqual(c["conductor"],32)
        self.assertEqual(c["root_number"],1)
        self.assertEqual(c["coefficients"][:5],[1,0,0,0,-2])
        self.assertEqual(c["coefficients"][24],-1)
        self.assertTrue(lf.verify_coefficients(1,25,c))
        d=lf.coefficients(5,25)
        self.assertEqual(d["conductor"],800)
        self.assertEqual(d["root_number"],-1)
        self.assertEqual(d["coefficients"][24],0)
        with self.assertRaises(ValueError):
            lf.coefficients(9,10)

    def test_central_rank_zero(self):
        c=lf.central(1,24,48,8,4)
        lo,hi=map(unpack,c["interval"])
        self.assertGreater(lo,Q(65,100))
        self.assertLess(hi,Q(66,100))
        self.assertEqual(c["analytic_rank"],0)
        self.assertTrue(lf.verify_central(1,24,48,8,4,c))

    def test_rank_comparison_five(self):
        pts=[["25/4","75/8"]]
        c=lf.compare_rank(5,pts,[[2,4],[3,3],[5,2]],64,48,24,16)
        self.assertEqual(c["analytic"]["target"],"L'(1)")
        self.assertTrue(c["analytic"]["central_value_exact_zero"])
        self.assertGreater(unpack(c["analytic"]["interval"][0]),0)
        self.assertEqual(c["analytic"]["analytic_rank"],1)
        self.assertTrue(c["rank_equality_certified"])
        self.assertFalse(c["global_bsd_certified"])
        self.assertFalse(c["leading_coefficient_formula_certified"])
        self.assertFalse(lf.verify_comparison(5,pts,[[2,4],[3,3],[5,2]],64,48,24,16,
                                             dict(c,global_bsd_certified=True)))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_arithmetic_descent"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
