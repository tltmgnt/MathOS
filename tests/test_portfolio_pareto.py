import itertools
import os
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.portfolio_pareto import pareto_portfolios, pareto_checked_portfolios
from remetheon.memory.proof_discovery import primitive
from remetheon.memory.theorem_memory import TheoremMemory, _append
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError
from scripts.contextual_strategy_benchmark import TRUE


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


def subsets(xs):
    return [s for k in range(len(xs)+1) for s in itertools.combinations(xs, k)]


class ParetoPortfolioTests(unittest.TestCase):
    def test_exhaustive_subset_oracle(self):
        a, b, c, d = (x*64 for x in "abcd")
        supports = {a: [a, d], b: [b, d], c: [c]}
        universe = [a, b, c, d]
        withdrawals = subsets(universe)
        for weights in ((1, 1, 1), (1, 2, 3), (0, 3, 1)):
            for removed in itertools.combinations(withdrawals, 3):
                scenarios = {str(i): (list(q), w) for i, (q, w) in
                             enumerate(zip(removed, weights))}
                costs = {a: 1, b: 2, c: 4, d: 3}
                rows = {}
                for chosen in subsets(sorted(supports)):
                    support = set().union(*(set(supports[r]) for r in chosen))
                    cover = sum(w for q, w in scenarios.values()
                                if any(not set(q).intersection(supports[r]) for r in chosen))
                    rows[chosen] = (cover, -sum(costs[r] for r in support), -len(support))
                expected = {chosen for chosen, val in rows.items()
                            if not any(other != val and all(x >= y for x, y in zip(other, val))
                                       for other in rows.values())}
                actual = pareto_portfolios(supports, scenarios, 3, record_costs=costs)
                self.assertEqual({tuple(r["selected"]) for r in actual["frontier"]}, expected)

    def test_equal_objective_ties_and_bounds(self):
        a, b = "a"*64, "b"*64
        supports = {a: [a], b: [b]}
        scenarios = {"none": ([], 1)}
        report = pareto_portfolios(supports, scenarios, 2)
        self.assertEqual({tuple(r["selected"]) for r in report["frontier"]},
                         {(), (a,), (b,)})
        self.assertEqual(pareto_portfolios(supports, scenarios, 0)["frontier"][0]["selected"], [])
        with self.assertRaises(ResourceLimitError):
            pareto_portfolios(supports, scenarios, 2, limits=Limits(max_work=1))
        with self.assertRaises(ResourceLimitError):
            pareto_portfolios(supports, scenarios, 2, limits=Limits(max_frontier=1))
        with self.assertRaises(ValueError):
            pareto_portfolios(supports, scenarios, 2, record_costs={a: True})

    def _replay(self):
        mem = TheoremMemory(":memory:")
        try:
            ctx = ContextualDiscovery(mem, [], TRUE)
            graph = ctx.conditional_graph
            term = primitive(graph, ctx.profile)
            a = mem.admit(graph, {"kind": "term", "term": term})
            nodes = []
            left, right = _append(nodes, term), _append(nodes, graph)
            nodes.append({"op": "ascribe", "left": left, "right": right})
            b = mem.admit(graph, {"kind": "term", "term": {"nodes": nodes, "root": len(nodes)-1}})
            scenarios = {"withdraw_a": ([a], 2), "withdraw_b": ([b], 1)}
            before = list(mem.db.iterdump())
            report = pareto_checked_portfolios(ctx, scenarios, 2)
            self.assertEqual(report["verified_route_count"], 2)
            self.assertEqual({tuple(r["selected"]) for r in report["frontier"]},
                             {(), (b,), tuple(sorted([a, b]))})
            self.assertEqual(list(mem.db.iterdump()), before)
            mem.quarantine(b, "controlled withdrawal")
            report = pareto_checked_portfolios(ctx, scenarios, 2)
            self.assertEqual(report["verified_route_count"], 1)
            self.assertEqual({tuple(r["selected"]) for r in report["frontier"]}, {(), (a,)})
        finally:
            mem.close()

    def test_simulated_replay(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._replay()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_replay(self):
        self._replay()


if __name__ == "__main__":
    unittest.main()
