import unittest
from fractions import Fraction as Q
from mathos.research import quartic_borel as qb
from mathos.research import dense_lattice_quartic as dq
from mathos.research import quartic_block_flow as bf
from mathos.research.analytic_intervals import unpack


class BorelTests(unittest.TestCase):
    def test_gevrey(self):
        c=qb.gevrey(1,"1/100",2)
        self.assertEqual(unpack(c["borel_disk_radius_lower"]),Q(1,64))
        self.assertEqual(unpack(c["moment"]),60)
        self.assertEqual(unpack(c["partial_sum"]),Q(94,100))
        self.assertTrue(qb.verify_gevrey(1,"1/100",2,c))
        self.assertFalse(qb.verify_gevrey(1,"1/100",2,dict(c,borel_laplace_identity_positive_axis=False)))

    def test_borel_continuation(self):
        c=qb.quadrature(1,"1/4",6,256,64,64,"borel")
        lo,hi=map(unpack,c["interval"])
        self.assertTrue(-1<=lo<=hi<=1)
        self.assertLess(hi-lo,1)
        self.assertTrue(qb.verify_quadrature(1,"1/4",6,256,64,64,"borel",c))
        # Known Bessel bound at zero and alternating remainder for z=1.
        self.assertEqual(qb._bessel(Q(0),4),(1,1))
        lo,hi=qb._bessel(Q(1),8)
        self.assertTrue(lo<Q(224,1000) and hi>Q(223,1000))

    def test_partition(self):
        c=qb.quadrature(1,"1/100",6,128,16,64,"partition")
        a,b=map(unpack,c["interval"])
        lo,hi=map(unpack,qb.gevrey(1,"1/100",2)["partition_interval"])
        self.assertTrue(a<=hi and lo<=b)
        self.assertLess(b-a,Q(1,5))
        self.assertTrue(qb.verify_quadrature(1,"1/100",6,128,16,64,"partition",c))
        d=qb.laplace(1,"1/100",6,4,5,32,16,48)
        self.assertTrue(qb.verify_laplace(1,"1/100",6,4,5,32,16,48,d))
        self.assertLessEqual(unpack(d["intersection"][0]),unpack(d["intersection"][1]))
        with self.assertRaises(ValueError):
            qb.gevrey(1,-1,2)


class DenseTests(unittest.TestCase):
    def test_criterion(self):
        c=dq.criterion(1,1,"1/24",4)
        self.assertTrue(c["sufficient_condition_holds"])
        self.assertEqual(unpack(c["influence_row_upper"]),Q(8,9))
        self.assertEqual(unpack(c["hessian_lower"]),Q(1,2))
        self.assertTrue(dq.verify_criterion(1,1,"1/24",4,c))
        self.assertFalse(dq.criterion(1,1,"1/23",4)["sufficient_condition_holds"])

    def test_boundary_and_moments(self):
        a=dq.comparison(1,1,"1/48",10,2,4,4)
        b=dq.comparison(1,1,"1/48",20,2,8,4)
        self.assertEqual(unpack(b["boundary_w1_upper"])/unpack(a["boundary_w1_upper"]),Q(8,9)**10)
        self.assertEqual(unpack(a["absolute_moment_2degree_upper"]),96)
        self.assertLess(unpack(b["large_field_probability_upper"]),unpack(a["large_field_probability_upper"]))
        self.assertTrue(dq.verify_comparison(1,1,"1/48",20,2,8,4,64,b))
        with self.assertRaises(ValueError):
            dq.comparison(1,1,1,1)

    def test_scaling_obstruction(self):
        c=dq.counterterm_scaling(1,"1/100","1/12",2)
        self.assertEqual(unpack(c["zero_field_constant_mode_hessian_upper"]),-1)
        self.assertTrue(c["uniform_global_convexity_excluded"])
        self.assertFalse(c["nonexistence_inferred"])
        self.assertTrue(dq.verify_scaling(1,"1/100","1/12",2,c))
        self.assertFalse(dq.verify_scaling(1,"1/100","1/12",2,dict(c,nonexistence_inferred=True)))


class BlockTests(unittest.TestCase):
    def test_gaussian_schur(self):
        c=bf.eliminate(3,2,1,0,1,2)
        self.assertEqual(unpack(c["effective_curvature_lower"]),Q(5,2))
        self.assertEqual(list(map(unpack,c["effective_action_relative_interval"])),[5,6])
        self.assertTrue(bf.verify_eliminate(3,2,1,0,1,2,c))

    def test_interacting_block(self):
        c=bf.eliminate(3,2,1,"1/24",1,1)
        self.assertEqual(unpack(c["effective_curvature_lower"]),Q(11,6))
        self.assertFalse(c["quartic_family_closed_under_elimination"])
        self.assertTrue(bf.verify_eliminate(3,2,1,"1/24",1,1,c))
        with self.assertRaises(ValueError):
            bf.eliminate(3,2,1,1,1,1)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_quartic_borel_dense"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
