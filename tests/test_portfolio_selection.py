import itertools
import unittest

from remetheon.memory.portfolio_selection import select_portfolio
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


def rid(n):
    return format(n, "064x")


class PortfolioSelectionTests(unittest.TestCase):
    def test_exact_exhaustive_small_models(self):
        a, b, c, x = map(rid, range(1, 5))
        roots = (a, b, c)
        for extras in itertools.product((False, True), repeat=3):
            supports = {r: [r, x] if extra else [r]
                        for r, extra in zip(roots, extras)}
            scenarios = {"none": ([], 1), "shared": ([x], 4),
                         "left": ([a, b], 3), "right": ([c], 2)}
            for k in range(4):
                result = select_portfolio(supports, scenarios, k)
                brute = max(sum(weight for removed, weight in scenarios.values()
                                if any(set(supports[r]).isdisjoint(removed)
                                       for r in subset))
                            for size in range(k + 1)
                            for subset in itertools.combinations(roots, size))
                self.assertEqual(result["score"], brute)
                self.assertEqual(result["upper_bound"], brute)
                self.assertLessEqual(len(result["selected"]), k)
                self.assertTrue(result["optimal_for_fixed_model"])
                greedy = select_portfolio(supports, scenarios, k, strategy="greedy")
                self.assertLessEqual(greedy["score"], brute)
                self.assertGreaterEqual(greedy["upper_bound"], brute)

    def test_greedy_can_be_suboptimal(self):
        a, b, c = map(rid, range(1, 4))
        supports = {r: [r] for r in (a, b, c)}
        scenarios = {str(i): (removed, 1) for i, removed in enumerate(
            [[c], [c], [b], [b], [a, c], [a, b]])}
        exact = select_portfolio(supports, scenarios, 2)
        greedy = select_portfolio(supports, scenarios, 2, strategy="greedy")
        self.assertEqual(exact["selected"], [b, c])
        self.assertEqual(exact["score"], 6)
        self.assertEqual(greedy["score"], 5)
        self.assertFalse(greedy["optimal_for_fixed_model"])

    def test_boundaries_validation_and_deferral(self):
        a, b = rid(1), rid(2)
        self.assertEqual(select_portfolio({}, {}, 2)["score"], 0)
        self.assertEqual(select_portfolio({a: [a]}, {"zero": ([], 0)}, 1)
                         ["selected"], [])
        self.assertEqual(select_portfolio({a: [a]}, {"none": ([], 1)}, 0)
                         ["selected"], [])
        with self.assertRaises(ValueError):
            select_portfolio({a: [b]}, {}, 1)
        with self.assertRaises(ValueError):
            select_portfolio({a: [a]}, {"bad": ([], -1)}, 1)
        with self.assertRaises(ResourceLimitError):
            select_portfolio({a: [a]}, {"none": ([], 1)}, 1,
                             limits=Limits(max_work=1))
