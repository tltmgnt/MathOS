"""Adversarial theorem-memory controls; mocked replay is NOT a theorem proof."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mathos.memory import general_theorem as gt, mathlib_adapter as ml, theorem_memory as tm
from mathos.memory.universal_ir import obligation
from mathos.research.lean_first import _parse_axioms


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes) - 1}


T = graph({"op": "const", "name": "True"})
F = graph({"op": "const", "name": "False"})
T_TERM = graph({"op": "const", "name": "True.intro"})
ARROW = graph({"op": "const", "name": "True"}, {"op": "arrow", "left": 0, "right": 0})
IDENTITY = graph({"op": "const", "name": "True"}, {"op": "var", "binder": 0},
                 {"op": "lambda", "binder": 0, "domain": 0, "body": 1})
RECIPE = {"kind": "term", "term": T_TERM}


def simulated(g, **kwargs):
    return {**obligation(g), "status": "kernel_checked"}


def chain(mem):
    with patch.object(gt, "check", side_effect=simulated):
        a = mem.admit(T, RECIPE)
        f = mem.admit(ARROW, {"kind": "term", "term": IDENTITY})
        b = mem.compose(T, f, [a])
        c = mem.compose(T, f, [b])
    return a, f, b, c


def counts(mem):
    return tuple(mem.db.execute("SELECT count(*) FROM " + t).fetchone()[0]
                 for t in ("theorem_record", "theorem_feature", "theorem_dependency"))


class MemoryAssurance(unittest.TestCase):
    def setUp(self):
        self.mem = tm.TheoremMemory(":memory:")
        self.addCleanup(self.mem.close)

    def test_stale_dependency_and_atomic_rollback(self):
        a, f, b, c = chain(self.mem)
        before = counts(self.mem)
        for status in ("unavailable", "deferred", "rejected"):
            def reject_leaf(g, **kwargs):
                if kwargs.get("proof_term") == T_TERM:
                    return {**obligation(g), "status": status}
                return simulated(g, **kwargs)
            with patch.object(gt, "check", side_effect=reject_leaf):
                with self.assertRaises(tm.ReplayFailure):
                    self.mem.replay(c)
                self.assertIsNone(self.mem.reuse_exact(T))
                with self.assertRaises(tm.ReplayFailure):
                    self.mem.compose(T, f, [c])
            self.assertEqual(counts(self.mem), before)
            self.assertFalse(self.mem.db.in_transaction)

    def test_dependency_edges_are_not_authority(self):
        a, f, b, c = chain(self.mem)
        with self.mem.db:
            self.mem.db.execute("DELETE FROM theorem_dependency WHERE child=?", (a,))
        self.assertEqual(list(self.mem.dependents(a)), [])
        self.mem.quarantine(a, "withdrawn evidence")
        with patch.object(gt, "check", side_effect=simulated):
            with self.assertRaisesRegex(ValueError, "quarantined"):
                self.mem.replay(c)

    def test_missing_and_corrupt_dependencies(self):
        a, f, b, c = chain(self.mem)
        raw = self.mem.db.execute("SELECT body FROM theorem_record WHERE id=?", (b,)).fetchone()[0]
        body = json.loads(raw)
        body["dependencies"] = [f]
        with self.mem.db:
            self.mem.db.execute("UPDATE theorem_record SET body=? WHERE id=?", (json.dumps(body), b))
        with patch.object(gt, "check", side_effect=simulated):
            with self.assertRaisesRegex(ValueError, "corrupt"):
                self.mem.replay(c)
            with self.assertRaisesRegex(ValueError, "missing"):
                self.mem.compose(T, f, ["0" * 64])
        self.assertFalse(self.mem.db.in_transaction)

    def test_substituted_goal_and_profile_rejected(self):
        claim = obligation(T)
        for report in ({**obligation(F), "status": "kernel_checked"},
                       {**claim, "goal": "False", "status": "kernel_checked"},
                       {**claim, "profile": ml.PROFILE, "status": "kernel_checked"}):
            with patch.object(gt, "check", return_value=report):
                with self.assertRaises(tm.ReplayFailure):
                    self.mem.admit(T, RECIPE)
        self.assertEqual(counts(self.mem), (0, 0, 0))
        self.mem.mathlib_root = "mock-only"
        with patch.object(gt, "check", side_effect=simulated), patch.object(
                ml, "check", side_effect=lambda g, **kw: {**ml.contract(g), "status": "kernel_checked"}):
            a = self.mem.admit(T, RECIPE)
            f = self.mem.admit(ARROW, {"kind": "term", "term": IDENTITY}, profile=ml.PROFILE)
            before = counts(self.mem)
            with self.assertRaisesRegex(ValueError, "cross-profile"):
                self.mem.compose(T, f, [a], profile=ml.PROFILE)
            self.assertEqual(counts(self.mem), before)

    def test_axiom_report_negative_controls(self):
        name = gt.THEOREM
        for output in ("", "'other' does not depend on any axioms",
                       f"'{name}' depends on axioms: [sorryAx]",
                       f"'{name}' depends on axioms: [custom]",
                       f"'{name}' depends on axioms: [propext, propext]",
                       f"'{name}' does not depend on any axioms\n'{name}' depends on axioms: [sorryAx]"):
            with self.assertRaises(RuntimeError):
                _parse_axioms(output, name)
        self.assertEqual(_parse_axioms(f"'{name}' depends on axioms: [Quot.sound, propext]", name),
                         ["Quot.sound", "propext"])

    @unittest.skipUnless(os.environ.get("MATHOS_TEST_LEAN") == "1", "requires real pinned Lean")
    def test_real_kernel_false_and_wrong_composition(self):
        self.assertEqual(gt.check(F, strategy="decide")["status"], "rejected")
        a = self.mem.admit(T, RECIPE)
        f = self.mem.admit(ARROW, {"kind": "term", "term": IDENTITY})
        before = counts(self.mem)
        with self.assertRaises(tm.ReplayFailure):
            self.mem.compose(F, f, [a])
        self.assertEqual(counts(self.mem), before)


if __name__ == "__main__":
    unittest.main()
