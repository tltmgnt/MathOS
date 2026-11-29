import unittest
from fractions import Fraction as Q
from mathos.research import continuum_polymer_bounds as pb
from mathos.research import continuum_thermodynamic_limits as tl
from mathos.research import dependency_polymer_replay as dp
from mathos.research.analytic_intervals import unpack


class PolymerTests(unittest.TestCase):
    def test_geometry_and_criterion(self):
        a=pb.criterion(1,1,0)
        self.assertEqual(a["color_count"],16)
        self.assertEqual(a["degree_bound"],48)
        cap=unpack(a["uniform_coupling_cap"])
        b=pb.criterion(1,1,cap)
        self.assertTrue(b["sufficient_condition_holds"])
        self.assertLessEqual(unpack(b["kp_coefficient"]),1)
        self.assertFalse(pb.criterion(1,1,2*cap)["sufficient_condition_holds"])
        self.assertTrue(pb.verify_criterion(1,1,cap,b))
        self.assertFalse(pb.verify_criterion(1,1,cap,dict(b,full_untruncated_plane_certified=True)))

    def test_source_radius(self):
        a=pb.polynomial_source(1,2,0,2)
        b=pb.polynomial_source(1,2,0,4)
        self.assertLess(unpack(b["source_radius"]),unpack(a["source_radius"]))
        self.assertTrue(pb.verify_polynomial_source(1,2,0,4,1,b))
        with self.assertRaises(ValueError):
            pb.polynomial_source(1,1,1,2)

    def test_exact_chain(self):
        c=dp.replay(3,[[0,1],[1,2]],"1/2")
        self.assertEqual(unpack(c["partition"]),Q(25,16))
        self.assertEqual(dict((i,unpack(v)) for i,v in c["connected_activities"]),{3:Q(1,4),6:Q(1,4),7:Q(1,16)})
        self.assertTrue(dp.verify_replay(3,[[0,1],[1,2]],"1/2",c))
        self.assertEqual(list(map(unpack,c["formal_log_coefficients"])),[0,0,Q(1,2),Q(1,16)])

    def test_disconnected_and_invalid(self):
        c=dp.replay(4,[[0,1],[2,3]],"1/2")
        self.assertEqual(unpack(c["partition"]),Q(25,16))
        self.assertEqual(unpack(c["formal_log_coefficients"][4]),Q(-1,16))
        self.assertFalse(dp.verify_replay(4,[[0,1],[2,3]],"1/2",dict(c,partition=["1","1"])))
        with self.assertRaises(ValueError):
            dp.replay(2,[[0,1],[0,1]],0)


class ThermodynamicTests(unittest.TestCase):
    def test_boundary_and_cluster(self):
        a=tl.local(1,1,0,80)
        b=tl.local(1,1,0,81)
        self.assertEqual(unpack(b["connected_correlation_upper"]),unpack(a["connected_correlation_upper"])/2)
        self.assertEqual(unpack(b["boundary_expectation_difference_upper"]),unpack(a["boundary_expectation_difference_upper"])/2)
        self.assertTrue(tl.verify_local(1,1,0,81,0,1,b))
        self.assertFalse(b["arbitrary_exterior_conditioning_certified"])

    def test_moments(self):
        c=tl.local(1,1,0,120,4)
        self.assertIsNone(c["single_cell_marginal_tv_upper"])
        self.assertGreater(unpack(c["local_moment_absolute_upper"]),1)
        self.assertTrue(tl.verify_local(1,1,0,120,4,1,c))
        with self.assertRaises(ValueError):
            tl.local(1,1,1,2)

    def test_pressure(self):
        a=tl.pressure(1,1,0,100)
        b=tl.pressure(1,1,0,200)
        self.assertEqual(unpack(b["boundary_pressure_error_upper"]),unpack(a["boundary_pressure_error_upper"])/2)
        self.assertTrue(tl.verify_pressure(1,1,0,200,b))

    def test_cutoff(self):
        l=unpack(pb.criterion(1,1,0)["uniform_coupling_cap"])
        a=tl.cutoff_stability(1,1,l,10,5)
        b=tl.cutoff_stability(1,1,l,10,6)
        self.assertEqual(unpack(b["density_tv_prefactor"]),unpack(a["density_tv_prefactor"])/2)
        self.assertTrue(tl.verify_cutoff_stability(1,1,l,10,6,b))
        self.assertFalse(tl.verify_cutoff_stability(1,1,l,10,6,dict(b,volume=11)))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_continuum_polymer_thermodynamics"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
