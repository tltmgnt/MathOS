"""Lexically scoped substitution, dependent types and replay-gated reuse."""
import os
import unittest

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_schema import _instantiate_scoped, prove_with_schemas, specialize_contextual
from remetheon.memory.theorem_memory import INIT_PROFILE, TheoremMemory
from remetheon.memory.universal_ir import render
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


TRUE = graph({"op": "const", "name": "True"})
FALSE = graph({"op": "const", "name": "False"})


def instantiate(body, args, limits=None):
    return _instantiate_scoped(body, list(range(len(args))), args, INIT_PROFILE,
                               Budget(Limits() if limits is None else limits))


def eq(n):
    return graph({"op": "nat", "value": n}, {"op": "eq", "left": 0, "right": 0})


def proof_eq(n):
    return graph({"op": "nat", "value": n}, {"op": "const", "name": "Eq.refl"},
                 {"op": "app", "fn": 1, "args": [0]},
                 {"op": "eq", "left": 2, "right": 2})


def nested_schema(mem):
    # forall P : Prop, P -> forall Q : Prop, Q -> P.
    goal = graph({"op": "prop"}, {"op": "var", "binder": 0},
                 {"op": "var", "binder": 1}, {"op": "arrow", "left": 2, "right": 1},
                 {"op": "forall", "binder": 1, "domain": 0, "body": 3},
                 {"op": "arrow", "left": 1, "right": 4},
                 {"op": "forall", "binder": 0, "domain": 0, "body": 5})
    term = graph({"op": "prop"}, {"op": "var", "binder": 0},
                 {"op": "var", "binder": 1}, {"op": "var", "binder": 2},
                 {"op": "lambda", "binder": 3, "domain": 2, "body": 3},
                 {"op": "lambda", "binder": 1, "domain": 0, "body": 4},
                 {"op": "lambda", "binder": 2, "domain": 1, "body": 5},
                 {"op": "lambda", "binder": 0, "domain": 0, "body": 6})
    return mem.admit(goal, {"kind": "term", "term": term})


def dependent_schema(mem):
    # forall n : Nat, forall h : n = n, h = h -> n = n.
    goal = graph({"op": "const", "name": "Nat"}, {"op": "var", "binder": 0},
                 {"op": "eq", "left": 1, "right": 1}, {"op": "var", "binder": 1},
                 {"op": "eq", "left": 3, "right": 3},
                 {"op": "arrow", "left": 4, "right": 2},
                 {"op": "forall", "binder": 1, "domain": 2, "body": 5},
                 {"op": "forall", "binder": 0, "domain": 0, "body": 6})
    term = graph({"op": "const", "name": "Nat"}, {"op": "var", "binder": 0},
                 {"op": "eq", "left": 1, "right": 1}, {"op": "var", "binder": 1},
                 {"op": "eq", "left": 3, "right": 3},
                 {"op": "const", "name": "Eq.refl"}, {"op": "app", "fn": 5, "args": [1]},
                 {"op": "lambda", "binder": 2, "domain": 4, "body": 6},
                 {"op": "lambda", "binder": 1, "domain": 2, "body": 7},
                 {"op": "lambda", "binder": 0, "domain": 0, "body": 8})
    return mem.admit(goal, {"kind": "term", "term": term})


