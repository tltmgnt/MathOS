"""Scoped assumption-support diagnostics, not theorem admission."""
import os
import unittest
from unittest.mock import patch

from remetheon.memory.context_gap_analysis import context_gaps
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


FALSE = graph({"op": "const", "name": "False"})
TRUE = graph({"op": "const", "name": "True"})
EQ = graph({"op": "nat", "value": 0}, {"op": "eq", "left": 0, "right": 0})
RULE = graph({"op": "const", "name": "False"}, {"op": "nat", "value": 0},
             {"op": "eq", "left": 1, "right": 1},
             {"op": "arrow", "left": 0, "right": 2})
TERM = graph({"op": "const", "name": "False"}, {"op": "const", "name": "Eq.refl"},
             {"op": "nat", "value": 0}, {"op": "app", "fn": 1, "args": [2]},
             {"op": "lambda", "binder": 0, "domain": 0, "body": 3})
CYCLE = graph({"op": "const", "name": "False"}, {"op": "arrow", "left": 0, "right": 0})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ContextGapTests(unittest.TestCase):
    def test_local_supports_and_independent_alternatives(self):
        mem = TheoremMemory(":memory:")
        try:
            before = list(mem.db.iterdump())
            report = context_gaps(mem, [FALSE, RULE, FALSE], EQ)
            self.assertEqual(report["mathematical_certification"], "NOT_CERTIFIED")
            self.assertEqual(report["model_status"], "MODEL_CLOSED_WITH_CONTEXT")
            self.assertEqual(report["remaining_independent_sets"], [[]])
            self.assertEqual(len(report["minimal_context_supports"]), 1)
            support = report["minimal_context_supports"][0]
            self.assertEqual(len(support), 2)
            self.assertEqual(sorted(report["local_hypotheses"][k]["indices"] for k in support),
                             [[0, 2], [1]])
            self.assertIn(1, [len(s) for s in report["mixed_completion_sets"]])
            self.assertEqual(list(mem.db.iterdump()), before)
            self.assertEqual(list(mem.exact_candidates(FALSE)), [])
            self.assertEqual(list(mem.exact_candidates(EQ)), [])
        finally:
            mem.close()

    def test_ungrounded_cycle_and_budget(self):
        mem = TheoremMemory(":memory:")
        try:
            report = context_gaps(mem, [CYCLE], FALSE)
            self.assertEqual(report["minimal_context_supports"], [])
            self.assertEqual(report["model_status"], "MODEL_ADDITIONAL_PROOFS")
            self.assertEqual(len(report["remaining_independent_sets"]), 1)
            self.assertEqual(len(report["remaining_independent_sets"][0]), 1)
            self.assertEqual(context_gaps(mem, [], TRUE)["mixed_completion_sets"], [[]])
            before = list(mem.db.iterdump())
            with self.assertRaises(ResourceLimitError):
                context_gaps(mem, [CYCLE], FALSE, limits=Limits(max_work=1))
            self.assertEqual(list(mem.db.iterdump()), before)
            self.assertFalse(mem.db.in_transaction)
        finally:
            mem.close()

    def _record_lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            rid = mem.admit(RULE, {"kind": "term", "term": TERM})
            before = list(mem.db.iterdump())
            report = context_gaps(mem, [FALSE], EQ, records=[rid, rid])
            self.assertEqual(report["replay_calls"], 1)
            self.assertEqual(report["minimal_context_supports"],
                             [list(report["local_hypotheses"])])
            self.assertIn([rid], report["verified_records"].values())
            self.assertEqual(report["remaining_independent_sets"], [[]])
            self.assertEqual(list(mem.db.iterdump()), before)
            self.assertEqual(list(mem.exact_candidates(EQ)), [])
            self.assertEqual(list(mem.exact_candidates(FALSE)), [])
            mem.quarantine(rid, "withdraw conditional rule")
            report = context_gaps(mem, [FALSE], EQ, records=[rid])
            self.assertEqual(report["minimal_context_supports"], [])
            self.assertEqual(report["verified_records"], {})
            self.assertIn(rid, report["unusable_records"])
            self.assertEqual(report["model_status"], "MODEL_ADDITIONAL_PROOFS")
        finally:
            mem.close()

    def test_record_lifecycle_simulated_backend(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._record_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_record_lifecycle_actual_kernel(self):
        self._record_lifecycle()


if __name__ == "__main__":
    unittest.main()
