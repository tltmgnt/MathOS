import copy
import itertools
import unittest

from mathos.memory.portfolio_certificate import verify_greedy_report
from mathos.memory.portfolio_selection import select_portfolio
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError


def rid(n):
    return format(n, "064x")


class PortfolioCertificateTests(unittest.TestCase):
    def test_exhaustive_small_trace_checks(self):
        roots = list(map(rid, range(1, 4)))
        shared = rid(4)
        for flags in itertools.product((0, 1), repeat=3):
            supports = {r: [r, shared] if f else [r]
                        for r, f in zip(roots, flags)}
            for weights in itertools.product((0, 1, 3), repeat=3):
                scenarios = {"base": ([], weights[0]),
                             "shared": ([shared], weights[1]),
                             "pair": (roots[:2], weights[2])}
                for k in range(5):
                    report = select_portfolio(supports, scenarios, k,
                                              strategy="greedy")
                    checked = verify_greedy_report(supports, scenarios, k, report)
                    exact = select_portfolio(supports, scenarios, k)
                    self.assertLessEqual(exact["score"], checked["upper_bound"])
                    self.assertEqual(checked["score"], report["score"])

    def test_reject_tampered_and_non_greedy_reports(self):
        a, b, c = map(rid, range(1, 4))
        supports = {r: [r] for r in (a, b, c)}
        scenarios = {str(i): (removed, 1) for i, removed in enumerate(
            [[c], [c], [b], [b], [a, c], [a, b]])}
        report = select_portfolio(supports, scenarios, 2, strategy="greedy")
        self.assertEqual(verify_greedy_report(supports, scenarios, 2, report)
                         ["score"], 5)
        for key, value in [("selected", [b, c]), ("selected", [a]),
                           ("selected", [a, a]), ("score", 6),
                           ("upper_bound", 5), ("marginal_gains", [4, 2]),
                           ("round_upper_bounds", [8, 5]),
                           ("guaranteed_fraction", {"numerator": 1, "denominator": 1}),
                           ("covered_scenarios", []), ("optimal_for_fixed_model", True)]:
            bad = copy.deepcopy(report)
            bad[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                verify_greedy_report(supports, scenarios, 2, bad)
        with self.assertRaises(ValueError):
            verify_greedy_report(supports, {"changed": ([], 9)}, 2, report)

    def test_zero_and_bounded_verification(self):
        a = rid(1)
        for supports, scenarios, k in [({}, {}, 0), ({a: [a]}, {"zero": ([], 0)}, 3),
                                       ({a: [a]}, {"one": ([], 1)}, 0)]:
            report = select_portfolio(supports, scenarios, k, strategy="greedy")
            self.assertEqual(verify_greedy_report(supports, scenarios, k, report)
                             ["upper_bound"], 0)
        report = select_portfolio({a: [a]}, {"one": ([], 1)}, 1, strategy="greedy")
        with self.assertRaises(ResourceLimitError):
            verify_greedy_report({a: [a]}, {"one": ([], 1)}, 1, report,
                                 limits=Limits(max_work=1))
