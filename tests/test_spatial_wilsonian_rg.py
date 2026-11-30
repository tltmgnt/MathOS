import unittest
from fractions import Fraction as Q
from mathos.research.analytic_intervals import unpack
from mathos.research import spatial_fourier_rg as rg
from mathos.research import rg_counterterm_trajectory as ct


class SpatialRGTests(unittest.TestCase):
    def test_correlated_energy(self):
        d, E = rg._shell(2, [1, 1], [(0, 1, 2)])
        self.assertEqual(rg._energy((1, 1), d, E), 10)
        self.assertEqual(rg._energy((1, -1), d, E), 2)

    def test_shell_composition(self):
        modes = [([1, 1], "1/32"), ([-1, -1], "1/32")]
        a = rg.flow(2, modes, [([1, 1], [(0, 1, 1)]), ([2, 2], [(0, 1, 2)])])
        b = rg.flow(2, modes, [([3, 3], [(0, 1, 3)])])
        self.assertEqual(a["stages"][-1], b["stages"][-1])
        self.assertTrue(rg.verify_flow(2, modes, [([3, 3], [(0, 1, 3)])], b))

    def test_contraction(self):
        modes = [([1, 0], "1/32"), ([-1, 0], "1/32"),
                 ([1, 1], "1/32"), ([-1, -1], "1/32")]
        c = rg.flow(2, modes, [([1, 1], []), ([1, 1], [])])
        a, b = c["stages"]
        for key in ("activity_norm_upper", "anchored_activity_norm_upper",
                    "high_support_activity_norm_upper", "nonlinear_log_remainder_norm_upper"):
            self.assertLess(unpack(b[key]), unpack(a[key]))
        self.assertLess(unpack(a["high_support_contraction_upper"]),
                        unpack(a["linear_contraction_upper"]))

    def test_running_derivatives(self):
        modes = [([1], "1/8"), ([-1], "1/8")]
        c = rg.flow(1, modes, [([0], [])], high_support=1)["stages"][0]
        lo, hi = map(unpack,c["directional_squared_mass_interval"])
        self.assertTrue(lo <= Q(1,5) <= hi)
        lo, hi = map(unpack,c["directional_quartic_interval"])
        self.assertTrue(lo <= -Q(1,300) <= hi)

    def test_tamper(self):
        modes = [([1], "1/8"), ([-1], "1/8")]
        args = (1, modes, [([1], [])])
        c = rg.flow(*args,high_support=1)
        self.assertFalse(rg.verify_flow(*args,dict(c,scope="continuum"),high_support=1))

    def test_invalid(self):
        for modes, shells in [
            ([([1, 0], "1/8")], []),
            ([([1, 0], 1), ([-1, 0], 1)], []),
            ([], [([-1, 1], [])]),
            ([], [([1, 1], [(0, 1, -1)])])]:
            with self.assertRaises(ValueError):
                rg.flow(2,modes,shells)


class CountertermTests(unittest.TestCase):
    def test_invariant_budget(self):
        args = ("1/100", "1/100", "1/2", "1/4", "1/4", 1,
                "1/10", "1/10", [("1/100","1/100")]*5)
        c = ct.trajectory(*args)
        self.assertTrue(c["all_requested_stages_certified"])
        self.assertTrue(all(s["budget_invariant_for_step"] for s in c["stages"]))
        self.assertTrue(ct.verify_trajectory(*args,certificate=c))
        self.assertFalse(c["physical_recurrence_established"])

    def test_budget_failure(self):
        c = ct.trajectory("1/10", "1/10", 2, "1/4", 0, 0,
                          "1/10", "1/10", [(0,0)]*5)
        self.assertFalse(c["all_requested_stages_certified"])
        self.assertEqual(len(c["stages"]),1)

    def test_affine_tuning(self):
        c = ct.counterterm_interval(1,2,-1,1)
        self.assertEqual(list(map(unpack,c["bare_mass_interval"])),[0,1])
        self.assertEqual(unpack(c["midpoint_tuning"]), Q(1,2))
        self.assertEqual(unpack(c["midpoint_physical_error_upper"]), 1)

    def test_su2_heat(self):
        modes = [(1,"1/8"),(2,"1/32")]
        c = ct.su2_loop_heat(modes,["1/2","1/2"])
        d = ct.su2_loop_heat(modes,[1])
        self.assertEqual(c["stages"][-1],d["stages"][-1])
        self.assertLess(unpack(c["stages"][-1]["activity_norm_upper"]),
                        unpack(c["stages"][0]["activity_norm_upper"]))
        self.assertFalse(c["nonabelian_spatial_blocking_certified"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c = tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_spatial_wilsonian_rg"]["track_relevance"]),set(tg.TRACKS))


if __name__ == "__main__":
    unittest.main()
