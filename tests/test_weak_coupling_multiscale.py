import unittest
from fractions import Fraction as Q
from mathos.research import su2_wilson_heat as wh
from mathos.research import su2_wilson_box as wb
from mathos.research import perturbative_rg_bounds as rg
from mathos.research.analytic_intervals import unpack


class WilsonTests(unittest.TestCase):
    def test_full_exponential_spectrum(self):
        c=wh.spectrum(1,4,48,64)
        Z=list(map(unpack,c["haar_partition_interval"]))
        self.assertTrue(Q(113,100)<Z[0]<=Z[1]<Q(114,100))
        a,b=list(map(unpack,c["sectors"][1]["multiplier"]))
        self.assertTrue(Q(24,100)<a<=b<Q(25,100))
        l,h=map(unpack,c["sectors"][2]["multiplier"])
        # Bessel recurrence I1-I3=4 I2/beta.
        self.assertLessEqual(l,1-4*a)
        self.assertGreaterEqual(h,1-4*b)
        self.assertTrue(wh.verify_spectrum(1,4,48,64,c))
        self.assertFalse(wh.verify_spectrum(1,4,48,64,dict(c,terms=49)))

    def test_asymptotic(self):
        a=wh.asymptotic(16,1,96,64)
        b=wh.asymptotic(64,1,128,64)
        self.assertEqual(unpack(b["first_order"]),Q(125,128))
        self.assertLess(unpack(b["first_order_error_upper"]),unpack(a["first_order_error_upper"])/10)
        w=list(map(unpack,b["wilson_multiplier"]))
        e=unpack(b["first_order_error_upper"])
        x=unpack(b["first_order"])
        self.assertTrue(x-e<=w[0]<=w[1]<=x+e)
        self.assertTrue(wh.verify_asymptotic(64,1,128,64,b))

    def test_blocking_and_tails(self):
        c=wh.blocking(2,3,16,48,64)
        self.assertEqual(unpack(c["heat_time"]),3)
        self.assertIsNotNone(c["uniform_density_error_upper"])
        self.assertLess(unpack(c["total_variation_upper"]),Q(1,2))
        self.assertTrue(wh.verify_blocking(2,3,16,48,64,c))
        d=wh.blocking(64,1,2,128,64)
        self.assertIsNone(d["wilson_character_tail_upper"])
        self.assertEqual(unpack(d["total_variation_upper"]),1)
        with self.assertRaises(ValueError):
            wh.spectrum(64,4,4,64)

    def test_multiscale(self):
        blocks=[[2,3],[4,2]]
        c=wh.multiscale(blocks,20,64,64)
        self.assertEqual(unpack(c["total_heat_time"]),4)
        self.assertLessEqual(unpack(c["total_variation_upper"]),unpack(c["telescoping_tv_upper"]))
        self.assertLessEqual(unpack(c["total_variation_upper"]),unpack(c["direct_tv_upper"]))
        self.assertTrue(wh.verify_multiscale(blocks,20,64,64,c))
        self.assertFalse(wh.verify_multiscale(blocks,20,64,64,dict(c,interacting_rg_certified=True)))


class BoxTests(unittest.TestCase):
    def test_four_dimensional_partition(self):
        c=wb.enclosure([1,1,1,1],64,"1/16",24,128,64)
        self.assertEqual(c["plaquette_count"],24)
        self.assertEqual(c["independent_tree_gauge_links"],17)
        self.assertEqual(unpack(c["haar_cap_probability_lower"]),Q(1,65536))
        lo,hi=map(unpack,c["shifted_partition_interval"])
        self.assertTrue(0<lo<=hi<1)
        self.assertLess(unpack(c["defect_event_probability_upper"]),Q(1,1000))
        self.assertTrue(wb.verify_enclosure([1,1,1,1],64,"1/16",24,128,64,c))
        self.assertFalse(wb.verify_enclosure([1,1,1,1],64,"1/16",24,128,64,dict(c,spatial_continuum_certified=True)))

    def test_single_plaquette_and_invalid(self):
        c=wb.enclosure([1,1],1,"1/2",1,48,64)
        lo,hi=map(unpack,c["shifted_partition_interval"])
        self.assertTrue(Q(36,100)<lo<=hi<Q(42,100))
        self.assertEqual(len(c["edge_disjoint_plaquettes"]),1)
        with self.assertRaises(ValueError):
            wb.enclosure([1,1],1,2,1)


class RGTests(unittest.TestCase):
    def test_two_loop_trajectory(self):
        c=rg.trajectory(3,"1/100",10,[1,2,3])
        self.assertEqual(unpack(c["one_loop_coefficient"]),22)
        self.assertEqual(unpack(c["two_loop_coefficient"]),204)
        self.assertEqual(unpack(c["inverse_coupling_drift_lower"]),Q(21999,1000))
        self.assertEqual(unpack(c["trajectory"][-1]["log_scale"]),6)
        for row in c["trajectory"]:
            lo,hi=map(unpack,row["coupling_interval"])
            self.assertTrue(0<lo<=hi<=Q(1,100))
        self.assertTrue(rg.verify_trajectory(3,"1/100",10,[1,2,3],c))
        self.assertFalse(rg.verify_trajectory(3,"1/100",10,[1,2,3],dict(c,physical_remainder_established=True)))
        with self.assertRaises(ValueError):
            rg.trajectory(3,1,100,[1])

    def test_uv_modulus(self):
        c=rg.ultraviolet(2,"1/100",0,"1/1000")
        self.assertEqual(unpack(c["sufficient_log_scale"]),Q(675,11))
        self.assertLessEqual(unpack(c["certificate"]["trajectory"][-1]["coupling_interval"][1]),Q(1,1000))
        self.assertTrue(rg.verify_ultraviolet(2,"1/100",0,"1/1000",c))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_weak_coupling_multiscale"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
