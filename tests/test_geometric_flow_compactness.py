import unittest
from fractions import Fraction as Q
from mathos.research import torus_ricci_estimates as tr, discrete_log_flow as dl
from mathos.research import rosenau_flow as rf
from mathos.research.analytic_intervals import unpack


class TorusTests(unittest.TestCase):
    def test_decay_and_equicontinuity(self):
        P=[[[1],"1/2"]]
        c=tr.estimates(1,P,0,1,48)
        d=tr.estimates(1,P,30,"1/8",48)
        self.assertEqual(list(map(unpack,c["density_bounds"])),[Q(1,2),Q(3,2)])
        self.assertEqual(unpack(c["initial_l2_squared"]),Q(1,8))
        self.assertEqual(unpack(c["density_lipschitz_upper"]),Q(3,2))
        self.assertLess(unpack(d["l2_squared_upper"]),Q(1,100000))
        self.assertLess(unpack(d["uniform_distance_to_flat_upper"]),Q(1,4))
        self.assertTrue(tr.verify_estimates(1,P,30,"1/8",48,d))

    def test_hminus1(self):
        P=[[[2],"1/2"]]
        c=tr.stability(1,P,[])
        self.assertEqual(unpack(c["initial_hminus1_squared"]),Q(1,32))
        self.assertEqual(unpack(c["integrated_l2_squared_upper"]),Q(3,32))
        self.assertTrue(tr.verify_stability(1,P,[],c))
        self.assertTrue(tr.stability(1,P,P)["uniqueness_for_same_initial_data"])
        self.assertFalse(tr.verify_stability(1,P,[],dict(c,uniqueness_for_same_initial_data=True)))

    def test_flat_and_invalid(self):
        c=tr.estimates(2,[],1)
        self.assertEqual(unpack(c["uniform_distance_to_flat_upper"]),0)
        with self.assertRaises(ValueError):
            tr.estimates(1,[[[1],1]],1)


class DiscreteTests(unittest.TestCase):
    def test_step_and_decay(self):
        u=[1,2,1,2]
        c=dl.evolve(u,"1/4",1,3)
        self.assertEqual(list(map(unpack,c["trajectory"][1]["state"])),[Q(4,3),Q(5,3)]*2)
        self.assertEqual(unpack(c["trajectory"][1]["variance"]),Q(1,36))
        self.assertTrue(dl.verify_evolution(u,"1/4",1,3,c))
        self.assertFalse(c["continuum_error_certified"])
        self.assertFalse(dl.verify_evolution(u,"1/4",1,3,dict(c,continuum_error_certified=True)))

    def test_constant_and_cfl(self):
        c=dl.evolve([2,2,2],"1/2",1,3)
        self.assertTrue(all(unpack(x["variance"])==0 for x in c["trajectory"]))
        with self.assertRaises(ValueError):
            dl.evolve([1,2,1],"1/3",1,1)


class RosenauTests(unittest.TestCase):
    def test_pde_and_curvature(self):
        c=rf.snapshot(1,2,64)
        lo,hi=map(unpack,c["pde_residual"])
        self.assertLessEqual(lo,0)
        self.assertGreaterEqual(hi,0)
        lo,hi=map(unpack,c["gaussian_curvature"])
        m,M=map(unpack,c["global_curvature_bounds"])
        self.assertGreaterEqual(lo,m)
        self.assertLessEqual(hi,M)
        self.assertTrue(rf.verify_snapshot(1,2,64,c))

    def test_round_limit(self):
        c=rf.snapshot("1/100",0,64)
        self.assertLess(unpack(c["rescaled_round_error_upper"]),Q(1,10000))
        self.assertLess(unpack(c["scaled_curvature_round_error_upper"]),Q(1,10000))
        self.assertEqual(unpack(c["area_over_8pi"]),Q(1,100))

    def test_cylinder_limit_and_invalid(self):
        c=rf.snapshot(12,1,64)
        self.assertLess(unpack(c["local_cylinder_error_upper"]),Q(1,10000))
        with self.assertRaises(ValueError):
            rf.snapshot(0)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_geometric_flow_compactness"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
