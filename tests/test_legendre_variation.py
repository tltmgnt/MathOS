import unittest
from fractions import Fraction as Q
from mathos.research import legendre_periods as lp, legendre_monodromy as lm
from mathos.research import legendre_hodge_loci as hl
from mathos.research.analytic_intervals import unpack


def interval(row):
    return tuple(map(unpack,row))


class PeriodTests(unittest.TestCase):
    def test_square_ratio_and_wronskian(self):
        c=lp.periods("1/2",64,48)
        lo,hi=interval(c["period_ratio_imaginary"])
        self.assertLessEqual(lo,1)
        self.assertGreaterEqual(hi,1)
        self.assertLess(hi-lo,Q(1,100000))
        self.assertTrue(c["independent_solutions_certified"])
        self.assertTrue(lp.verify_periods("1/2",64,48,c))
        self.assertFalse(lp.verify_periods("1/2",64,48,dict(c,independent_solutions_certified=False)))

    def test_picard_fuchs(self):
        c=lp.periods("1/4",128,64)
        for row in c["ode_residuals"]:
            lo,hi=interval(row)
            self.assertLessEqual(lo,0)
            self.assertGreaterEqual(hi,0)
        self.assertEqual(interval(c["connection"][1]),(Q(4,3),Q(-8,3)))
        with self.assertRaises(ValueError):
            lp.periods(0)

    def test_cusp(self):
        c=lp.cusp("1/8",128,64)
        lo,hi=interval(c["uniform_error_interval"])
        self.assertLessEqual(lo,Q(-4,7))
        self.assertEqual(hi,0)
        self.assertTrue(lp.verify_cusp("1/8",128,64,c))


class MonodromyTests(unittest.TestCase):
    def test_loop_relation_and_inverse(self):
        word=[["0",1],["1",1],["infinity",1]]
        c=lm.monodromy(word)
        self.assertEqual(c["action"],[[1,0],[0,1]])
        self.assertTrue(lm.verify_monodromy(word,c))
        self.assertEqual(lm.monodromy([["0",1],["0",-1]])["action"],[[1,0],[0,1]])
        with self.assertRaises(ValueError):
            lm.monodromy([["0",0]])

    def test_all_degenerations(self):
        for name in ("0","1","infinity"):
            c=lm.degeneration(name)
            self.assertEqual(c["weight_dimensions"],[1,1,2])
            self.assertEqual(c["base_change_degree"],2 if name=="infinity" else 1)
            self.assertTrue(lm.verify_degeneration(name,c))


class HodgeLocusTests(unittest.TestCase):
    def test_landen_isogeny(self):
        v=[1,0,2,-1,0,2]
        c=hl.locus("3/4","1/9",v,256,64)
        self.assertEqual(c["imaginary_period_ratio_relation"],[2,1])
        self.assertEqual(c["status"],"algebraic_cycle_realized")
        self.assertEqual(list(map(unpack,c["cycle_coordinates"])),[0,0,1])
        self.assertTrue(hl.verify_locus("3/4","1/9",v,256,64,c))
        self.assertFalse(hl.verify_locus("3/4","1/9",v,256,64,dict(c,complete_hodge_locus_computed=True)))

    def test_diagonal_and_cm(self):
        self.assertEqual(hl.locus("1/3","1/3",[1,0,1,-1,0,1],128)["status"],"algebraic_cycle_realized")
        self.assertEqual(hl.locus("1/2","1/2",[1,1,0,0,1,1],64)["status"],"algebraic_cycle_realized")

    def test_non_hodge_and_inconclusive(self):
        self.assertEqual(hl.locus("1/4","1/3",[0,1,0,0,0,0],64)["status"],"not_hodge")
        # Complementary parameters have reciprocal ratios, but this
        # exact relation is not among the supported divisor witnesses.
        c=hl.locus("1/4","3/4",[0,1,0,0,1,0],128)
        self.assertEqual(c["status"],"inconclusive")
        self.assertIsNone(c["cycle_coordinates"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_legendre_variation"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
