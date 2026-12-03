import copy
import unittest
from remetheon.proof_analysis.gap_analysis import Claim
from tools import tga_dual_certificate as c
from tools.tga_dual_suite import derived, evaluate, oracle


class DualCertificateTests(unittest.TestCase):
    def fixture(self):
        return {"a": Claim("a", "open"), "b": Claim("b", "open"), "c": Claim("c", "open"),
                "t": derived(("a",), ("b", "c"))}

    def test_exact_duality_and_packet(self):
        g = self.fixture()
        result = evaluate(g, "t", oracle_required=True)
        self.assertEqual(result["certificate"]["completions"], [["a"], ["b", "c"]])
        self.assertEqual(result["certificate"]["blockers"], [["a", "b"], ["a", "c"]])
        self.assertEqual(result["verification"]["coverage"], "UNSAT_EXHAUSTIVE_BOUNDED_SEARCH")
        self.assertEqual(result["verification"]["mathematical_certification"], "NOT_CERTIFIED")
        self.assertEqual(c.verify_packet(g, "t", result["certificate"]), result["verification"])

    def test_soundness_minimality_and_missing_family_rejected(self):
        g = self.fixture()
        cs, bs, _ = oracle(g, "t")
        mutations = [
            ([["b"]], bs, "unsound completion"),
            ([["a", "b"]], bs, "nonminimal completion"),
            (cs, [["b"]], "unsound blocker"),
            (cs, [["a", "b", "c"]], "nonminimal blocker"),
            (cs[:-1], bs, "incomplete"),
            (cs, bs[:-1], "incomplete"),
            ([], [], "incomplete"),
            ([["t"]], bs, "non-open"),
            ([["a", "a"]], bs, "duplicate"),
            ([["a"], ["a"]], bs, "duplicate"),
        ]
        for left, right, message in mutations:
            with self.subTest(left=left, right=right):
                with self.assertRaisesRegex(ValueError, message):
                    c.verify(g, "t", left, right)

    def test_empty_set_is_not_empty_family(self):
        g = {"t": derived(("t",))}
        self.assertEqual(c.verify(g, "t", [], [[]])["status"], "NO_GROUNDED_ROUTE")
        with self.assertRaisesRegex(ValueError, "unsound"):
            c.verify(g, "t", [[]], [])
        g["e"] = Claim("external", "established_external")
        g["t"] = derived(("t",), ("e",))
        self.assertEqual(c.verify(g, "t", [[]], [])["status"], "ROUTE_CLOSED")
        with self.assertRaisesRegex(ValueError, "unsound"):
            c.verify(g, "t", [], [[]])

    def test_cycle_grounding_and_disconnected_validation(self):
        g = {"a": Claim("a", "open"), "x": derived(("y",)),
             "y": derived(("x",), ("a",))}
        self.assertEqual(c.verify(g, "x", [["a"]], [["a"]])["status"], "BLOCKED")
        g["bad"] = derived(("missing",))
        with self.assertRaisesRegex(ValueError, "missing dependency"):
            c.verify(g, "x", [["a"]], [["a"]])

    def test_binding_and_local_limits(self):
        g = self.fixture()
        p = evaluate(g, "t")["certificate"]
        q = copy.deepcopy(p)
        q["graph_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "binding"):
            c.verify_packet(g, "t", q)
        q = copy.deepcopy(p)
        q["limits"] = {"max_work": 100000000}
        with self.assertRaisesRegex(ValueError, "schema"):
            c.verify_packet(g, "t", q)
        for limits in (c.Limits(max_work=1), c.Limits(max_open=1), c.Limits(max_sets=1),
                       c.Limits(max_literals=1), c.Limits(max_nodes=1), c.Limits(max_edges=1)):
            with self.assertRaises(c.VerificationLimitError):
                c.verify_packet(g, "t", p, limits=limits)

    def test_search_oracle_and_branch_budget(self):
        b = c.Budget(c.Limits())
        self.assertIsNone(c.uncovered_assignment([(-1, -2), (1, 2), (1, -2), (-1, 2)], 2, b))
        self.assertIsNotNone(c.uncovered_assignment([(1, 2)], 2, c.Budget(c.Limits())))
        with self.assertRaises(c.VerificationLimitError):
            c.uncovered_assignment([(1, 2)], 2, c.Budget(c.Limits(max_branches=1)))

    def test_large_sparse_certificate_without_antichain_generator(self):
        g = {f"x{i:03d}": Claim(str(i), "open") for i in range(64)}
        leaves = sorted(g)
        g["t"] = derived(tuple(leaves))
        r = c.verify(g, "t", [leaves], [[x] for x in leaves])
        self.assertEqual(r["open_leaves"], 64)
        self.assertEqual(r["search_branches"], 1)


if __name__ == "__main__":
    unittest.main()
