import unittest
from fractions import Fraction as Q
from mathos.research import gaussian_spatial_scaling as gs
from mathos.research import gaussian_volume_scaling as gv
from mathos.research import gaussian_transfer_scaling as gt
from mathos.research.analytic_intervals import unpack


class SpatialTests(unittest.TestCase):
    def test_zero_and_resolved_modes(self):
        c=gs.mode(1,1,9,[0,0])
        self.assertEqual(list(map(unpack,c["lattice_covariance_interval"])),[1,1])
        d=gs.mode(1,1,9,[1,2])
        self.assertEqual(unpack(d["continuum_covariance"]),Q(1,6))
        lo,hi=map(unpack,d["lattice_covariance_interval"])
        self.assertTrue(Q(1,6)<=lo<=hi)
        self.assertTrue(gs.verify_mode(1,1,9,[1,2],0,64,d))
        self.assertFalse(gs.verify_mode(1,1,9,[1,2],0,64,dict(d,frequency=[2,2])))

    def test_stencil_and_refinement(self):
        a=gs.mode(1,1,21,[1,2],1)
        b=gs.mode(1,1,201,[1,2],1)
        self.assertLess(unpack(b["absolute_covariance_error_upper"]),unpack(a["absolute_covariance_error_upper"])/80)
        self.assertLess(unpack(a["lattice_covariance_interval"][1]),Q(1,6))
        with self.assertRaises(ValueError):
            gs.mode(1,1,9,[5,0])
        with self.assertRaises(ValueError):
            gs.mode(1,1,10,[0,0])

    def test_distribution_coupling(self):
        a=gs.distribution(1,101,10)
        b=gs.distribution(1,10001,100,1)
        self.assertLess(unpack(b["h_minus_one_mean_squared_error_upper"]),unpack(a["h_minus_one_mean_squared_error_upper"])/10)
        self.assertEqual(unpack(a["high_mean_squared_error_upper"]),Q(1,5))
        self.assertTrue(gs.verify_distribution(1,10001,100,1,b))
        self.assertFalse(b["reflection_positivity_claim_for_improved_stencil"])


class VolumeTests(unittest.TestCase):
    def test_exact_torus_sum(self):
        c=gv.covariance(1,1,11,[1,2])
        self.assertEqual(unpack(c["covariance_entries"][0][0]["torus_covariance"]),1)
        self.assertEqual(c["covariance_entries"][0][1],c["covariance_entries"][1][0])
        self.assertTrue(gv.verify_covariance(1,1,11,[1,2],0,c))
        self.assertFalse(gv.verify_covariance(1,1,11,[1,2],0,dict(c,period_scale=2)))

    def test_joint_refinement(self):
        a=gv.covariance(1,2,101,[1],1)
        b=gv.covariance(1,8,1601,[1],1)
        x=a["covariance_entries"][0][0]
        y=b["covariance_entries"][0][0]
        self.assertEqual(unpack(y["volume_error_upper"]),unpack(x["volume_error_upper"])/16)
        self.assertLess(unpack(y["mesh_error_upper"]),unpack(x["mesh_error_upper"])/10)
        with self.assertRaises(ValueError):
            gv.covariance(1,8,15,[1])


class TransferTests(unittest.TestCase):
    def test_energy_and_covariance(self):
        c=gt.transfer(4,"1/10",10)
        self.assertEqual(unpack(c["physical_time"]),1)
        self.assertEqual(unpack(c["energy_error_upper"]),Q(1,300))
        lo,hi=map(unpack,c["physical_energy_interval"])
        self.assertTrue(0<lo<=hi==2)
        self.assertTrue(gt.verify_transfer(4,"1/10",10,64,c))
        self.assertFalse(gt.verify_transfer(4,"1/10",10,64,dict(c,reflection_positivity_by_rank_one_mode_factor=False)))

    def test_time_refinement(self):
        a=gt.transfer(1,"1/10",10)
        b=gt.transfer(1,"1/100",100)
        self.assertEqual(unpack(b["covariance_error_upper"]),unpack(a["covariance_error_upper"])/100)
        with self.assertRaises(ValueError):
            gt.transfer(1,0,10)

    def test_fixed_ratio_obstruction(self):
        c=gt.scale_obstruction("1/2","1/100",10)
        self.assertEqual(unpack(c["physical_energy_lower"]),50)
        self.assertTrue(c["excludes_excitation_in_budget"])
        self.assertTrue(gt.verify_obstruction("1/2","1/100",10,c))
        self.assertFalse(gt.scale_obstruction("99/100","1/100",10)["excludes_excitation_in_budget"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_spatial_continuum_scaling"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
