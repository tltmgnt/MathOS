import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_composition import forward_term, prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.proof_discovery import _arrow
from remetheon.memory.theorem_memory import TheoremMemory, _append
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


FALSE = graph({"op": "const", "name": "False"})
TRUE = graph({"op": "const", "name": "True"})


def eq(n):
    return graph({"op": "nat", "value": n}, {"op": "eq", "left": 0, "right": 0})


def rule(mem, antecedent, n):
    nodes = []
    domain = _append(nodes, antecedent)
    fn = len(nodes)
    nodes.append({"op": "const", "name": "Eq.refl"})
    arg = len(nodes)
    nodes.append({"op": "nat", "value": n})
    body = len(nodes)
    nodes.append({"op": "app", "fn": fn, "args": [arg]})
    nodes.append({"op": "lambda", "binder": 0, "domain": domain, "body": body})
    return mem.admit(_arrow(antecedent, eq(n)), {"kind": "term",
                    "term": {"nodes": nodes, "root": len(nodes)-1}})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ContextCompositionTests(unittest.TestCase):
    def test_forward_cycles_and_arrow_introduction(self):
        mem = TheoremMemory(":memory:")
        try:
            self.assertIsNone(forward_term(ContextualDiscovery(mem, [_arrow(FALSE, FALSE)], FALSE)))
            self.assertIsNotNone(forward_term(ContextualDiscovery(mem, [], _arrow(FALSE, FALSE))))
            self.assertIsNotNone(forward_term(ContextualDiscovery(mem, [FALSE, _arrow(FALSE, eq(0))], eq(0))))
        finally:
            mem.close()

    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "context.sqlite"
            mem = TheoremMemory(path)
            a, b = rule(mem, FALSE, 0), rule(mem, eq(0), 1)
            ctx = ContextualDiscovery(mem, [FALSE], eq(1))
            self.assertEqual(prove_with_records(ctx, [b])["status"], "unresolved")
            self.assertEqual(prove_with_records(ctx, [a,b], max_replays=1)["status"], "deferred")
            self.assertEqual(prove_with_records(ctx, [a,b], limits=Limits(max_work=1))["status"], "deferred")
            result = prove_with_records(ctx, [a,b,a])
            self.assertEqual(result["status"], "kernel_checked", result)
            proof = result["proof"]
            item = mem.replay(proof)
            self.assertEqual(item["evidence"]["id"], ctx.goal_id)
            self.assertEqual(set(item["record"]["dependencies"]), {a,b,result["combinator"]})
            self.assertEqual(list(mem.exact_candidates(FALSE)), [])
            self.assertEqual(list(mem.exact_candidates(eq(0))), [])
            self.assertEqual(list(mem.exact_candidates(eq(1))), [])
            goal = ContextualDiscovery(mem, [], _arrow(FALSE, eq(1)))
            arrow = prove_with_records(goal, [a,b])
            self.assertEqual(arrow["status"], "kernel_checked", arrow)
            mem.close()
            mem = TheoremMemory(path)
            try:
                self.assertEqual(mem.replay(proof)["evidence"]["id"], ctx.goal_id)
                mem.quarantine(a, "withdraw source implication")
                with self.assertRaises(ValueError):
                    mem.replay(proof)
                with self.assertRaises(ValueError):
                    mem.replay(arrow["proof"])
                self.assertEqual(prove_with_records(ContextualDiscovery(mem, [FALSE], eq(1)), [a,b])["status"], "deferred")
                # The combinator is independent: its source propositions
                # are explicit arguments, not assumed or inlined facts.
                self.assertEqual(mem.replay(result["combinator"])["record"]["dependencies"], [])
            finally:
                mem.close()

    def test_lifecycle_simulated(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_lifecycle_actual_kernel(self):
        self._lifecycle()

    def test_deferred_before_admission(self):
        with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
            mem = TheoremMemory(":memory:")
            try:
                ctx = ContextualDiscovery(mem, [FALSE], FALSE)
                self.assertEqual(prove_with_records(ctx, [])["status"], "deferred")
                self.assertEqual(list(mem.exact_candidates(ctx.conditional_graph)), [])
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
