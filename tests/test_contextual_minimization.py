import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_composition import prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_minimization import minimize_records
from remetheon.memory.contextual_research import ContextualResearch
from remetheon.memory.proof_discovery import _arrow
from remetheon.memory.theorem_memory import TheoremMemory, _append
from remetheon.memory.universal_ir import obligation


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


class ContextualMinimizationTests(unittest.TestCase):
    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "proofs.sqlite"
            mem = TheoremMemory(path)
            try:
                a, b, noise = rule(mem, FALSE, 0), rule(mem, eq(0), 1), rule(mem, TRUE, 99)
                ctx = ContextualDiscovery(mem, [FALSE], eq(1))
                initial = prove_with_records(ctx, [noise, a, b])
                self.assertEqual(initial["status"], "kernel_checked", initial)
                original = initial["proof"]
                partial = minimize_records(ctx, original, max_trials=1)
                self.assertEqual(partial["status"], "kernel_checked", partial)
                self.assertEqual(partial["optimization_status"], "trial_limit")
                self.assertEqual(partial["selected_records"], [a, b])
                result = minimize_records(ctx, original)
                self.assertEqual(result["status"], "kernel_checked", result)
                self.assertEqual(result["optimization_status"], "deletion_pass_complete")
                self.assertEqual(result["minimality_certification"], "NOT_CERTIFIED")
                self.assertEqual(result["selected_records"], [a, b])
                self.assertEqual(result["removed_records"], [noise])
                self.assertEqual([t["accepted"] for t in result["trials"]], [True, False, False])
                proof = result["proof"]
                self.assertNotEqual(proof, original)
                self.assertIn(noise, mem.replay(original)["record"]["dependencies"])
                self.assertNotIn(noise, mem.replay(proof)["record"]["dependencies"])
                self.assertEqual(list(mem.exact_candidates(FALSE)), [])
                self.assertEqual(list(mem.exact_candidates(eq(1))), [])
            finally:
                mem.close()
            mem = TheoremMemory(path)
            try:
                mem.quarantine(noise, "withdraw redundant source")
                with self.assertRaises(ValueError):
                    mem.replay(original)
                self.assertEqual(mem.replay(proof)["evidence"]["id"], ctx.goal_id)
                mem.quarantine(a, "withdraw retained source")
                with self.assertRaises(ValueError):
                    mem.replay(proof)
            finally:
                mem.close()

    def test_simulated_reduction_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_reduction_lifecycle(self):
        self._lifecycle()

    def test_deferred_trial_retains_checked_incumbent(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                noise = rule(mem, TRUE, 99)
                ctx = ContextualDiscovery(mem, [FALSE], FALSE)
                original = prove_with_records(ctx, [noise])["proof"]
                with patch("remetheon.memory.contextual_minimization.prove_with_records",
                           return_value={"status": "deferred"}):
                    result = minimize_records(ctx, original)
                self.assertEqual(result["status"], "kernel_checked")
                self.assertEqual(result["optimization_status"], "deferred")
                self.assertEqual(result["proof"], original)
                self.assertEqual(result["selected_records"], [noise])
                self.assertEqual(minimize_records(ctx, original, max_trials=0)["proof"], original)
                mem.quarantine(noise, "withdraw")
                failure = minimize_records(ctx, original)
                self.assertEqual(failure["status"], "deferred")
                self.assertNotIn("proof", failure)
            finally:
                mem.close()

    def test_persistent_optimization_observation(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b = rule(mem, FALSE, 0), rule(mem, eq(0), 1)
                session = ContextualResearch(ContextualDiscovery(mem, [FALSE], eq(1)))
                self.assertEqual(session.minimize()["optimization_status"], "no_incumbent")
                self.assertEqual(session.step()["status"], "progress")
                self.assertEqual(session.step()["status"], "progress")
                initial = session.step()
                self.assertEqual(initial["status"], "kernel_checked", initial)
                result = session.minimize()
                self.assertEqual(result["status"], "kernel_checked", result)
                self.assertEqual(set(result["selected_records"]), {a, b})
                self.assertEqual(session.step()["proof"], result["proof"])
                self.assertEqual(list(session.history())[-1]["status"], "optimization")
                mem.quarantine(a, "withdraw")
                self.assertEqual(session.minimize()["status"], "deferred")
                self.assertEqual(session._state()[3], result["proof"])
                self.assertEqual(session.step()["status"], "deferred")
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
