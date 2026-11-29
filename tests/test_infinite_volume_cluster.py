import unittest
from fractions import Fraction as Q
from mathos.research import infinite_lattice_gaussian as gg
from mathos.research import lattice_scalar_cluster as sc
from mathos.research import scalar_polymer_pressure as pp
from mathos.research.analytic_intervals import unpack


class GaussianTests(unittest.TestCase):
    def test_walk_and_tail(self):
        c=gg.green(1,[0,0],[0,0],2)
        self.assertEqual(c["walk_counts"],[1,0,4])
        self.assertEqual(unpack(c["covariance_interval"][0]),Q(29,125))
        self.assertEqual(unpack(c["geometric_tail_upper"]),Q(64,125))
        self.assertTrue(gg.verify_green(1,[0,0],[0,0],2,None,c))
        self.assertFalse(gg.verify_green(1,[0,0],[0,0],2,None,dict(c,walk_counts=[1,0,3])))

    def test_killed_boundary_and_distance(self):
        c=gg.green(1,[0,0],[0,0],4,0)
        self.assertEqual(c["walk_counts"],[1,0,0,0,0])
        self.assertEqual(unpack(c["infinite_volume_difference_upper"]),Q(16,25))
        a=gg.green(1,[0,0],[1,0],4,2)
        self.assertEqual(a["walk_counts"],[0,1,0,9,0])
        self.assertEqual(unpack(a["infinite_volume_difference_upper"]),Q(4,5)**5)
        with self.assertRaises(ValueError):
            gg.green(1,[0,0],[1,0],4,0)


class ScalarTests(unittest.TestCase):
    def test_cycle_moments(self):
        r=Q(1,5)
        c=sc.moment([2,2],r,[[0,1],[1,1]])
        self.assertEqual(unpack(c["normalized_partition"]),1+r**4)
        self.assertEqual(unpack(c["scalar_moment"]),(r+r**3)/(1+r**4))
        self.assertEqual(unpack(sc.moment([2,2],r,[[0,1],[3,1]])["scalar_moment"]),2*r*r/(1+r**4))
        self.assertTrue(sc.verify_moment([2,2],r,[[0,1],[1,1]],c))

    def test_magnitude_and_symmetry(self):
        self.assertEqual(unpack(sc.moment([1,2],"1/5",[[0,2],[0,2],[1,2]])["scalar_moment"]),48)
        self.assertEqual(unpack(sc.moment([2,2],"1/5",[[0,3]])["scalar_moment"]),0)
        with self.assertRaises(ValueError):
            sc.moment([5,5],0,[])

    def test_comparison_and_infinite_moment(self):
        c=sc.comparison("1/16",2,3,4)
        self.assertEqual(unpack(c["local_marginal_tv_upper"]),Q(1,24))
        self.assertEqual(unpack(c["time_decay_rate_lower"]),Q(3,4))
        self.assertTrue(sc.verify_comparison("1/16",2,3,4,c))
        self.assertFalse(sc.verify_comparison("1/16",2,3,4,dict(c,continuum_gap_certified=True)))
        d=sc.infinite_moment([3,3],"1/100",[[4,2]])
        self.assertEqual(d["distance_to_exterior"],2)
        lo,hi=map(unpack,d["infinite_moment_interval"])
        self.assertTrue(lo<=2<=hi)
        self.assertTrue(sc.verify_infinite_moment([3,3],"1/100",[[4,2]],d))
        with self.assertRaises(ValueError):
            sc.comparison("1/4",1,1,1)

    def test_reflection(self):
        c=sc.reflection("1/5",2,[0,1,2,3,1])
        self.assertEqual(unpack(c["reflection_gram"]["entries"][0][0]),1)
        self.assertEqual(list(map(unpack,c["temporal_eigenvalues_by_mask"])),[1,Q(1,5),Q(1,5),Q(1,25)])
        self.assertTrue(sc.verify_reflection("1/5",2,[0,1,2,3,1],c))
        self.assertFalse(sc.verify_reflection("1/5",2,[0,1,2,3,1],dict(c,width=3)))


class PolymerTests(unittest.TestCase):
    def test_cluster(self):
        a=pp.cluster("1/1000",4)
        b=pp.cluster("1/1000",10)
        self.assertTrue(a["absolute_log_cluster_convergence_under_KP"])
        self.assertLess(unpack(b["weighted_activity_tail_upper"]),unpack(a["weighted_activity_tail_upper"]))
        self.assertTrue(pp.verify_cluster("1/1000",10,b))
        self.assertFalse(pp.cluster("1/10",4)["absolute_log_cluster_convergence_under_KP"])

    def test_pressure(self):
        c=pp.pressure("1/10",2,48)
        self.assertEqual(unpack(c["finite_partition"]),Q(10001,10000))
        self.assertEqual(unpack(c["boundary_error_upper"]),Q(1,9))
        lo,hi=map(unpack,c["infinite_pressure_interval"])
        self.assertTrue(0<=lo<=hi)
        self.assertTrue(pp.verify_pressure("1/10",2,48,c))
        self.assertEqual(list(map(unpack,pp.pressure(0,1)["infinite_pressure_interval"])),[0,0])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_infinite_volume_cluster"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
