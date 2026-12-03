"""Multi-anchor proposal tests; only the real kernel tests certify instances."""
import itertools
import os
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_schema import _joint_bindings, prove_with_schemas, specialize_contextual
from remetheon.memory.theorem_memory import INIT_PROFILE, TheoremMemory
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


def nat(n):
    return graph({"op": "nat", "value": n})


def eq(a, b):
    return graph({"op": "nat", "value": a}, {"op": "nat", "value": b},
                 {"op": "eq", "left": 0, "right": 1})


def schema(mem):
    # forall n m : Nat, n = 0 -> m = m
    goal = graph({"op": "const", "name": "Nat"},
                 {"op": "var", "binder": 0}, {"op": "var", "binder": 1},
                 {"op": "nat", "value": 0}, {"op": "eq", "left": 1, "right": 3},
                 {"op": "eq", "left": 2, "right": 2},
                 {"op": "arrow", "left": 4, "right": 5},
                 {"op": "forall", "binder": 1, "domain": 0, "body": 6},
                 {"op": "forall", "binder": 0, "domain": 0, "body": 7})
    term = graph({"op": "const", "name": "Nat"},
                 {"op": "var", "binder": 0}, {"op": "var", "binder": 1},
                 {"op": "nat", "value": 0}, {"op": "eq", "left": 1, "right": 3},
                 {"op": "const", "name": "Eq.refl"},
                 {"op": "app", "fn": 5, "args": [2]},
                 {"op": "lambda", "binder": 2, "domain": 4, "body": 6},
                 {"op": "lambda", "binder": 1, "domain": 0, "body": 7},
                 {"op": "lambda", "binder": 0, "domain": 0, "body": 8})
    return mem.admit(goal, {"kind": "term", "term": term})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


def bindings(pieces, params=(0,1,2), limits=None):
    return list(_joint_bindings(pieces, params, INIT_PROFILE,
                               Budget(Limits() if limits is None else limits)))


class MultiAnchorTests(unittest.TestCase):
    def test_exhaustive_compatible_unions(self):
        # Independent oracle enumerates subsets and checks consistent values.
        raw = [{0: 1}, {0: 2}, {1: 3}, {1: 4}, {2: 5}, {0: 1, 2: 6}]
        comparisons = 0
        for mask in itertools.product((False, True), repeat=len(raw)):
            pool = [p for p, include in zip(raw, mask) if include]
            expected = set()
            for sub in itertools.product((False, True), repeat=len(pool)):
                joined = {}
                valid = True
                for p, include in zip(pool, sub):
                    if include:
                        for k, v in p.items():
                            if k in joined and joined[k] != v:
                                valid = False
                            joined[k] = v
                if valid and len(joined) == 3:
                    expected.add(tuple(joined[k] for k in range(3)))
            actual = bindings([{k: nat(v) for k, v in p.items()} for p in pool])
            actual_values = [tuple(g["nodes"][g["root"]]["value"] for g in args)
                             for args in actual]
            self.assertEqual(set(actual_values), expected)
            self.assertEqual(len(actual_values), len(set(actual_values)))
            comparisons += 1
        self.assertEqual(comparisons, 64)

    def test_conflict_alpha_agreement_and_frontier(self):
        self.assertEqual(bindings([{0:nat(1), 1:nat(2)}, {0:nat(3), 2:nat(4)}]), [])
        def closed(b):
            return graph({"op":"prop"}, {"op":"var", "binder":b},
                         {"op":"arrow", "left":1, "right":1},
                         {"op":"forall", "binder":b, "domain":0, "body":2})
        self.assertEqual(len(bindings([{0:closed(8), 1:nat(2)},
                                       {0:closed(9), 2:nat(4)}])), 1)
        with self.assertRaises(ResourceLimitError):
            bindings([{0:nat(1)}, {1:nat(2)}], limits=Limits(max_frontier=1))

    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            source = schema(mem)
            ctx = ContextualDiscovery(mem, [eq(2,0)], eq(7,7))
            self.assertEqual(specialize_contextual(ctx)["instances"], [])
            # Neither the antecedent nor the consequent binds both n and m.
            result = prove_with_schemas(ctx, multi_anchor=True)
            self.assertEqual(result["status"], "kernel_checked", result)
            instances = result["specialization"]["instances"]
            self.assertEqual(len(instances), 1)
            instance = instances[0]
            self.assertEqual(instance["arguments"], [nat(2), nat(7)])
            self.assertEqual(mem.replay(instance["proof"])["record"]["dependencies"], [source])
            self.assertIn(instance["proof"], mem.replay(result["proof"])["record"]["dependencies"])
            self.assertEqual(list(mem.exact_candidates(eq(7,7))), [])
            self.assertEqual(list(mem.exact_candidates(eq(2,0))), [])
            self.assertEqual(specialize_contextual(
                ContextualDiscovery(mem, [], eq(7,7)), multi_anchor=True)["instances"], [])
            mem.quarantine(source, "withdraw schema")
            with self.assertRaises(ValueError):
                mem.replay(result["proof"])
            self.assertEqual(specialize_contextual(ctx, multi_anchor=True)["instances"], [])
        finally:
            mem.close()

    def test_simulated_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_lifecycle(self):
        self._lifecycle()

    def test_limit_does_not_admit_unchecked_instance(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                schema(mem)
                ctx = ContextualDiscovery(mem, [eq(2,0)], eq(7,7))
                before = list(mem.db.iterdump())
                report = prove_with_schemas(ctx, multi_anchor=True, limits=Limits(max_frontier=1))
                self.assertEqual(report["status"], "deferred")
                self.assertEqual(list(mem.db.iterdump()), before)
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
