import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure, MATHLIB_PROFILE
from remetheon.memory.universal_ir import obligation


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes) - 1}


TRUE = graph({"op": "const", "name": "True"})
TRUE_TERM = graph({"op": "const", "name": "True.intro"})
TRUE_ARROW = graph({"op": "const", "name": "True"},
                   {"op": "arrow", "left": 0, "right": 0})
TRUE_ID = graph({"op": "const", "name": "True"}, {"op": "var", "binder": 0},
                {"op": "lambda", "binder": 0, "domain": 0, "body": 1})
FALSE = graph({"op": "const", "name": "False"})


def simulated_check(goal, **kwargs):
    # Storage-only unit tests use a simulated backend; kernel tests below
    # exercise the real pinned verifier and incorrect proof rejection.
    return {**obligation(goal), "status": "kernel_checked"}


class MemoryTests(unittest.TestCase):
    def test_indexes_restart_and_no_fixed_scan_cap(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "theorems.sqlite"
            with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
                mem = TheoremMemory(path)
                ids = []
                for n in range(96):
                    goal = graph({"op": "nat", "value": n},
                                 {"op": "eq", "left": 0, "right": 0})
                    ids.append(mem.admit(goal, {"kind": "strategy", "strategy": "reflexivity"}))
                self.assertEqual(len(set(ids)), 96)
                mem.close()
                mem = TheoremMemory(path)
                self.assertEqual(list(mem.exact_candidates(goal)), [ids[-1]])
                self.assertEqual(mem.reuse_exact(goal)["id"], ids[-1])
                self.assertEqual(len(list(mem.candidates(goal))), 96)
                self.assertEqual(mem.admit(goal, {"kind": "strategy", "strategy": "reflexivity"}), ids[-1])
                mem.close()

    def test_dependency_index_and_quarantine(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            a = mem.admit(TRUE, {"kind": "term", "term": TRUE_TERM})
            f = mem.admit(TRUE_ARROW, {"kind": "term", "term": TRUE_ID})
            b = mem.compose(TRUE, f, [a])
            c = mem.compose(TRUE, f, [b])
            self.assertEqual(list(mem.dependents(a)), [b])
            self.assertIn(c, list(mem.dependents(b)))
            self.assertEqual(mem.replay(c)["evidence"]["id"], obligation(TRUE)["id"])
            mem.quarantine(a, "review withdrawn")
            for rid in (a, b, c):
                with self.assertRaises(ValueError):
                    mem.replay(rid)
            self.assertIsNone(mem.reuse_exact(TRUE))
            self.assertEqual(mem.replay(f)["id"], f)
            with self.assertRaises(ValueError):
                mem.admit(TRUE, {"kind": "term", "term": TRUE_TERM})
            mem.close()

    def test_tampering_and_failed_admission(self):
        mem = TheoremMemory(":memory:")
        with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
            with self.assertRaises(ReplayFailure):
                mem.admit(TRUE, {"kind": "term", "term": TRUE_TERM})
        with patch("remetheon.memory.general_theorem.check", return_value={
                **obligation(FALSE), "status": "kernel_checked"}):
            with self.assertRaises(ReplayFailure):
                mem.admit(TRUE, {"kind": "term", "term": TRUE_TERM})
        self.assertEqual(list(mem.exact_candidates(TRUE)), [])
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            rid = mem.admit(TRUE, {"kind": "term", "term": TRUE_TERM})
            raw = mem.db.execute("SELECT body FROM theorem_record WHERE id=?", (rid,)).fetchone()[0]
            body = json.loads(raw)
            body["graph"] = FALSE
            with mem.db:
                mem.db.execute("UPDATE theorem_record SET body=? WHERE id=?", (json.dumps(body), rid))
            with self.assertRaises(ValueError):
                mem.replay(rid)
            self.assertIsNone(mem.reuse_exact(TRUE))
        mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_composition(self):
        mem = TheoremMemory(":memory:")
        a = mem.admit(TRUE, {"kind": "term", "term": TRUE_TERM})
        f = mem.admit(TRUE_ARROW, {"kind": "term", "term": TRUE_ID})
        b = mem.compose(TRUE, f, [a])
        c = mem.compose(TRUE, f, [b])
        self.assertEqual(mem.replay(c)["evidence"]["status"], "kernel_checked")
        with self.assertRaises(ReplayFailure):
            mem.compose(FALSE, f, [a])
        with self.assertRaises(ReplayFailure):
            mem.compose(TRUE, a, [a])
        t = mem.admit(TRUE_ARROW, {"kind": "strategy", "strategy": "assumption"})
        self.assertEqual(mem.replay(t)["evidence"]["status"], "kernel_checked")
        with self.assertRaises(ValueError):
            mem.compose(TRUE, t, [a])
        mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"), "requires pinned Mathlib")
    def test_actual_mathlib_memory(self):
        real = graph({"op": "const", "name": "Real"}, {"op": "var", "binder": 0},
                     {"op": "eq", "left": 1, "right": 1},
                     {"op": "forall", "binder": 0, "domain": 0, "body": 2})
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "mathlib.sqlite"
            mem = TheoremMemory(path, mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
            rid = mem.admit(real, {"kind": "strategy", "strategy": "intro_reflexivity"},
                            profile=MATHLIB_PROFILE)
            mem.close()
            mem = TheoremMemory(path, mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
            self.assertEqual(mem.reuse_exact(real, profile=MATHLIB_PROFILE)["id"], rid)
            mem.close()
            mem = TheoremMemory(path)
            with self.assertRaises(ReplayFailure) as exc:
                mem.replay(rid)
            self.assertEqual(exc.exception.report["status"], "unavailable")
            mem.close()


if __name__ == "__main__":
    unittest.main()