class ScopedSchemaTests(unittest.TestCase):
    def test_shared_node_under_shadow_and_outside(self):
        body = graph({"op": "prop"}, {"op": "var", "binder": 0},
                     {"op": "arrow", "left": 1, "right": 1},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 2},
                     {"op": "and", "left": 1, "right": 3})
        expected = graph({"op": "const", "name": "True"}, {"op": "prop"},
                         {"op": "var", "binder": 0}, {"op": "arrow", "left": 2, "right": 2},
                         {"op": "forall", "binder": 0, "domain": 1, "body": 3},
                         {"op": "and", "left": 0, "right": 4})
        self.assertEqual(render(instantiate(body, [TRUE])), render(expected))

    def test_domain_before_mask_and_closed_argument(self):
        body = graph({"op": "var", "binder": 0}, {"op": "eq", "left": 0, "right": 0},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 1})
        expected = graph({"op": "const", "name": "True"}, {"op": "var", "binder": 0},
                         {"op": "eq", "left": 1, "right": 1},
                         {"op": "forall", "binder": 0, "domain": 0, "body": 2})
        self.assertEqual(render(instantiate(body, [TRUE])), render(expected))
        # A closed argument may itself contain a binder with the same name.
        closed = graph({"op": "prop"}, {"op": "var", "binder": 1},
                       {"op": "arrow", "left": 1, "right": 1},
                       {"op": "forall", "binder": 1, "domain": 0, "body": 2})
        outer = graph({"op": "prop"}, {"op": "var", "binder": 0},
                      {"op": "forall", "binder": 1, "domain": 0, "body": 1})
        result = instantiate(outer, [closed])
        self.assertIn(render(closed), render(result))
        with self.assertRaises(ValueError):
            instantiate(outer, [graph({"op": "var", "binder": 1})])
        with self.assertRaises(ResourceLimitError):
            instantiate(outer, [closed], Limits(max_nodes=2))

    def test_deep_iterative_scope(self):
        nodes = [{"op": "prop"}, {"op": "var", "binder": 0}]
        for i in range(1, 1501):
            nodes.append({"op": "forall", "binder": i, "domain": 0, "body": len(nodes)-1})
        result = instantiate({"nodes": nodes, "root": len(nodes)-1}, [TRUE])
        self.assertIn(render(TRUE), render(result))
        self.assertEqual(sum(n["op"] == "forall" for n in result["nodes"]), 1500)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_nested_schema_kernel_and_quarantine(self):
        mem = TheoremMemory(":memory:")
        try:
            parent = nested_schema(mem)
            target = graph({"op": "prop"}, {"op": "var", "binder": 1},
                           {"op": "const", "name": "False"},
                           {"op": "arrow", "left": 1, "right": 2},
                           {"op": "forall", "binder": 1, "domain": 0, "body": 3})
            ctx = ContextualDiscovery(mem, [FALSE], target)
            self.assertEqual(specialize_contextual(ctx)["instances"], [])
            result = prove_with_schemas(ctx, scoped=True)
            self.assertEqual(result["status"], "kernel_checked", result)
            instances = result["specialization"]["instances"]
            self.assertTrue(any(i["schema"] == parent and i["arguments"] == [FALSE] for i in instances))
            self.assertEqual(list(mem.exact_candidates(target)), [])
            self.assertEqual(list(mem.exact_candidates(FALSE)), [])
            mem.quarantine(parent, "withdraw nested schema")
            with self.assertRaises(ValueError):
                mem.replay(result["proof"])
        finally:
            mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_dependent_argument_kernel_accepts_and_rejects(self):
        mem = TheoremMemory(":memory:")
        try:
            parent = dependent_schema(mem)
            ctx = ContextualDiscovery(mem, [proof_eq(2)], eq(2))
            report = specialize_contextual(ctx, multi_anchor=True, scoped=True)
            self.assertEqual(report["status"], "complete")
            self.assertTrue(any(i["schema"] == parent and render(i["arguments"][0]) == "(2 : Nat)"
                                and "Eq" in render(i["arguments"][1]) for i in report["instances"]), report)
            self.assertTrue(any(o["status"] == "candidate_rejected" for o in report["observations"]), report)
            result = prove_with_schemas(ctx, multi_anchor=True, scoped=True)
            self.assertEqual(result["status"], "kernel_checked", result)
            self.assertEqual(list(mem.exact_candidates(eq(2))), [])
            mem.quarantine(parent, "withdraw dependent schema")
            with self.assertRaises(ValueError):
                mem.replay(result["proof"])
        finally:
            mem.close()


if __name__ == "__main__":
    unittest.main()
