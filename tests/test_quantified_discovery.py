"""Scoped quantified synthesis, fresh kernel replay and instance reuse."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mathos.memory.quantified_discovery import prove_quantified, quantified_term
from mathos.memory.theorem_memory import TheoremMemory, _contract, INIT_PROFILE
from mathos.memory.theorem_schema import generalize_pair, match_schema
from mathos.memory.universal_ir import obligation
from mathos.proof_analysis.tga_engine import Limits


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


def symbolic_implication():
    # forall P Q : Prop, (P -> Q) -> (P /\\ True) -> Q /\\ P
    return graph({"op": "prop"}, {"op": "var", "binder": 7},
                 {"op": "var", "binder": 11},
                 {"op": "arrow", "left": 1, "right": 2},
                 {"op": "const", "name": "True"},
                 {"op": "and", "left": 1, "right": 4},
                 {"op": "and", "left": 2, "right": 1},
                 {"op": "arrow", "left": 5, "right": 6},
                 {"op": "arrow", "left": 3, "right": 7},
                 {"op": "forall", "binder": 11, "domain": 0, "body": 8},
                 {"op": "forall", "binder": 7, "domain": 0, "body": 9})


def dependent_predicate():
    # forall (P : Nat -> Prop) (n : Nat), P n -> P n /\\ n = n
    return graph({"op": "const", "name": "Nat"}, {"op": "prop"},
                 {"op": "arrow", "left": 0, "right": 1},
                 {"op": "var", "binder": 3}, {"op": "var", "binder": 5},
                 {"op": "app", "fn": 3, "args": [4]},
                 {"op": "eq", "left": 4, "right": 4},
                 {"op": "and", "left": 5, "right": 6},
                 {"op": "arrow", "left": 5, "right": 7},
                 {"op": "forall", "binder": 5, "domain": 0, "body": 8},
                 {"op": "forall", "binder": 3, "domain": 2, "body": 9})


def repeated_equality(n):
    return graph({"op": "nat", "value": n}, {"op": "eq", "left": 0, "right": 0},
                 {"op": "and", "left": 1, "right": 1})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class QuantifiedDiscoveryTests(unittest.TestCase):
    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "quantified.sqlite"
            mem = TheoremMemory(db)
            saved = []
            try:
                for goal in (symbolic_implication(), dependent_predicate()):
                    report = prove_quantified(mem, goal)
                    self.assertEqual(report["status"], "kernel_checked", report)
                    self.assertEqual(report["goal"], obligation(goal)["id"])
                    saved.append((goal, report["proof"]))
                # Existing anti-unification only proposes a conjecture.
                # The new fragment must prove its conjunction at arbitrary n.
                candidate = generalize_pair(
                    repeated_equality(2), repeated_equality(7),
                    graph({"op": "const", "name": "Nat"}))
                self.assertEqual(candidate["status"], "conjecture")
                self.assertEqual(list(mem.exact_candidates(candidate["graph"])), [])
                result = prove_quantified(mem, candidate["graph"])
                self.assertEqual(result["status"], "kernel_checked", result)
                parent = result["proof"]
                saved.append((candidate["graph"], parent))
                target = repeated_equality(123)
                args = match_schema(candidate["graph"], target)
                self.assertIsNotNone(args)
                self.assertEqual(list(mem.exact_candidates(target)), [])
                instance = mem.specialize(target, parent, args)
                self.assertEqual(mem.replay(instance)["record"]["dependencies"], [parent])
                self.assertEqual(mem.replay(instance)["evidence"]["id"], obligation(target)["id"])
                self.assertEqual(mem.db.execute("SELECT COUNT(*) FROM theorem_record").fetchone()[0], 4)
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                for goal, rid in saved:
                    item = mem.replay(rid)
                    self.assertEqual(item["evidence"]["id"], obligation(goal)["id"])
                    self.assertIsNotNone(item["term"])
                mem.quarantine(parent, "withdraw generalized theorem")
                with self.assertRaises(ValueError):
                    mem.replay(instance)
            finally:
                mem.close()

    def test_simulated_quantified_lifecycle(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_quantified_lifecycle(self):
        self._lifecycle()

    def test_unresolved_and_deferred_do_not_admit_assumptions(self):
        goal = graph({"op": "prop"}, {"op": "var", "binder": 0},
                     {"op": "var", "binder": 1}, {"op": "arrow", "left": 1, "right": 2},
                     {"op": "forall", "binder": 1, "domain": 0, "body": 3},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 4})
        mem = TheoremMemory(":memory:")
        try:
            before = list(mem.db.iterdump())
            self.assertIsNone(quantified_term(goal))
            self.assertEqual(prove_quantified(mem, goal)["status"], "unresolved")
            self.assertEqual(prove_quantified(mem, symbolic_implication(),
                                             limits=Limits(max_work=1))["status"], "deferred")
            with patch("mathos.memory.general_theorem.check", return_value={"status": "deferred"}):
                self.assertEqual(prove_quantified(mem, symbolic_implication())["status"], "deferred")
            self.assertEqual(list(mem.db.iterdump()), before)
        finally:
            mem.close()

    def test_shadowed_telescope_declines(self):
        goal = graph({"op": "prop"}, {"op": "var", "binder": 0},
                     {"op": "arrow", "left": 1, "right": 1},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 2},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 3})
        self.assertIsNone(quantified_term(goal))


if __name__ == "__main__":
    unittest.main()
