import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.recursive_optimization import (
    RecursiveOptimizer, select_library, propose_repairs, MAX_HISTORY,
)
from remetheon.memory.xor_transfer import PROVED


def fixture(k):
    source = problem("source", [eq("abc", 1), eq("c", 0)], eq("ab", 1))
    lid = k.prove_xor(source)["lemma_id"]
    target = problem("target", [eq("a", 1), eq("bc", 0), eq("c", 0)], eq("ab", 1))
    return lid, target


class Optimization(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)
        self.lid, self.target = fixture(self.k)
        self.assertIsNotNone(self.lid)

    def test_structural_dedup_keeps_exact_names(self):
        other = problem("renamed", [eq("xyz", 1), eq("z", 0)], eq("xy", 1))
        oid = self.k.prove_xor(other)["lemma_id"]
        report = select_library(self.k, self.target)
        self.assertEqual(report["exact_ids"][0], self.lid)
        self.assertEqual(set(report["exact_ids"]), {self.lid, oid})
        self.assertEqual(len(report["renamed_ids"]), 1)
        self.assertEqual(len(report["renamed_duplicates"]), 1)
        self.assertEqual(report["canonicalization_unavailable"], 0)

    def test_learning_reorders_gap_route(self):
        engine = RecursiveOptimizer(self.k)
        before = self.k.memory.export()
        first = engine.prove(self.target)
        second = engine.prove(self.target)
        self.assertEqual(first["mode"], "gap-plan")
        self.assertEqual(second["mode"], "gap-plan")
        self.assertEqual(len(first["route_attempts"]), 3)
        self.assertEqual(len(second["route_attempts"]), 1)
        self.assertEqual(second["route_order"][0], "gap-plan")
        self.assertTrue(_check_result(self.target, second))
        self.assertEqual(before, self.k.memory.export())

    def test_persistent_feedback_after_restart(self):
        with TemporaryDirectory() as d:
            path = str(Path(d) / "memory.db")
            k = Knowledge(path)
            try:
                _, target = fixture(k)
                r = RecursiveOptimizer(k, persistent_feedback=True).prove(target)
                self.assertEqual(r["mode"], "gap-plan")
            finally:
                k.close()
            k = Knowledge(path)
            try:
                r = RecursiveOptimizer(k, persistent_feedback=True).prove(target)
                self.assertEqual(r["route_order"][0], "gap-plan")
                self.assertEqual(len(r["route_attempts"]), 1)
                self.assertTrue(_check_result(target, r))
            finally:
                k.close()

    def test_feedback_decay_and_context_isolation(self):
        engine = RecursiveOptimizer(self.k)
        c = engine.context(self.target)
        engine._history[c, "gap-plan"] = (MAX_HISTORY, MAX_HISTORY)
        engine._record(c, "gap-plan", False)
        self.assertEqual(engine.history(c)["gap-plan"], (513, 512))
        self.assertEqual(engine.history("1:1:1")["gap-plan"], (0, 0))

    def test_repair_proposals_do_not_unquarantine(self):
        saved = RecursiveOptimizer(self.k).prove(self.target, persist=True)["lemma_id"]
        self.assertIsNotNone(saved)
        quarantine(self.k, self.lid)
        self.assertIsNone(self.k.lookup(saved))
        before = self.k.memory.export()
        report = propose_repairs(self.k)
        self.assertEqual(report["blocked_in_scan"], 2)
        self.assertEqual({r["id"] for r in report["proposals"]}, {self.lid, saved})
        for r in report["proposals"]:
            self.assertEqual(r["status"], "reconstructed_for_review")
            self.assertTrue(self.k.registry.verify(r["statement"], r["certificate"]))
            self.assertFalse(r["reinstated"])
            self.assertIsNone(self.k.lookup(r["id"]))
        self.assertEqual(before, self.k.memory.export())
        self.assertIn(self.lid, select_library(self.k, self.target)["unavailable_ids"])

    def test_negative_controls_and_limits(self):
        engine = RecursiveOptimizer(self.k)
        for p in (problem("missing", self.target["axioms"][::2], eq("ab", 1)),
                  problem("opposite", self.target["axioms"], eq("ab", 0)),
                  problem("conflict", self.target["axioms"] + [eq("a", 0)], eq("ab", 1))):
            r = engine.prove(p)
            self.assertEqual(r["status"], oracle(p))
            self.assertNotEqual(r["status"], PROVED)
            self.assertTrue(_check_result(p, r))
            self.assertEqual(r["search_calls"], 1)
        with self.assertRaises(ValueError):
            select_library(self.k, self.target, scan_limit=129)
        with self.assertRaises(ValueError):
            propose_repairs(self.k, limit=0)


if __name__ == "__main__":
    unittest.main()
