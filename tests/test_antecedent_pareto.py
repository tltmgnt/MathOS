import itertools
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remetheon.memory.antecedent_pareto import antecedent_layers
from remetheon.memory.case_research import expand_proof_portfolio_multistep, proof_portfolio
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.proof_discovery import primitive
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError
from scripts.contextual_strategy_benchmark import eq, rule
from scripts.contextual_strategy_evaluation import binary


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class AntecedentParetoTests(unittest.TestCase):
    def test_exhaustive_layer_oracle(self):
        vectors = list(itertools.product((1, 2), repeat=3))
        for size in range(5):
            for sample in itertools.combinations_with_replacement(vectors, size):
                rows = [{"goal": f"{i:064x}", "avoided": v[0],
                         "support_size": v[1], "graph_size": v[2]}
                        for i, v in enumerate(sample)]
                remaining = {r["goal"]: (r["avoided"], -r["support_size"], -r["graph_size"])
                             for r in rows}
                expected = []
                while remaining:
                    front = {g for g, v in remaining.items()
                             if not any(u != v and all(a >= b for a, b in zip(u, v))
                                        for u in remaining.values())}
                    expected.append(front)
                    remaining = {g: v for g, v in remaining.items() if g not in front}
                self.assertEqual(list(map(set, antecedent_layers(rows)["layers"])), expected)
                self.assertEqual(antecedent_layers(rows), antecedent_layers(rows[::-1]))

    def test_bounds_and_invalid_inputs(self):
        row = {"goal": "a"*64, "avoided": 1, "support_size": 2, "graph_size": 3}
        other = {**row, "goal": "b"*64}
        with self.assertRaises(ResourceLimitError):
            antecedent_layers([row, other], limits=Limits(max_work=1))
        with self.assertRaises(ResourceLimitError):
            antecedent_layers([row, other], limits=Limits(max_frontier=1))
        with self.assertRaises(ValueError):
            antecedent_layers([row, row])
        with self.assertRaises(ValueError):
            antecedent_layers([{**row, "avoided": True}])

    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/"pareto.sqlite"
            target = eq(91)
            a, b, c, d = (eq(n) for n in (92, 93, 94, 95))
            premises = [binary("and", a, b), binary("and", c, d)]
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], target)
                direct = mem.admit(target, {"kind": "term", "term": primitive(target, ctx.profile)})
                sources = {rule(mem, p, 91) for p in premises}
                event = expand_proof_portfolio_multistep(ctx, allocation_policy="pareto",
                                                        max_discovery_steps=2)
                self.assertEqual(event["status"], "antecedent_step_limit", event)
                self.assertEqual(len(event["antecedent_layers"]), 1)
                self.assertEqual(len(event["antecedent_layers"][0]), 2)
                self.assertEqual(len({e["antecedent"] for e in event["antecedent_search"]}), 2)
                self.assertEqual(proof_portfolio(ctx)["minimum_withdrawal_count"], 1)
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                ctx = ContextualDiscovery(mem, [], target)
                event = expand_proof_portfolio_multistep(ctx, allocation_policy="pareto",
                                                        max_discovery_steps=32)
                self.assertEqual(event["status"], "portfolio_expanded", event)
                self.assertIn(event["source"], sources)
                self.assertEqual(event["minimum_withdrawal_after"], 2)
                self.assertLessEqual(len(event["antecedent_search"]), 32)
                self.assertEqual(set(proof_portfolio(ctx)["supports"]), {direct, event["proof"]})
                mem.quarantine(direct, "controlled withdrawal")
                self.assertEqual(proof_portfolio(ctx)["preferred_proof"], event["proof"])
            finally:
                mem.close()

    def test_simulated_round_robin_restart(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_round_robin_restart(self):
        self._lifecycle()


if __name__ == "__main__":
    unittest.main()
