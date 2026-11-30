import unittest
from fractions import Fraction as Q
from mathos.research import multiscale_heat_covariance as hc
from mathos.research import cosine_tree_clusters as cc
from mathos.research import quartic_range_diagnostics as qd
from mathos.research.analytic_intervals import unpack


class HeatTests(unittest.TestCase):
    def test_layers(self):
        c=hc.layers(1,-4,3)
        self.assertEqual(len(c["layers"]),8)
        lo,hi=map(unpack,c["retained_l1_interval"])
        self.assertTrue(Q(9,10)<lo<=hi<1)
        self.assertEqual(unpack(c["ultraviolet_smeared_variance_tail_upper"]),Q(1,16))
        self.assertTrue(hc.verify_layers(1,-4,3,64,c))
        self.assertFalse(hc.verify_layers(1,-4,3,64,dict(c,full_layers_finite_range=True)))

    def test_localization(self):
        a=hc.localization(1,8)
        b=hc.localization(1,32)
        self.assertEqual(unpack(a["truncated_smeared_l1_range"]),34)
        self.assertLess(unpack(b["unweighted_covariance_l1_and_smeared_sup_error_upper"]),
                        unpack(a["unweighted_covariance_l1_and_smeared_sup_error_upper"])/100)
        self.assertTrue(hc.verify_localization(1,32,64,b))
        with self.assertRaises(ValueError):
            hc.layers(1,2,1)


class ClusterTests(unittest.TestCase):
    def test_uniform_cap(self):
        c=cc.criterion(1,Q(1,96))
        self.assertEqual(unpack(c["tree_series_ratio"]),Q(1,2))
        self.assertTrue(c["sufficient_condition_holds"])
        self.assertTrue(cc.verify_criterion(1,Q(1,96),c))
        self.assertFalse(cc.criterion(1,Q(1,95))["sufficient_condition_holds"])
        with self.assertRaises(ValueError):
            cc.correlations(1,1,1)

    def test_decay_and_series(self):
        a=cc.correlations(1,"1/192",32,4)
        b=cc.correlations(1,"1/192",64,8)
        self.assertLess(unpack(b["connected_vertex_observable_upper"]),unpack(a["connected_vertex_observable_upper"])/100)
        self.assertEqual(unpack(b["one_root_series_tail_upper"]),unpack(a["one_root_series_tail_upper"])/256)
        self.assertTrue(cc.verify_correlations(1,"1/192",64,8,64,b))

    def test_localization_removal(self):
        a=cc.removal(1,"1/192",16)
        b=cc.removal(1,"1/192",64)
        self.assertLess(unpack(b["uniform_vertex_expectation_error_upper"]),unpack(a["uniform_vertex_expectation_error_upper"]))
        self.assertLess(unpack(b["uniform_pressure_error_upper"]),unpack(a["uniform_pressure_error_upper"]))
        self.assertTrue(cc.verify_removal(1,"1/192",64,64,b))
        self.assertFalse(cc.verify_removal(1,"1/192",64,64,dict(b,fixed_positive_coupling_allowed=False)))

    def test_zero_coupling(self):
        c=cc.correlations(1,0,16)
        self.assertEqual(unpack(c["exterior_deletion_expectation_error_upper"]),0)
        self.assertEqual(unpack(c["absolute_pressure_upper"]),0)
        self.assertEqual(unpack(cc.removal(1,0,8)["uniform_pressure_error_upper"]),0)


class DiagnosticTests(unittest.TestCase):
    def test_quartic_cap(self):
        c=qd.diagnostic(1,1,"1/100")
        self.assertLessEqual(unpack(c["actual_previous_cap"]),unpack(c["cap_upper"]))
        self.assertTrue(c["previous_sufficient_test_impossible"])
        self.assertFalse(c["nonexistence_inferred"])
        self.assertTrue(qd.verify_diagnostic(1,1,"1/100",c))

    def test_range_decay(self):
        a=qd.diagnostic(1,10,"1/100")
        b=qd.diagnostic(1,20,"1/100")
        self.assertIsNone(b["actual_previous_cap"])
        self.assertEqual(unpack(b["inverse_eighth_power_upper"]),unpack(a["inverse_eighth_power_upper"])/256)
        with self.assertRaises(ValueError):
            qd.diagnostic(1,0,"1/100")

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_multiscale_covariance"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
