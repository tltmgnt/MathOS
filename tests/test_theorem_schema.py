import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_schema import (
    alpha_equal, match_schema, generalize_pair, verify_generalization,
    specialize_matching,
)
from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure
from remetheon.memory.proof_discovery import ProofDiscovery
from remetheon.memory.universal_ir import obligation


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


NAT = graph({"op": "const", "name": "Nat"})
PROP = graph({"op": "prop"})


def eq(a, b):
    return graph({"op": "nat", "value": a}, {"op": "nat", "value": b},
                 {"op": "eq", "left": 0, "right": 1})


def identity(binder):
    return graph({"op": "prop"}, {"op": "var", "binder": binder},
                 {"op": "arrow", "left": 1, "right": 1},
                 {"op": "forall", "binder": binder, "domain": 0, "body": 2})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class SchemaTests(unittest.TestCase):
    def test_alpha_equivalence(self):
        self.assertTrue(alpha_equal(identity(2), identity(99)))
        self.assertFalse(alpha_equal(eq(2, 2), eq(2, 3)))

    def test_repeated_hole_and_matching(self):
        result = generalize_pair(eq(2, 2), eq(7, 7), NAT)
        self.assertEqual(result["status"], "conjecture")
        self.assertEqual(len(result["instances"][0]), 1)
        args = match_schema(result["graph"], eq(123, 123))
        self.assertEqual(args, [graph({"op": "nat", "value": 123})])
        self.assertIsNone(match_schema(result["graph"], eq(123, 124)))

    def test_capture_rejected(self):
        # forall P : Prop, True ∧ (forall x : Prop, P -> x)
        schema = graph({"op": "prop"}, {"op": "var", "binder": 0},
                       {"op": "var", "binder": 1},
                       {"op": "arrow", "left": 1, "right": 2},
                       {"op": "forall", "binder": 1, "domain": 0, "body": 3},
                       {"op": "const", "name": "True"},
                       {"op": "and", "left": 5, "right": 4},
                       {"op": "forall", "binder": 0, "domain": 0, "body": 6})
        target = graph({"op": "prop"}, {"op": "var", "binder": 9},
                       {"op": "arrow", "left": 1, "right": 1},
                       {"op": "forall", "binder": 9, "domain": 0, "body": 2},
                       {"op": "const", "name": "True"},
                       {"op": "and", "left": 4, "right": 3})
        # P cannot be instantiated with the locally bound x.
        self.assertIsNone(match_schema(schema, target))

    def test_deep_alpha_traversal(self):
        nodes = [{"op": "const", "name": "True"}]
        for i in range(1, 1501):
            nodes.append({"op": "not", "arg": i-1})
        g = {"nodes": nodes, "root": 1500}
        self.assertTrue(alpha_equal(g, g))

    def test_deferred_is_not_proof(self):
        with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
            mem = TheoremMemory(":memory:")
            candidate = generalize_pair(eq(2, 2), eq(7, 7), NAT)
            self.assertEqual(verify_generalization(mem, candidate)["status"], "deferred")
            self.assertEqual(list(mem.schema_candidates()), [])
            mem.close()

    def test_dependency_recipe(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            candidate = generalize_pair(eq(2, 2), eq(7, 7), NAT)
            parent = verify_generalization(mem, candidate)["proof"]
            item = specialize_matching(mem, eq(99, 99))
            self.assertEqual(item["schema"], parent)
            self.assertEqual(mem.replay(item["proof"])["record"]["dependencies"], [parent])
            mem.quarantine(parent, "test")
            with self.assertRaises(ValueError):
                mem.replay(item["proof"])
            mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_generalization_and_specialization(self):
        mem = TheoremMemory(":memory:")
        candidate = generalize_pair(eq(2, 2), eq(7, 7), NAT)
        parent = verify_generalization(mem, candidate)["proof"]
        goal = eq(9001, 9001)
        result = specialize_matching(mem, goal)
        self.assertEqual(result["status"], "proved", result)
        self.assertEqual(mem.replay(result["proof"])["evidence"]["id"], obligation(goal)["id"])
        with self.assertRaises(ReplayFailure):
            mem.specialize(eq(3, 4), parent, [graph({"op": "nat", "value": 3})])
        with self.assertRaises(ReplayFailure):
            mem.specialize(eq(3, 3), parent, [PROP])
        # A non-reflexive candidate is not certified by observing two examples.
        bad = generalize_pair(eq(2, 2), eq(2, 7), NAT)
        self.assertEqual(verify_generalization(mem, bad)["status"], "unresolved")
        mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_schema_reuse_in_discovery(self):
        mem = TheoremMemory(":memory:")
        schema = graph({"op": "prop"}, {"op": "var", "binder": 0},
                       {"op": "const", "name": "True"},
                       {"op": "or", "left": 1, "right": 2},
                       {"op": "forall", "binder": 0, "domain": 0, "body": 3})
        term = graph({"op": "prop"}, {"op": "const", "name": "Or.inr"},
                     {"op": "const", "name": "True.intro"},
                     {"op": "app", "fn": 1, "args": [2]},
                     {"op": "lambda", "binder": 0, "domain": 0, "body": 3})
        parent = mem.admit(schema, {"kind": "term", "term": term})
        goal = graph({"op": "const", "name": "False"}, {"op": "const", "name": "True"},
                     {"op": "or", "left": 0, "right": 1})
        result = list(ProofDiscovery(mem, goal).run())[-1]
        self.assertEqual(result["status"], "proved")
        self.assertIn(parent, mem.replay(result["proof"])["record"]["dependencies"])
        mem.close()


if __name__ == "__main__":
    unittest.main()
