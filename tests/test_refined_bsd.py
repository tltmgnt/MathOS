import unittest
from fractions import Fraction as Q
from mathos.research import canonical_heights as ch
from mathos.research import rank_one_saturation as rs
from mathos.research import refined_bsd as rb
from mathos.research import bsd_engine as ec
from mathos.research.analytic_intervals import unpack


P=["25/4","75/8"]
TESTS=[[2,4],[3,3],[5,2]]
PRIMES=[7,11,19]


class HeightTests(unittest.TestCase):
    def test_torsion_height(self):
        for p in (None,[-5,0],[0,0],[5,0]):
            c=ch.height(5,p,2,48)
            self.assertEqual(list(map(unpack,c["height_interval"])),[0,0])
            self.assertTrue(ch.verify_height(5,p,2,48,c))

    def test_quadratic_height(self):
        a=ch.height(5,P,3,48)
        p2=ec.multiply(ec.curve(-25,0),2,P)
        b=ch.height(5,p2,3,48)
        l,h=map(unpack,a["height_interval"])
        u,v=map(unpack,b["height_interval"])
        self.assertGreater(l,0)
        self.assertLessEqual(max(4*l,u),min(4*h,v))
        self.assertFalse(ch.verify_height(5,P,3,48,dict(a,height_interval=[["0","1"],["0","1"]])))

    def test_regulator(self):
        c=ch.regulator(5,[P],3,48)
        self.assertTrue(c["independence_certified"])
        self.assertFalse(c["full_basis_certified"])
        self.assertTrue(ch.verify_regulator(5,[P],3,48,c))
        d=ch.regulator(5,[P,P],3,48)
        self.assertFalse(d["independence_certified"])
        self.assertEqual(unpack(d["determinant_interval"][0]),0)

    def test_rank_one_saturation(self):
        c=rs.saturate(5,P,TESTS,PRIMES,4,48)
        self.assertTrue(c["full_basis_certified"])
        self.assertTrue(rs.verify_saturation(5,P,TESTS,PRIMES,4,48,256,c))
        self.assertFalse(rs.saturate(5,P,TESTS,PRIMES,4,48,1)["full_basis_certified"])


class RefinedTests(unittest.TestCase):
    def test_period(self):
        c=rb.period(1,8,64)
        lo,hi=map(unpack,c["total_real_period"])
        self.assertGreater(lo,Q(524,100))
        self.assertLess(hi,Q(525,100))
        self.assertTrue(rb.verify_period(1,8,64,c))

    def test_tamagawa(self):
        c=rb.local_invariants(15)
        self.assertEqual(c["discriminant"],64*15**6)
        self.assertEqual(c["tamagawa_product"],32)
        self.assertEqual([v["prime"] for v in c["bad_primes"]],[2,3,5])
        self.assertTrue(rb.verify_local(15,c))
        self.assertFalse(rb.verify_local(15,dict(c,tamagawa_product=16)))

    def test_sha_two(self):
        c=rb.sha_two_bound(5,[P],TESTS)
        self.assertTrue(c["sha_two_torsion_trivial"])
        self.assertFalse(c["sha_finiteness_certified"])
        self.assertTrue(rb.verify_sha_two(5,[P],TESTS,c))

    def test_rank_zero_quotient(self):
        c=rb.compare(1,[],[[2,4]],PRIMES,24,3,48,8,4)
        self.assertTrue(c["full_basis_certified"])
        self.assertEqual(c["compatible_positive_square_orders"],[1])
        self.assertFalse(c["actual_sha_order_certified"])
        self.assertFalse(c["refined_bsd_certified"])
        self.assertFalse(rb.verify_comparison(1,[],[[2,4]],PRIMES,24,3,48,8,4,
                                             dict(c,actual_sha_order_certified=True)))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            ch.height(5,[1,1])
        with self.assertRaises(ValueError):
            rb.period(9)
        with self.assertRaises(ValueError):
            rs.saturate(5,P,TESTS,PRIMES,cap=0)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_refined_bsd"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
