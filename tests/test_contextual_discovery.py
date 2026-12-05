import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


TRUE = graph({"op": "const", "name": "True"})
FALSE = graph({"op": "const", "name": "False"})
BOTH = graph({"op": "const", "name": "True"}, {"op": "const", "name": "False"},
             {"op": "and", "left": 0, "right": 1})
TT = graph({"op": "const", "name": "True"}, {"op": "and", "left": 0, "right": 0})
EITHER = graph({"op": "const", "name": "False"}, {"op": "const", "name": "True"},
               {"op": "or", "left": 0, "right": 1})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ContextualDiscoveryTests(unittest.TestCase):
    def test_scope_identity_no_assumption_leakage_and_budget(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                ctx = ContextualDiscovery(mem, [BOTH], FALSE)
                report = ctx.prove_local()
                self.assertEqual(report["status"], "kernel_checked")
                self.assertEqual(report["scope"], "conditional")
                self.assertNotEqual(ctx.goal_id, ctx.target_id)
                self.assertEqual(list(mem.exact_candidates(FALSE)), [])
                self.assertEqual(list(mem.exact_candidates(BOTH)), [])
                self.assertEqual(ctx.agenda().step()["proof"], report["proof"])
                self.assertEqual(ContextualDiscovery(mem, [], FALSE).prove_local()["status"], "unresolved")
                self.assertEqual(ctx.prove_local(limits=Limits(max_work=1))["status"], "deferred")
                self.assertNotEqual(ContextualDiscovery(mem, [TRUE, FALSE], TRUE).goal_id,
                                    ContextualDiscovery(mem, [FALSE, TRUE], TRUE).goal_id)
                with self.assertRaises(ValueError):
                    ctx.discharge(report["proof"], [])
            finally:
                mem.close()

    def test_deferred_backend_never_admits(self):
        with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
            mem = TheoremMemory(":memory:")
            try:
                ctx = ContextualDiscovery(mem, [FALSE], FALSE)
                self.assertEqual(ctx.prove_local()["status"], "deferred")
                self.assertEqual(list(mem.exact_candidates(ctx.conditional_graph)), [])
            finally:
                mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_projection_and_context_isolation(self):
        mem = TheoremMemory(":memory:")
        try:
            for hypotheses, target in [([BOTH], FALSE), ([FALSE, TRUE], EITHER),
                                       ([FALSE, TRUE], BOTH), ([TRUE], TT)]:
                ctx = ContextualDiscovery(mem, hypotheses, target)
                report = ctx.prove_local()
                self.assertEqual(report["status"], "kernel_checked", report)
                self.assertEqual(mem.replay(report["proof"])["evidence"]["id"], ctx.goal_id)
                self.assertEqual(list(mem.exact_candidates(target)), [])
            self.assertEqual(list(mem.exact_candidates(FALSE)), [])
            self.assertEqual(ContextualDiscovery(mem, [TRUE], FALSE).prove_local()["status"], "unresolved")
        finally:
            mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_full_discharge_restart_and_quarantine(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "context.sqlite"
            mem = TheoremMemory(path)
            ctx = ContextualDiscovery(mem, [TRUE], TT)
            conditional = ctx.prove_local()["proof"]
            proof = mem.admit(TRUE, {"kind": "term", "term": graph({"op": "const", "name": "True.intro"})})
            wrong = ContextualDiscovery(mem, [FALSE], FALSE).prove_local()["proof"]
            with self.assertRaises(ValueError):
                ctx.discharge(conditional, [wrong])
            self.assertEqual(list(mem.exact_candidates(TT)), [])
            result = ctx.discharge(conditional, [proof])
            self.assertEqual(set(mem.replay(result)["record"]["dependencies"]), {conditional, proof})
            mem.close()
            mem = TheoremMemory(path)
            try:
                self.assertEqual(mem.replay(result)["evidence"]["id"], obligation(TT)["id"])
                mem.quarantine(proof, "test withdrawal")
                with self.assertRaises(ValueError):
                    mem.replay(result)
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
