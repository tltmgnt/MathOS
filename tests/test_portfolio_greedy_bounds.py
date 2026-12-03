import itertools
import unittest

from remetheon.memory.portfolio_selection import select_portfolio
from remetheon.memory.portfolio_scenarios import derive_scenarios
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


def rid(n):
    return format(n, "064x")


class GreedyBoundsTests(unittest.TestCase):
    def test_finite_guarantee_and_upper_bounds_exhaustive(self):
        roots = list(map(rid, range(1, 4)))
        shared = rid(4)
        # Vary dependencies and weights independently.
        for flags in itertools.product((0, 1), repeat=3):
            supports = {r: [r, shared] if flag else [r]
                        for r, flag in zip(roots, flags)}
            for weights in itertools.product((0, 1, 3), repeat=3):
                scenarios = {"baseline": ([], weights[0]),
                             "common": ([shared], weights[1]),
                             "pair": (roots[:2], weights[2])}
                for k in range(5):
                    exact = select_portfolio(supports, scenarios, k)
                    greedy = select_portfolio(supports, scenarios, k,
                                              strategy="greedy")
                    opt, score = exact["score"], greedy["score"]
                    factor = greedy["guaranteed_fraction"]
                    self.assertLessEqual(score, opt)
                    self.assertLessEqual(opt, greedy["upper_bound"])
                    self.assertGreaterEqual(score * factor["denominator"],
                                            opt * factor["numerator"])
                    self.assertEqual(sum(greedy["marginal_gains"]), score)
                    self.assertGreaterEqual(
                        greedy["absolute_optimality_gap_bound"], opt - score)
                    for upper in greedy["round_upper_bounds"]:
                        self.assertGreaterEqual(upper, opt)

    def test_shared_dependency_priority_and_truncation(self):
        a, b, c, x = map(rid, range(1, 5))
        supports = {a: [a, x], b: [b, x], c: [c]}
        model = derive_scenarios(supports, max_records=2, max_scenarios=3)
        self.assertEqual(model["ranked_records"], [x, a])
        self.assertEqual(model["record_impacts"][x], 2)
        self.assertTrue(model["records_truncated"])
        self.assertTrue(model["scenarios_truncated"])
        self.assertEqual(len(model["scenarios"]), 3)
        self.assertEqual(model, derive_scenarios(dict(reversed(
            list(supports.items()))), max_records=2, max_scenarios=3))

    def test_complete_pairs_and_resource_failure(self):
        a, b = rid(1), rid(2)
        supports = {a: [a], b: [b]}
        model = derive_scenarios(supports)
        self.assertEqual(len(model["scenarios"]), 4)
        self.assertFalse(model["records_truncated"])
        self.assertFalse(model["scenarios_truncated"])
        result = select_portfolio(supports, model["scenarios"], 2,
                                  strategy="greedy")
        self.assertEqual(result["score"], 3)
        self.assertEqual(result["upper_bound"], 3)
        with self.assertRaises(ResourceLimitError):
            derive_scenarios(supports, limits=Limits(max_work=1))
        with self.assertRaises(ValueError):
            derive_scenarios(supports, max_order=3)
