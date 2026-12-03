"""Scoped quantified synthesis, fresh kernel replay and instance reuse."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.quantified_discovery import prove_quantified, quantified_term
from remetheon.memory.theorem_memory import TheoremMemory, _contract, INIT_PROFILE
from remetheon.memory.theorem_schema import generalize_pair, match_schema
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits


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



def composed_implications():
    # forall P Q R : Prop, (P -> Q) -> (Q -> R) -> (P -> R) and (P -> P)
    return graph({"op": "prop"},
                 {"op": "var", "binder": 1}, {"op": "var", "binder": 2},
                 {"op": "var", "binder": 3},
                 {"op": "arrow", "left": 1, "right": 2},
                 {"op": "arrow", "left": 2, "right": 3},
                 {"op": "arrow", "left": 1, "right": 3},
                 {"op": "arrow", "left": 1, "right": 1},
                 {"op": "and", "left": 6, "right": 7},
                 {"op": "arrow", "left": 5, "right": 8},
                 {"op": "arrow", "left": 4, "right": 9},
                 {"op": "forall", "binder": 3, "domain": 0, "body": 10},
                 {"op": "forall", "binder": 2, "domain": 0, "body": 11},
                 {"op": "forall", "binder": 1, "domain": 0, "body": 12})


def dependent_witness():
    # forall (P : Prop) (h : P) (Q : P -> Prop) (k : Q h), Q h and P
    return graph({"op": "prop"}, {"op": "var", "binder": 1},
                 {"op": "arrow", "left": 1, "right": 0},
                 {"op": "var", "binder": 3}, {"op": "var", "binder": 2},
                 {"op": "app", "fn": 3, "args": [4]},
                 {"op": "and", "left": 5, "right": 1},
                 {"op": "forall", "binder": 4, "domain": 5, "body": 6},
                 {"op": "forall", "binder": 3, "domain": 2, "body": 7},
                 {"op": "forall", "binder": 2, "domain": 1, "body": 8},
                 {"op": "forall", "binder": 1, "domain": 0, "body": 9})


def missing_witness():
    # forall (P Q : Prop) (h : P), P and Q -- not derivable here.
    return graph({"op": "prop"}, {"op": "var", "binder": 1},
                 {"op": "var", "binder": 2},
                 {"op": "and", "left": 1, "right": 2},
                 {"op": "forall", "binder": 3, "domain": 1, "body": 3},
                 {"op": "forall", "binder": 2, "domain": 0, "body": 4},
                 {"op": "forall", "binder": 1, "domain": 0, "body": 5})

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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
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
            with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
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



    def _extended_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "extended.sqlite"
            mem = TheoremMemory(db)
            saved = []
            try:
                for goal in (composed_implications(), dependent_witness()):
                    self.assertIsNone(quantified_term(goal))
                    term = quantified_term(goal, extended=True)
                    self.assertIsNotNone(term)
                    self.assertEqual(term, quantified_term(goal, extended=True))
                    _contract(INIT_PROFILE, term)
                    result = prove_quantified(mem, goal, extended=True)
                    self.assertEqual(result["status"], "kernel_checked", result)
                    self.assertEqual(result["goal"], obligation(goal)["id"])
                    saved.append((goal, result["proof"]))
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 2)
                before = list(mem.db.iterdump())
                self.assertEqual(prove_quantified(mem, missing_witness(),
                    extended=True)["status"], "unresolved")
                self.assertEqual(prove_quantified(mem, composed_implications(),
                    extended=True, limits=Limits(max_work=1))["status"], "deferred")
                self.assertEqual(list(mem.db.iterdump()), before)
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                for goal, rid in saved:
                    item = mem.replay(rid)
                    self.assertEqual(item["evidence"]["id"], obligation(goal)["id"])
                    self.assertEqual(item["record"]["dependencies"], [])
                    self.assertIsNotNone(item["term"])
            finally:
                mem.close()

    def test_simulated_extended_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._extended_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_extended_lifecycle(self):
        self._extended_lifecycle()

    def test_extended_rejection_does_not_admit(self):
        mem = TheoremMemory(":memory:")
        try:
            before = list(mem.db.iterdump())
            with patch("remetheon.memory.general_theorem.check",
                       return_value={"status": "deferred"}):
                result = prove_quantified(mem, dependent_witness(), extended=True)
                self.assertEqual(result["status"], "deferred")
            self.assertEqual(list(mem.db.iterdump()), before)
        finally:
            mem.close()


def long_implication_chain(length=3):
    # All intermediate edge types are absent from the original graph.
    # forall P0 ... Pn : Prop, (P0 -> P1) -> ... ->
    #     (P(n-1) -> Pn) -> (P0 -> Pn) and (P0 -> P0)
    nodes = [{"op": "prop"}]
    for i in range(length + 1):
        nodes.append({"op": "var", "binder": i})
    def emit(node):
        nodes.append(node)
        return len(nodes) - 1
    assumptions = [emit({"op": "arrow", "left": i + 1, "right": i + 2})
                   for i in range(length)]
    target = emit({"op": "arrow", "left": 1, "right": length + 1})
    identity = emit({"op": "arrow", "left": 1, "right": 1})
    root = emit({"op": "and", "left": target, "right": identity})
    for a in reversed(assumptions):
        root = emit({"op": "arrow", "left": a, "right": root})
    for i in reversed(range(length + 1)):
        root = emit({"op": "forall", "binder": i, "domain": 0, "body": root})
    return {"nodes": nodes, "root": root}


class ResumableQuantifiedResearchTests(unittest.TestCase):
    def _restart_lifecycle(self):
        from remetheon.memory.quantified_research import QuantifiedResearch
        goal = long_implication_chain()
        self.assertIsNone(quantified_term(goal, extended=True))
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "frontier.sqlite"
            mem = TheoremMemory(db)
            try:
                research = QuantifiedResearch(mem, goal)
                initial = research.snapshot()
                self.assertEqual(initial["rounds"], 0)
                first = research.advance(work_cap=1, check_cap=0, expansion_steps=1)
                self.assertEqual(first["expanded_pairs"], 1)
                self.assertEqual(first["usage"]["charged_work_units"], 1)
                self.assertEqual(first["result"]["status"], "deferred")
                saved = research.snapshot()
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 0)
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                research = QuantifiedResearch(mem, goal)
                self.assertEqual(research.snapshot(), saved)
                result = research.advance(work_cap=100000, check_cap=20)
                self.assertGreater(result["new_arrows"], 0)
                self.assertTrue(result["closure_exhausted"])
                self.assertEqual(result["result"]["status"], "kernel_checked", result)
                proof = result["result"]["proof"]
                self.assertEqual(mem.replay(proof)["evidence"]["id"], obligation(goal)["id"])
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 1)
            finally:
                mem.close()

    def test_simulated_resume_and_expansion(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._restart_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_resume_and_expansion(self):
        self._restart_lifecycle()

    def test_many_rounds_match_one_round(self):
        from remetheon.memory.quantified_research import QuantifiedResearch
        goal = long_implication_chain(5)
        left, right = TheoremMemory(":memory:"), TheoremMemory(":memory:")
        try:
            a, b = QuantifiedResearch(left, goal), QuantifiedResearch(right, goal)
            first = a.advance(work_cap=0, check_cap=0)
            self.assertEqual(first["expanded_pairs"], 0)
            self.assertFalse(first["closure_exhausted"])
            # No theorem checker is needed for comparing candidate frontiers.
            for _ in range(10000):
                if a.snapshot()["closure_exhausted"]:
                    break
                a.advance(work_cap=1, check_cap=0, expansion_steps=1)
            self.assertTrue(a.snapshot()["closure_exhausted"])
            b.advance(work_cap=100000, check_cap=0, expansion_steps=100000)
            self.assertTrue(b.snapshot()["closure_exhausted"])
            self.assertEqual(a._load()[0]["pairs"], b._load()[0]["pairs"])
            self.assertGreater(a.snapshot()["rounds"], 128)
            self.assertGreater(a.snapshot()["new_arrows"], 0)
        finally:
            left.close()
            right.close()

    def test_unresolved_remains_non_evidence(self):
        from remetheon.memory.quantified_research import QuantifiedResearch
        mem = TheoremMemory(":memory:")
        try:
            research = QuantifiedResearch(mem, missing_witness())
            result = research.advance(work_cap=10000, check_cap=10)
            self.assertTrue(result["closure_exhausted"])
            self.assertEqual(result["result"]["status"], "unresolved")
            self.assertEqual(mem.db.execute(
                "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 0)
        finally:
            mem.close()



class PersistentSpecializationTests(unittest.TestCase):
    def _schema(self):
        # forall n : Nat, forall h : n = n, h = h
        return graph({"op": "const", "name": "Nat"},
                     {"op": "var", "binder": 0},
                     {"op": "eq", "left": 1, "right": 1},
                     {"op": "var", "binder": 1},
                     {"op": "eq", "left": 3, "right": 3},
                     {"op": "forall", "binder": 1, "domain": 2, "body": 4},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 5})

    def _target(self):
        # forall h : Nat.succ 0 = Nat.succ 0, h = h
        return graph({"op": "const", "name": "Nat.succ"},
                     {"op": "nat", "value": 0},
                     {"op": "app", "fn": 0, "args": [1]},
                     {"op": "eq", "left": 2, "right": 2},
                     {"op": "var", "binder": 9},
                     {"op": "eq", "left": 4, "right": 4},
                     {"op": "forall", "binder": 9, "domain": 3, "body": 5})

    def _seeds(self):
        return [graph({"op": "nat", "value": 0}),
                graph({"op": "const", "name": "Nat.succ"})]

    def test_closed_substitution_respects_shadowing(self):
        from remetheon.memory.specialization_research import instantiate_prefix, expression_at
        from remetheon.memory.theorem_schema import alpha_equal
        schema = graph({"op": "const", "name": "Nat"},
                       {"op": "var", "binder": 0},
                       {"op": "eq", "left": 1, "right": 1},
                       {"op": "forall", "binder": 0, "domain": 0, "body": 2},
                       {"op": "forall", "binder": 0, "domain": 0, "body": 3})
        expected = graph({"op": "const", "name": "Nat"},
                         {"op": "var", "binder": 7},
                         {"op": "eq", "left": 1, "right": 1},
                         {"op": "forall", "binder": 7, "domain": 0, "body": 2})
        self.assertTrue(alpha_equal(instantiate_prefix(schema, self._seeds()[:1]),
                                    expected))
        term = expression_at(self._seeds(), 3)
        self.assertEqual(term["nodes"][term["root"]]["op"], "app")
        self.assertTrue(alpha_equal(instantiate_prefix(self._schema(), [term]),
                                    self._target()))
        # A later dependent argument may itself be a closed proof term.
        witness = graph({"op": "const", "name": "Eq.refl"},
                        {"op": "const", "name": "Nat.succ"},
                        {"op": "nat", "value": 0},
                        {"op": "app", "fn": 1, "args": [2]},
                        {"op": "app", "fn": 0, "args": [3]})
        expected_eq = {"nodes": witness["nodes"] +
                       [{"op": "eq", "left": 4, "right": 4}], "root": 5}
        self.assertTrue(alpha_equal(
            instantiate_prefix(self._schema(), [term, witness]), expected_eq))
        with self.assertRaises(ValueError):
            instantiate_prefix(self._schema(), [graph({"op": "var", "binder": 9})])

    def test_rank_enumeration_has_no_fixed_depth(self):
        from remetheon.memory.specialization_research import expression_at
        # rank of app(seed 1, previous term), with two seeds.
        rank = 0
        for _ in range(11):
            diagonal = 1 + rank
            rank = 2 + diagonal * (diagonal + 1) // 2 + rank
        term = expression_at(self._seeds(), rank)
        self.assertEqual(sum(n["op"] == "app" for n in term["nodes"]), 11)

    def _lifecycle(self):
        from remetheon.memory.specialization_research import SpecializationResearch
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "specialization.sqlite"
            mem = TheoremMemory(db)
            try:
                parent = prove_quantified(mem, self._schema(), extended=True)
                self.assertEqual(parent["status"], "kernel_checked", parent)
                rid = parent["proof"]
                project = SpecializationResearch(mem, self._target(), rid,
                                                 self._seeds(), structural_only=True)
                first = project.advance(work_cap=1, check_cap=2)
                self.assertEqual(first["result"]["status"], "deferred")
                self.assertEqual(first["candidate_rank_hex"], "0")
                second = project.advance(work_cap=10000, check_cap=2)
                self.assertEqual(second["result"]["status"], "deferred", second)
                self.assertEqual(second["candidate_rank_hex"], "3")
                self.assertIsNotNone(second["pending_proof"])
                saved = project.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                project = SpecializationResearch(mem, self._target(), rid,
                                                 self._seeds(), structural_only=True)
                self.assertEqual(project.snapshot(), saved)
                result = project.advance(work_cap=10000, check_cap=20)
                self.assertEqual(result["result"]["status"], "kernel_checked", result)
                proof = result["result"]["proof"]
                item = mem.replay(proof)
                self.assertEqual(item["record"]["dependencies"], [rid])
                self.assertEqual(item["evidence"]["id"], obligation(self._target())["id"])
                mem.quarantine(rid, "withdraw source theorem")
                self.assertNotEqual(project.advance(work_cap=10000, check_cap=20)
                                    ["result"]["status"], "kernel_checked")
            finally:
                mem.close()

    def test_simulated_persistent_specialization(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_persistent_specialization(self):
        self._lifecycle()



class ScopedProofFrontierTests(unittest.TestCase):
    def test_open_substitution_avoids_capture(self):
        from remetheon.memory.scoped_discovery import substitute_open
        from remetheon.memory.theorem_schema import alpha_equal
        # Substitute free v1 with free v2 under a lambda binding v2.
        nodes = [{"op": "const", "name": "Nat"},
                 {"op": "var", "binder": 1},
                 {"op": "var", "binder": 2},
                 {"op": "eq", "left": 1, "right": 2},
                 {"op": "lambda", "binder": 2, "domain": 0, "body": 3}]
        root = substitute_open(nodes, 4, 1, 2)
        self.assertNotEqual(nodes[root]["binder"], 2)
        nodes.append({"op": "lambda", "binder": 2, "domain": 0, "body": root})
        closed = {"nodes": nodes, "root": len(nodes)-1}
        expected = graph({"op": "const", "name": "Nat"},
                         {"op": "var", "binder": 8},
                         {"op": "var", "binder": 9},
                         {"op": "eq", "left": 1, "right": 2},
                         {"op": "lambda", "binder": 9, "domain": 0, "body": 3},
                         {"op": "lambda", "binder": 8, "domain": 0, "body": 4})
        self.assertTrue(alpha_equal(closed, expected))

    def _nested_lambda(self):
        # forall P Q : Prop, (P -> Q) -> ((P -> Q and P) and True)
        return graph({"op": "prop"}, {"op": "var", "binder": 0},
                     {"op": "var", "binder": 1},
                     {"op": "arrow", "left": 1, "right": 2},
                     {"op": "and", "left": 2, "right": 1},
                     {"op": "arrow", "left": 1, "right": 4},
                     {"op": "const", "name": "True"},
                     {"op": "and", "left": 5, "right": 6},
                     {"op": "arrow", "left": 3, "right": 7},
                     {"op": "forall", "binder": 1, "domain": 0, "body": 8},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 9})

    def _dependent_application(self):
        # forall (P : Nat -> Prop) (h : forall n : Nat, P n) (m : Nat), P m
        return graph({"op": "const", "name": "Nat"}, {"op": "prop"},
                     {"op": "arrow", "left": 0, "right": 1},
                     {"op": "var", "binder": 0}, {"op": "var", "binder": 1},
                     {"op": "app", "fn": 3, "args": [4]},
                     {"op": "forall", "binder": 1, "domain": 0, "body": 5},
                     {"op": "var", "binder": 3},
                     {"op": "app", "fn": 3, "args": [7]},
                     {"op": "forall", "binder": 3, "domain": 0, "body": 8},
                     {"op": "forall", "binder": 2, "domain": 6, "body": 9},
                     {"op": "forall", "binder": 0, "domain": 2, "body": 10})

    def _existential(self):
        # forall n : Nat, exists m : Nat, m = n
        return graph({"op": "const", "name": "Nat"},
                     {"op": "var", "binder": 0}, {"op": "var", "binder": 1},
                     {"op": "eq", "left": 2, "right": 1},
                     {"op": "exists", "binder": 1, "domain": 0, "body": 3},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 4})

    def _lifecycle(self):
        from remetheon.memory.scoped_discovery import ScopedProofResearch
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "scoped.sqlite"
            goal = self._nested_lambda()
            mem = TheoremMemory(db)
            try:
                research = ScopedProofResearch(mem, goal)
                first = research.advance(work_cap=1000, check_cap=0)
                self.assertEqual(first["result"]["status"], "deferred", first)
                self.assertGreater(first["steps"], 0)
                self.assertGreater(first["frontier"], 0)
                self.assertEqual(first["usage"]["checker_calls"], 0)
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 0)
                saved = research.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                research = ScopedProofResearch(mem, goal)
                self.assertEqual(research.snapshot(), saved)
                admitted = research.advance(work_cap=100000, check_cap=1)
                self.assertEqual(admitted["result"]["status"], "deferred", admitted)
                self.assertIsNotNone(admitted["pending_proof"])
                saved = research.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                research = ScopedProofResearch(mem, goal)
                self.assertEqual(research.snapshot(), saved)
                for task in (goal, self._dependent_application(), self._existential()):
                    result = ScopedProofResearch(mem, task).advance(work_cap=100000, check_cap=20)
                    self.assertEqual(result["result"]["status"], "kernel_checked", result)
                    item = mem.replay(result["result"]["proof"])
                    self.assertEqual(item["evidence"]["id"], obligation(task)["id"])
                    self.assertEqual(item["record"]["graph"], task)
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 3)
            finally:
                mem.close()

    def test_simulated_scoped_restart_and_replay(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_scoped_restart_and_replay(self):
        self._lifecycle()

    def test_exhaustion_is_not_negative_evidence(self):
        from remetheon.memory.scoped_discovery import ScopedProofResearch
        mem = TheoremMemory(":memory:")
        try:
            goal = graph({"op": "const", "name": "False"})
            research = ScopedProofResearch(mem, goal)
            result = research.advance(work_cap=1000, check_cap=0)
            self.assertEqual(result["result"]["status"], "unresolved")
            self.assertEqual(result["frontier"], 0)
            self.assertEqual(mem.db.execute(
                "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 0)
        finally:
            mem.close()



class IndexedTheoremDiscoveryTests(unittest.TestCase):
    def _positive(self, n):
        # 0 < Nat.succ n, with a proof the scoped rules cannot invent.
        return graph({"op": "const", "name": "Nat.lt"},
                     {"op": "nat", "value": 0}, {"op": "nat", "value": n},
                     {"op": "const", "name": "Nat.succ"},
                     {"op": "app", "fn": 3, "args": [2]},
                     {"op": "app", "fn": 0, "args": [1, 4]})

    def _admit_positive(self, memory, n):
        proof = graph({"op": "const", "name": "Nat.zero_lt_succ"},
                      {"op": "nat", "value": n},
                      {"op": "app", "fn": 0, "args": [1]})
        return memory.admit(self._positive(n), {"kind": "term", "term": proof})

    def _lifecycle(self):
        from remetheon.memory.indexed_discovery import IndexedProofResearch
        from remetheon.memory.theorem_memory import _append
        nodes = []
        left = _append(nodes, self._positive(0))
        right = _append(nodes, self._positive(1))
        nodes.append({"op": "and", "left": left, "right": right})
        goal = {"nodes": nodes, "root": len(nodes)-1}
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "indexed.sqlite"
            mem = TheoremMemory(db)
            try:
                sources = [self._admit_positive(mem, n) for n in (0, 1)]
                unrelated = graph({"op": "const", "name": "True"})
                mem.admit(unrelated, {"kind": "term", "term":
                    graph({"op": "const", "name": "True.intro"})})
                research = IndexedProofResearch(mem, goal)
                first = research.advance(work_cap=100000, check_cap=0)
                self.assertEqual(first["result"]["status"], "deferred", first)
                self.assertGreater(first["steps"], 0)
                self.assertGreater(first["frontier"], 0)
                self.assertEqual(first["retrieved_sources"], 3)
                self.assertTrue(first["retrieval_exhausted"])
                self.assertEqual(first["usage"]["checker_calls"], 0)
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 3)
                saved = research.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                research = IndexedProofResearch(mem, goal)
                self.assertEqual(research.snapshot(), saved)
                admitted = research.advance(work_cap=100000, check_cap=3)
                self.assertEqual(admitted["result"]["status"], "deferred", admitted)
                self.assertIsNotNone(admitted["pending_proof"])
                saved = research.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                research = IndexedProofResearch(mem, goal)
                self.assertEqual(research.snapshot(), saved)
                verified = research.advance(work_cap=100000, check_cap=20)
                self.assertEqual(verified["result"]["status"], "kernel_checked", verified)
                proof = verified["result"]["proof"]
                item = mem.replay(proof)
                self.assertEqual(item["evidence"]["id"], obligation(goal)["id"])
                self.assertEqual(item["record"]["recipe"]["kind"], "scoped_apply")
                self.assertEqual(set(item["record"]["dependencies"]), set(sources))
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 4)
                mem.quarantine(sources[0], "withdraw source")
                with self.assertRaises(ValueError):
                    mem.replay(proof)
                self.assertNotEqual(research.advance(work_cap=100000, check_cap=20)
                                    ["result"]["status"], "kernel_checked")
            finally:
                mem.close()

    def test_simulated_indexed_theorem_research(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_indexed_theorem_research(self):
        self._lifecycle()

    def test_frozen_horizon_and_new_epoch(self):
        from remetheon.memory.indexed_discovery import IndexedProofResearch
        mem = TheoremMemory(":memory:")
        try:
            goal = self._positive(0)
            first = IndexedProofResearch(mem, goal)
            with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
                self._admit_positive(mem, 0)
                old = first.advance(work_cap=10000, check_cap=10)
                self.assertEqual(old["result"]["status"], "unresolved")
                self.assertEqual(old["retrieved_sources"], 0)
                fresh = IndexedProofResearch(mem, goal, epoch=1)
                result = fresh.advance(work_cap=10000, check_cap=10)
                self.assertEqual(result["result"]["status"], "kernel_checked", result)
                self.assertEqual(result["retrieved_sources"], 1)
        finally:
            mem.close()



class AutonomousLemmaResearchTests(unittest.TestCase):
    def _eq(self, n):
        return graph({"op": "nat", "value": n},
                     {"op": "eq", "left": 0, "right": 0})

    def _admit_eq(self, mem, n):
        term = graph({"op": "const", "name": "Eq.refl"},
                     {"op": "nat", "value": n},
                     {"op": "app", "fn": 0, "args": [1]})
        return mem.admit(self._eq(n), {"kind": "term", "term": term})

    def _lifecycle(self):
        from remetheon.memory.autonomous_lemma import AutonomousLemmaResearch
        goal = self._eq(123)
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "autonomous.sqlite"
            mem = TheoremMemory(db)
            try:
                examples = [self._admit_eq(mem, n) for n in (2, 7)]
                research = AutonomousLemmaResearch(mem, goal)
                research.advance(work_cap=10000, check_cap=0, mode="discover")
                proposal = research.advance(work_cap=10000, check_cap=0, mode="discover")
                self.assertEqual(proposal["result"]["added"], 1)
                self.assertEqual(proposal["pending"], 1)
                self.assertEqual(proposal["verified_history"], 0)
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 2)
                partial = research.advance(work_cap=10000, check_cap=1, mode="verify")
                self.assertEqual(partial["result"]["status"], "deferred", partial)
                self.assertEqual(partial["pending"], 1)
                saved = research.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                research = AutonomousLemmaResearch(mem, goal)
                self.assertEqual(research.snapshot(), saved)
                verified = research.advance(work_cap=10000, check_cap=10, mode="verify")
                self.assertEqual(verified["result"]["status"], "kernel_checked", verified)
                lemma = verified["result"]["proof"]
                self.assertEqual(verified["verified_history"], 1)
                item = mem.replay(lemma)
                self.assertEqual(item["record"]["dependencies"], [])
                self.assertEqual(item["record"]["graph"]["nodes"]
                                 [item["record"]["graph"]["root"]]["op"], "forall")
                # The generalized theorem was proved independently, not by trusting examples.
                mem.quarantine(examples[0], "withdraw example")
                self.assertEqual(mem.replay(lemma)["evidence"]["status"], "kernel_checked")
                target = research.advance(work_cap=10000, check_cap=2, mode="target")
                self.assertEqual(target["result"]["status"], "deferred", target)
                self.assertIsNotNone(target["target_proof"])
                saved = research.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                research = AutonomousLemmaResearch(mem, goal)
                self.assertEqual(research.snapshot(), saved)
                result = research.advance(work_cap=10000, check_cap=10, mode="target")
                self.assertEqual(result["result"]["status"], "kernel_checked", result)
                proof = result["result"]["proof"]
                item = mem.replay(proof)
                self.assertEqual(item["evidence"]["id"], obligation(goal)["id"])
                self.assertEqual(item["record"]["dependencies"], [lemma])
                self.assertEqual(item["record"]["recipe"]["kind"], "specialize")
                mem.quarantine(lemma, "withdraw learned theorem")
                self.assertNotEqual(research.advance(work_cap=10000, check_cap=10,
                                                    mode="target")["result"]["status"],
                                    "kernel_checked")
            finally:
                mem.close()

    def test_simulated_autonomous_generalization(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_autonomous_generalization(self):
        self._lifecycle()

    def test_conclusion_decomposition_preserves_local_premises(self):
        from remetheon.memory.autonomous_lemma import AutonomousLemmaResearch, conclusion_lemmas
        goal = graph({"op": "prop"}, {"op": "var", "binder": 0},
                     {"op": "const", "name": "True"},
                     {"op": "and", "left": 1, "right": 2},
                     {"op": "arrow", "left": 1, "right": 3},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 4})
        lemmas = list(conclusion_lemmas(goal))
        self.assertEqual(len(lemmas), 2)
        for lemma in lemmas:
            nodes = lemma["nodes"]
            outer = nodes[lemma["root"]]
            self.assertEqual(outer["op"], "forall")
            conditional = nodes[outer["body"]]
            self.assertEqual(conditional["op"], "arrow")
            self.assertEqual(nodes[conditional["left"]]["binder"], outer["binder"])
            obligation(lemma)
        mem = TheoremMemory(":memory:")
        try:
            research = AutonomousLemmaResearch(mem, goal)
            report = research.advance(work_cap=10000, check_cap=0, mode="discover")
            self.assertEqual(report["pending"], 2)
            self.assertEqual(report["verified_history"], 0)
            self.assertEqual(mem.db.execute(
                "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 0)
            with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
                for _ in range(2):
                    verified = research.advance(work_cap=10000, check_cap=10, mode="verify")
                    self.assertEqual(verified["result"]["status"], "kernel_checked", verified)
                self.assertEqual(research.snapshot()["verified_history"], 2)
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 2)
        finally:
            mem.close()

    def test_nonnumeric_disagreement_not_generalized(self):
        from remetheon.memory.autonomous_lemma import numeric_conjecture
        self.assertIsNone(numeric_conjecture(
            graph({"op": "const", "name": "True"}),
            graph({"op": "const", "name": "False"})))



class SymbolicAbstractionTests(unittest.TestCase):
    def _example(self, n, boolean):
        return graph({"op": "nat", "value": n},
                     {"op": "const", "name": "Bool." + boolean},
                     {"op": "eq", "left": 0, "right": 0},
                     {"op": "eq", "left": 1, "right": 1},
                     {"op": "and", "left": 2, "right": 3})

    def _operation(self):
        return graph({"op": "const", "name": "Nat.add"},
                     {"op": "nat", "value": 2}, {"op": "nat", "value": 7},
                     {"op": "app", "fn": 0, "args": [1, 2]},
                     {"op": "eq", "left": 3, "right": 3})

    def test_heterogeneous_abstraction_and_compound_holes(self):
        from remetheon.memory.symbolic_abstraction import symbolic_conjecture
        from remetheon.memory.theorem_schema import match_schema
        a, b = self._example(2, "true"), self._example(7, "false")
        proposal = symbolic_conjecture(a, b)
        self.assertIsNotNone(proposal)
        nodes, root = proposal["nodes"], proposal["root"]
        domains = set()
        while nodes[root]["op"] == "forall":
            domains.add(nodes[nodes[root]["domain"]]["name"])
            root = nodes[root]["body"]
        self.assertEqual(domains, {"Nat", "Bool"})
        self.assertIsNotNone(match_schema(proposal, self._example(123, "false")))
        compound = symbolic_conjecture(
            graph({"op": "nat", "value": 5}, {"op": "eq", "left": 0, "right": 0}),
            self._operation())
        self.assertIsNotNone(compound)
        self.assertIsNone(symbolic_conjecture(
            graph({"op": "const", "name": "True"}),
            graph({"op": "const", "name": "False"})))
        self.assertIsNone(symbolic_conjecture(
            graph({"op": "nat", "value": 5}, {"op": "eq", "left": 0, "right": 0}),
            graph({"op": "const", "name": "Bool.true"}, {"op": "eq", "left": 0, "right": 0})))

    def _lifecycle(self):
        from remetheon.memory.autonomous_lemma import AutonomousLemmaResearch
        from remetheon.memory.symbolic_abstraction import symbolic_conjecture, operation_invariants
        from remetheon.memory.scoped_discovery import ScopedProofResearch
        goal = self._operation()
        expected = list(operation_invariants(goal))
        self.assertEqual(len(expected), 2)
        self.assertEqual({origin["argument"] for _, origin in expected}, {0, 1})
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "symbolic.sqlite"
            mem = TheoremMemory(db)
            try:
                legacy = AutonomousLemmaResearch(mem, goal)
                project = AutonomousLemmaResearch(mem, goal, abstraction="symbolic")
                self.assertNotEqual(legacy.project, project.project)
                report = project.advance(work_cap=10000, check_cap=0, mode="discover")
                self.assertEqual(report["pending"], 2)
                self.assertEqual(report["verified_history"], 0)
                self.assertEqual(mem.db.execute(
                    "SELECT COUNT(*) FROM theorem_record").fetchone()[0], 0)
                saved = project.snapshot()
            finally:
                mem.close()
            mem = TheoremMemory(db)
            try:
                project = AutonomousLemmaResearch(mem, goal, abstraction="symbolic")
                self.assertEqual(project.snapshot(), saved)
                proved = set()
                for _ in range(2):
                    report = project.advance(work_cap=100000, check_cap=10, mode="verify")
                    self.assertEqual(report["result"]["status"], "kernel_checked", report)
                    item = mem.replay(report["result"]["proof"])
                    self.assertEqual(item["record"]["dependencies"], [])
                    self.assertTrue(any(n == {"op": "const", "name": "congrArg"}
                                        for n in item["term"]["nodes"]))
                    proved.add(item["evidence"]["id"])
                self.assertEqual(proved, {obligation(g)["id"] for g, _ in expected})
                self.assertEqual(project.snapshot()["verified_history"], 2)
                # Independent heterogeneous generalization, not an assumed schema.
                candidate = symbolic_conjecture(self._example(2, "true"),
                                                self._example(7, "false"))
                report = ScopedProofResearch(mem, candidate).advance(
                    work_cap=100000, check_cap=10)
                self.assertEqual(report["result"]["status"], "kernel_checked", report)
                self.assertEqual(mem.replay(report["result"]["proof"])
                                 ["evidence"]["id"], obligation(candidate)["id"])
            finally:
                mem.close()

    def test_simulated_symbolic_invariants(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_symbolic_invariants(self):
        self._lifecycle()


if __name__ == "__main__":
    unittest.main()
