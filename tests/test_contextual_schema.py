import os
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_schema import specialize_contextual, prove_with_schemas
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


FALSE = graph({"op": "const", "name": "False"})
TRUE = graph({"op": "const", "name": "True"})


def eq(a, b):
    return graph({"op": "nat", "value": a}, {"op": "nat", "value": b},
                 {"op": "eq", "left": 0, "right": 1})


def schema(mem):
    # forall n : Nat, False -> n = n
    goal = graph({"op": "const", "name": "Nat"}, {"op": "var", "binder": 0},
                 {"op": "eq", "left": 1, "right": 1},
                 {"op": "const", "name": "False"},
                 {"op": "arrow", "left": 3, "right": 2},
                 {"op": "forall", "binder": 0, "domain": 0, "body": 4})
    term = graph({"op": "const", "name": "Nat"}, {"op": "var", "binder": 0},
                 {"op": "const", "name": "Eq.refl"},
                 {"op": "app", "fn": 2, "args": [1]},
                 {"op": "const", "name": "False"},
                 {"op": "lambda", "binder": 1, "domain": 4, "body": 3},
                 {"op": "lambda", "binder": 0, "domain": 0, "body": 5})
    return mem.admit(goal, {"kind": "term", "term": term})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ContextualSchemaTests(unittest.TestCase):
    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            parent = schema(mem)
            goal = eq(7, 7)
            ctx = ContextualDiscovery(mem, [FALSE], goal)
            result = prove_with_schemas(ctx)
            self.assertEqual(result["status"], "kernel_checked", result)
            instances = result["specialization"]["instances"]
            self.assertEqual(len(instances), 1)
            instance = instances[0]
            self.assertEqual(instance["schema"], parent)
            self.assertEqual(instance["arguments"], [graph({"op": "nat", "value": 7})])
            self.assertEqual(instance["graph"]["nodes"][instance["graph"]["root"]]["op"], "arrow")
            self.assertEqual(mem.replay(instance["proof"])["record"]["dependencies"], [parent])
            self.assertIn(instance["proof"], mem.replay(result["proof"])["record"]["dependencies"])
            self.assertEqual(list(mem.exact_candidates(goal)), [])
            self.assertEqual(list(mem.exact_candidates(FALSE)), [])
            self.assertEqual(prove_with_schemas(ContextualDiscovery(mem, [], goal))["status"], "unresolved")
            self.assertEqual(specialize_contextual(ContextualDiscovery(mem, [], eq(7, 8)))["instances"], [])
            mem.quarantine(parent, "withdraw schema")
            for rid in (instance["proof"], result["proof"]):
                with self.assertRaises(ValueError):
                    mem.replay(rid)
            self.assertEqual(specialize_contextual(ctx)["instances"], [])
        finally:
            mem.close()

    def test_simulated_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_lifecycle(self):
        self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_wrong_parameter_type_rejected(self):
        mem = TheoremMemory(":memory:")
        try:
            schema(mem)
            # The syntactic match proposes True for a Nat parameter.
            target = graph({"op": "const", "name": "True"},
                           {"op": "eq", "left": 0, "right": 0})
            report = specialize_contextual(ContextualDiscovery(mem, [FALSE], target))
            self.assertEqual(report["instances"], [])
            self.assertTrue(any(x["status"] == "candidate_rejected"
                                for x in report["observations"]), report)
        finally:
            mem.close()

    def test_budget_and_deferred_backend(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                schema(mem)
                ctx = ContextualDiscovery(mem, [FALSE], eq(3, 3))
                before = list(mem.db.iterdump())
                self.assertEqual(prove_with_schemas(ctx, limits=Limits(max_work=1))["status"], "deferred")
                self.assertEqual(list(mem.db.iterdump()), before)
                with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
                    self.assertEqual(prove_with_schemas(ctx)["status"], "deferred")
                self.assertEqual(list(mem.db.iterdump()), before)
            finally:
                mem.close()

    def test_uninferred_parameter_and_nested_binder_are_not_guessed(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                # forall n : Nat, forall m : Nat, n = n; m is not inferable.
                g = graph({"op": "const", "name": "Nat"}, {"op": "var", "binder": 0},
                          {"op": "eq", "left": 1, "right": 1},
                          {"op": "forall", "binder": 1, "domain": 0, "body": 2},
                          {"op": "forall", "binder": 0, "domain": 0, "body": 3})
                mem.admit(g, {"kind": "term", "term": TRUE})
                # forall n : Nat, True -> forall m : Nat, m = m.
                nested = graph({"op": "const", "name": "Nat"}, {"op": "var", "binder": 1},
                               {"op": "eq", "left": 1, "right": 1},
                               {"op": "forall", "binder": 1, "domain": 0, "body": 2},
                               {"op": "const", "name": "True"},
                               {"op": "arrow", "left": 4, "right": 3},
                               {"op": "forall", "binder": 0, "domain": 0, "body": 5})
                mem.admit(nested, {"kind": "term", "term": TRUE})
                report = specialize_contextual(ContextualDiscovery(mem, [], eq(2, 2)))
                self.assertEqual(report["instances"], [])
                self.assertTrue(any(x["status"] == "unsupported_telescope"
                                    for x in report["observations"]))
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
