import unittest
from fractions import Fraction as Q
from mathos.research import wick_quartic_cutoff as wc
from mathos.research import quartic_schwinger_quadrature as sq
from mathos.research import quartic_hamiltonian as qh
from mathos.research.analytic_intervals import unpack


class CutoffTests(unittest.TestCase):
    def test_cutoff_modulus(self):
        a=wc.cutoff(1,"1/100",1,100,2)
        b=wc.cutoff(1,"1/100",1,10000,2)
        self.assertEqual(unpack(a["action_difference_l2_squared_upper"]),Q(48,62500))
        self.assertEqual(a["gaussian_even_moment_bound"],3)
        self.assertLess(unpack(b["schwinger_moment_error_upper"]),unpack(a["schwinger_moment_error_upper"])/9)
        self.assertTrue(wc.verify_cutoff(1,"1/100",1,100,2,64,a))
        self.assertFalse(wc.verify_cutoff(1,"1/100",1,100,2,64,dict(a,reflection_symmetric_trapezoid=False)))

    def test_reflection(self):
        ms=[[],[0],[1,1]]
        cs=[1,-2,3]
        a=wc.reflection(1,"1/100",1,100,ms,cs)
        b=wc.reflection(1,"1/100",1,10000,ms,cs)
        self.assertTrue(a["reflection_nonnegative_by_markov_factorization"])
        self.assertLess(unpack(b["quadratic_form_error_upper"]),unpack(a["quadratic_form_error_upper"])/9)
        self.assertTrue(wc.verify_reflection(1,"1/100",1,100,ms,cs,64,a))
        with self.assertRaises(ValueError):
            wc.reflection(1,0,1,4,[[-1]],[1])

    def test_tightness(self):
        c=wc.tightness(1,"1/100",1,10,20)
        self.assertLess(unpack(c["exception_probability_upper"]),Q(1,50))
        self.assertTrue(c["uniform_over_all_trapezoid_cutoffs"])
        self.assertTrue(wc.verify_tightness(1,"1/100",1,10,20,64,c))

    def test_free_and_invalid(self):
        self.assertEqual(unpack(wc.cutoff(1,0,1,2,4)["schwinger_moment_error_upper"]),0)
        with self.assertRaises(ValueError):
            wc.cutoff(1,-1,1,1)
        with self.assertRaises(ValueError):
            wc.cutoff(1,1,1,0)


class QuadratureTests(unittest.TestCase):
    def test_free_moment(self):
        c=sq.moment(1,0,1,1,[0,0],5,16,48)
        self.assertEqual(list(map(unpack,c["partition_interval"])),[1,1])
        lo,hi=map(unpack,c["continuum_moment_interval"])
        self.assertTrue(0<=lo<=1<=hi)
        self.assertTrue(sq.verify_moment(1,0,1,1,[0,0],5,16,48,c))

    def test_interacting_odd_and_even(self):
        c=sq.moment(1,"1/100",1,1,[0],5,12,48)
        self.assertEqual(list(map(unpack,c["continuum_moment_interval"])),[0,0])
        d=sq.moment(1,"1/100",1,1,[0,0],5,12,48)
        lo,hi=map(unpack,d["partition_interval"])
        self.assertTrue(0<lo<=hi<=1)
        lo,hi=map(unpack,d["continuum_moment_interval"])
        self.assertTrue(0<=lo<=hi)
        self.assertFalse(sq.verify_moment(1,"1/100",1,1,[0,0],5,12,48,dict(d,bins=13)))
        with self.assertRaises(ValueError):
            sq.moment(1,1,1,1,[2])


class HamiltonianTests(unittest.TestCase):
    def test_gap_and_cluster(self):
        c=qh.gap(2,"1/12",10,4)
        self.assertEqual(unpack(c["gap_lower"]),Q(3,2))
        self.assertEqual(unpack(c["ground_overlap_squared_lower"]),Q(3,4))
        self.assertLess(unpack(c["bounded_block_expectation_error_upper"]),Q(1,1000))
        self.assertLess(unpack(c["centered_unit_observable_cluster_upper"]),Q(1,100))
        self.assertTrue(qh.verify_gap(2,"1/12",10,4,64,c))

    def test_gap_reject(self):
        with self.assertRaises(ValueError):
            qh.gap(1,"1/6",1,1)
        c=qh.gap(1,0,0,0)
        self.assertEqual(unpack(c["gap_lower"]),1)
        self.assertFalse(qh.verify_gap(1,0,0,0,64,dict(c,gap_lower=["2","1"])))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_constructive_schwinger"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
