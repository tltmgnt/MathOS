import itertools
import os
import unittest
from unittest.mock import patch

from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.portfolio_resilience import weighted_cutsets, weighted_proof_portfolio
from mathos.memory.proof_discovery import primitive
from mathos.memory.theorem_memory import TheoremMemory, _append
from mathos.memory.universal_ir import obligation
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError
from scripts.contextual_strategy_benchmark import TRUE


def subsets(items):
    return [set(s) for k in range(len(items)+1) for s in itertools.combinations(items, k)]


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class WeightedPortfolioTests(unittest.TestCase):
    def test_exhaustive_weighted_protected_cutsets(self):
        ids = ["a"*64, "b"*64, "c"*64]
        possible = subsets(ids)
        for family in subsets(range(1, len(possible))):
            supports = [possible[i] for i in sorted(family)]
            universe = set().union(*supports)
            costs = {r: i+1 for i, r in enumerate(ids) if r in universe}
            for protected in possible:
                protected = protected & universe
                candidates = [q for q in possible if q <= universe-protected
                              and all(q & s for s in supports)]
                best = min((sum(costs[r] for r in q) for q in candidates), default=None)
                expected = {frozenset(q) for q in candidates
                            if sum(costs[r] for r in q) == best}
                actual = weighted_cutsets([sorted(s) for s in supports],
                                          costs=costs, protected=sorted(protected))
                self.assertEqual(actual["minimum_withdrawal_cost"], best)
                self.assertEqual(actual["withdrawal_feasible"], best is not None)
                self.assertEqual(set(map(frozenset, actual["minimum_cost_withdrawal_sets"])),
                                 expected)

    def test_cost_can_reverse_cardinality_preference(self):
        a, b, c = (x*64 for x in "abc")
        supports = [[a, b], [a, c]]
        self.assertEqual(weighted_cutsets(supports)["minimum_cost_withdrawal_sets"], [[a]])
        result = weighted_cutsets(supports, costs={a: 5})
        self.assertEqual(result["minimum_withdrawal_cost"], 2)
        self.assertEqual(result["minimum_cost_withdrawal_sets"], [[b, c]])
        for costs in ({a: 0}, {a: True}, {"d"*64: 1}):
            with self.assertRaises(ValueError):
                weighted_cutsets(supports, costs=costs)
        with self.assertRaises(ResourceLimitError):
            weighted_cutsets(supports, limits=Limits(max_work=1))

    def _replay_lifecycle(self):
        memory = TheoremMemory(":memory:")
        try:
            ctx = ContextualDiscovery(memory, [], TRUE)
            graph = ctx.conditional_graph
            term = primitive(graph, ctx.profile)
            first = memory.admit(graph, {"kind": "term", "term": term})
            nodes = []
            left = _append(nodes, term)
            right = _append(nodes, graph)
            nodes.append({"op": "ascribe", "left": left, "right": right})
            second = memory.admit(graph, {"kind": "term",
                                           "term": {"nodes": nodes, "root": len(nodes)-1}})
            self.assertNotEqual(first, second)
            before = list(memory.db.iterdump())
            report = weighted_proof_portfolio(ctx, costs={first: 4, second: 2})
            self.assertEqual(report["verified_route_count"], 2)
            self.assertEqual(report["minimum_withdrawal_cost"], 6)
            report = weighted_proof_portfolio(ctx, protected=[first])
            self.assertFalse(report["withdrawal_feasible"])
            self.assertIsNone(report["minimum_withdrawal_cost"])
            self.assertEqual(list(memory.db.iterdump()), before)
            memory.quarantine(first, "test controlled withdrawal")
            report = weighted_proof_portfolio(ctx)
            self.assertEqual(report["verified_route_count"], 1)
            self.assertEqual(report["minimum_cost_withdrawal_sets"], [[second]])
            with self.assertRaises(ValueError):
                weighted_proof_portfolio(ctx, protected=[first])
        finally:
            memory.close()

    def test_simulated_replay_lifecycle(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self._replay_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_replay_lifecycle(self):
        self._replay_lifecycle()


if __name__ == "__main__":
    unittest.main()
