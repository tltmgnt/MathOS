import unittest
from fractions import Fraction as Q

from mathos.research import compact_haar_characters as hc
from mathos.research import planar_nonabelian_gauge as pg
from mathos.research import gauge_strong_coupling as sc
from mathos.research.analytic_intervals import unpack


class HaarTests(unittest.TestCase):
    def test_su2_tensor_and_haar(self):
        c=hc.tensor(2,[1,1,1,1])
        self.assertEqual(c["multiplicities"],[[0,2],[2,3],[4,1]])
        self.assertEqual(c["haar_integral"],2)
        self.assertTrue(hc.verify_tensor(2,[1,1,1,1],c))
        self.assertEqual(hc.tensor(2,[3,3])["haar_integral"],1)
        self.assertEqual(hc.tensor(2,[1,1,1])["haar_integral"],0)
        self.assertFalse(hc.verify_tensor(2,[1,1,1,1],dict(c,haar_integral=3)))

    def test_su3_fundamental_and_dual(self):
        self.assertEqual(hc.tensor(3,[1,1])["multiplicities"],[[[0,1],1],[[2,0],1]])
        self.assertEqual(hc.tensor(3,[1,-1])["multiplicities"],[[[0,0],1],[[1,1],1]])
        self.assertEqual(hc.tensor(3,[1,1,1])["haar_integral"],1)
        c=hc.tensor(3,[1,1,-1,-1])
        self.assertEqual(c["haar_integral"],2)
        self.assertTrue(hc.verify_tensor(3,[1,1,-1,-1],c))

    def test_positive_character_density(self):
        rows=[[[1,0],"1/12"],[[0,1],"1/12"]]
        c=hc.density(3,rows)
        self.assertEqual(unpack(c["envelope"]),Q(1,2))
        self.assertEqual(unpack(c["fourier_sectors"][0]["eigenvalue"]),Q(1,36))
        self.assertTrue(hc.verify_density(3,rows,c))
        for bad in ([[[1,0],"1/12"]],[[[1,0],"1/6"],[[0,1],"1/6"]],[[[0,0],"1/10"]]):
            with self.assertRaises(ValueError):
                hc.density(3,bad)
        with self.assertRaises(ValueError):
            hc.density(2,[[1,"-1/4"]])

    def test_exact_block_convolution(self):
        rows=[[1,"1/4"],[2,"1/12"]]
        c=hc.convolution(2,rows,4)
        self.assertTrue(hc.verify_convolution(2,rows,4,c))
        self.assertEqual(unpack(c["output"]["fourier_sectors"][0]["eigenvalue"]),Q(1,8)**4)
        self.assertEqual(pg.block(2,rows,2)["convolution"],c)


class PlanarTests(unittest.TestCase):
    def test_planar_area_and_character_absence(self):
        rows=[[[1,0],"1/12"],[[0,1],"1/12"]]
        c=pg.rectangle(3,[4,5],rows,[1,1,3,4],[1,0])
        self.assertEqual(c["area"],6)
        self.assertEqual(c["perimeter"],10)
        self.assertEqual(unpack(c["normalized_character_expectation"]),Q(1,36)**6)
        self.assertTrue(pg.verify_rectangle(3,[4,5],rows,[1,1,3,4],[1,0],c))
        self.assertEqual(unpack(pg.rectangle(3,[4,5],rows,[0,0,1,1],[1,1])["normalized_character_expectation"]),0)
        self.assertEqual(unpack(pg.rectangle(3,[4,5],rows,[0,0,1,1],[0,0])["normalized_character_expectation"]),1)
        with self.assertRaises(ValueError):
            pg.rectangle(3,[4,5],rows,[0,0,5,1],[1,0])

    def test_reflection_and_null_sectors(self):
        rows=[[1,"1/4"]]
        insertions=[[1,[[0,1]]],[1,[[1,1]]],[2,[[1,8]]],[1,[[2,1]]]]
        c=pg.reflection(2,rows,1,insertions)
        self.assertEqual(c["quotient_dimension"],2)
        self.assertEqual(c["model"]["nonnull_dimension"],5)
        self.assertEqual(unpack(c["model"]["positive_sector_gap_lower"]),Q(7,8))
        self.assertTrue(pg.verify_reflection(2,rows,1,insertions,c))
        self.assertFalse(pg.verify_reflection(2,rows,1,insertions,dict(c,quotient_dimension=4)))
        self.assertFalse(c["model"]["physical_gauge_gap_certified"])

    def test_markov_correlation(self):
        rows=[[1,"1/4"]]
        c=pg.correlation(2,rows,1,5)
        self.assertEqual(unpack(c["connected"]),Q(1,8)**5)
        self.assertTrue(pg.verify_correlation(2,rows,1,5,c))
        self.assertEqual(unpack(pg.correlation(2,rows,2,0)["connected"]),1)
        self.assertEqual(unpack(pg.correlation(2,rows,2,1)["connected"]),0)
        self.assertIsNone(pg.transfer(2,[],1)["positive_sector_gap_lower"])

    def test_scaling_barrier(self):
        rows=[[1,"1/4"]]
        c=pg.scaling_obstruction(2,rows,1,"1/10",1)
        self.assertEqual(unpack(c["uniform_wilson_upper"]),Q(1,8)**10)
        self.assertEqual(unpack(c["tension_lower"]),Q(35,4))
        self.assertTrue(pg.verify_scaling(2,rows,1,"1/10",1,c))
        self.assertFalse(c["continuum_mass_gap_certified"])


class StrongCouplingTests(unittest.TestCase):
    def test_cluster_and_tail(self):
        rows=[[1,"1/20000"]]
        c=sc.cluster(2,4,rows)
        self.assertEqual(c["adjacency_degree_upper"],20)
        self.assertEqual(unpack(c["geometric_ratio"]),Q(3,25))
        self.assertEqual(c["status"],"absolute_cluster_convergence_under_KP")
        self.assertTrue(sc.verify_cluster(2,4,rows,c))
        a=sc.activity_tail(2,4,rows,1)
        b=sc.activity_tail(2,4,rows,2)
        self.assertEqual(unpack(b["tail_upper"]),Q(3,25)*unpack(a["tail_upper"]))
        self.assertTrue(sc.verify_tail(2,4,rows,2,b))
        self.assertEqual(sc.cluster(2,4,[[1,"1/4"]])["status"],"inconclusive")

    def test_dobrushin_bound(self):
        rows=[[1,"1/20000"]]
        c=sc.comparison(2,4,rows)
        self.assertEqual(unpack(c["row_sum_upper"]),Q(36,9999))
        self.assertTrue(sc.verify_comparison(2,4,rows,c))
        w=sc.correlation_bound(2,4,rows,2,5,2,2)
        alpha=Q(36,9999)
        self.assertEqual(unpack(w["covariance_absolute_upper"]),8*alpha**5/(1-alpha))
        self.assertTrue(sc.verify_correlation(2,4,rows,2,5,2,2,w))
        self.assertFalse(sc.verify_correlation(2,4,rows,2,5,2,2,dict(w,physical_continuum_gap_certified=True)))
        with self.assertRaises(ValueError):
            sc.correlation_bound(2,4,[[1,"1/4"]],1,1,1,1)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        r=tg.infrastructure_report()
        self.assertEqual(r["canonical_claim_promotions"],0)
        self.assertEqual(r["joint"]["status"],"BLOCKED")
        self.assertEqual(set(r["scoped_nonabelian_haar"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
