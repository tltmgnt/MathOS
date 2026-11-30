import unittest
from fractions import Fraction as Q
from mathos.research.analytic_intervals import unpack
from mathos.research import multiscale_block_rg as block
from mathos.research import gaussian_shell_rg as shell


class BlockRGTests(unittest.TestCase):
    def test_iterated_schur(self):
        J = [[4, -1, 0], [-1, 4, -1], [0, -1, 4]]
        c = block.eliminate(J, [0]*3, [1]*3, [0, 1])
        self.assertEqual(unpack(c["final"][0][0]), Q(56, 15))
        self.assertEqual(unpack(c["uniform_curvature_lower"]), 2)
        self.assertTrue(block.verify_eliminate(J, [0]*3, [1]*3, [0, 1], c))

    def test_order_independence(self):
        J = [[4, -1, 0], [-1, 4, -1], [0, -1, 4]]
        args = J, ["1/24"]*3, [1]*3
        a = block.eliminate(*args, [0, 1])
        b = block.eliminate(*args, [1, 0])
        self.assertEqual(a["final"], b["final"])
        self.assertEqual(unpack(a["uniform_curvature_lower"]), Q(3, 2))
        self.assertFalse(block.verify_eliminate(*args, [0, 1], b))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            block.eliminate([[1, -1], [-1, 1]], [0, 0], [1, 1], [0])
        with self.assertRaises(ValueError):
            block.eliminate([[2, 0], [0, 2]], [0, 0], [1, 1], [0, 1])
        with self.assertRaises(ValueError):
            block.eliminate([[2, 0], [1, 2]], [0, 0], [1, 1], [])

    def test_regulator(self):
        a = block.large_field(1, 2)
        b = block.large_field(1, 4)
        self.assertEqual(unpack(b["action_quadratic_lower_at_radius"]), 8)
        self.assertLess(unpack(b["coordinate_tail_upper"]), unpack(a["coordinate_tail_upper"]))


class ShellRGTests(unittest.TestCase):
    def test_gaussian(self):
        c = shell.flow(2, 0, [(1, 2), ("1/4", 3)])
        t = c["stages"][-1]
        self.assertEqual(unpack(t["total_variance"]), 2)
        self.assertEqual(unpack(t["field_dilation"]), 6)
        self.assertEqual(list(map(unpack, t["running_squared_mass_interval"])), [Q(72, 5)]*2)
        self.assertEqual(unpack(t["remainder_sup_on_radius"]), 0)

    def test_zero_variance(self):
        t = shell.flow(2, "1/8", [(0, 2)])["stages"][0]
        self.assertEqual(list(map(unpack, t["running_quartic_interval"])), [2, 2])
        self.assertEqual(unpack(t["remainder_sup_on_radius"]), 0)

    def test_interacting_composition(self):
        opts = dict(cells=32, bits=32, field_radius="1/4")
        c = shell.flow(1, "1/8", [("1/2", 2), ("1/8", 1)], **opts)
        d = shell.flow(1, "1/8", [(1, 2)], **opts)
        self.assertEqual(c["stages"][-1], d["stages"][-1])
        t = c["stages"][-1]
        lo, hi = map(unpack, t["running_squared_mass_interval"])
        self.assertTrue(2 <= lo <= hi <= 4)
        self.assertGreater(unpack(t["remainder_sup_on_radius"]), 0)
        self.assertTrue(shell.verify_flow(1, "1/8", [(1, 2)], d, **opts))
        self.assertFalse(shell.verify_flow(1, "1/8", [(1, 2)], dict(d, scope="continuum"), **opts))

    def test_moment_enclosure(self):
        _, m2, m4 = shell._moments(Q(2), Q(0), Q(5), 128, 40)
        self.assertTrue(m2[0] <= Q(1, 2) <= m2[1])
        self.assertTrue(m4[0] <= Q(3, 4) <= m4[1])

    def test_remainder_radius(self):
        opts = dict(cells=24, bits=32)
        a = shell.flow(1, "1/8", [(1, 1)], field_radius=1, **opts)["stages"][0]
        b = shell.flow(1, "1/8", [(1, 1)], field_radius=2, **opts)["stages"][0]
        self.assertEqual(unpack(b["remainder_sup_on_radius"]), 64*unpack(a["remainder_sup_on_radius"]))

    def test_power_counting(self):
        self.assertEqual(shell.engineering_scaling(4, 2, 2)["classification"], "relevant")
        self.assertEqual(shell.engineering_scaling(4, 2, 4)["classification"], "marginal")
        self.assertEqual(unpack(shell.engineering_scaling(4, 2, 6)["linearized_factor"]), Q(1, 4))
        self.assertEqual(shell.engineering_scaling(3, 2, 4)["classification"], "relevant")

    def test_continuum_diagnostic(self):
        c = shell.continuum_diagnostic(1, "1/20", 2, "1/2")
        self.assertEqual(unpack(c["zero_mode_curvature"]), Q(-1, 5))
        self.assertEqual(unpack(c["required_bare_mass"]), Q(17, 10))
        self.assertFalse(c["margin_met"])
        self.assertTrue(c["global_strict_convexity_excluded"])
        self.assertFalse(c["nonexistence_inferred"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c = tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"], 0)
        self.assertEqual(c["joint"]["status"], "BLOCKED")
        self.assertEqual(set(c["scoped_multiscale_effective_rg"]["track_relevance"]), set(tg.TRACKS))

    def test_invalid(self):
        for args in [(0, 1, []), (1, -1, []), (1, 1, [(-1, 1)]), (1, 1, [(0, 0)])]:
            with self.assertRaises(ValueError):
                shell.flow(*args)


if __name__ == "__main__":
    unittest.main()
