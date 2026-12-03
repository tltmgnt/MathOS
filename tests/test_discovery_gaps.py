import os
import unittest
from unittest.mock import patch

from remetheon.memory.proof_discovery import ProofDiscovery
from remetheon.memory.theorem_memory import TheoremMemory, _digest, _json
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


TRUE = graph({"op": "const", "name": "True"})
FALSE = graph({"op": "const", "name": "False"})
AND = graph({"op": "const", "name": "True"}, {"op": "and", "left": 0, "right": 0})
CYCLE = graph({"op": "const", "name": "False"}, {"op": "arrow", "left": 0, "right": 0})
CYCLE_TERM = graph({"op": "const", "name": "False"}, {"op": "var", "binder": 0},
                   {"op": "lambda", "binder": 0, "domain": 0, "body": 1})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


def rows(mem):
    return tuple(mem.db.iterdump())


class DiscoveryGapTests(unittest.TestCase):
    def test_read_only_planning_is_not_proof(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._logical_lifecycle()

    def _logical_lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            plan = ProofDiscovery(mem, AND)
            self.assertEqual(plan.step()["status"], "expanded")
            before = rows(mem)
            report = plan.gap_snapshot()
            self.assertEqual(rows(mem), before)
            self.assertEqual(report["planning"]["minimal_completion_sets"], [[obligation(TRUE)["id"]]])
            self.assertEqual(report["root_proof_status"], "no_pointer")
            self.assertEqual(plan.step()["status"], "proved_goal")
            report = plan.gap_snapshot()
            self.assertEqual(report["planning"]["minimal_completion_sets"], [[]])
            self.assertEqual(report["root_proof_status"], "no_pointer")
            self.assertEqual(report["planning"]["mathematical_certification"], "NOT_CERTIFIED")
            self.assertEqual(plan.step()["status"], "proved_goal")
            report = plan.gap_snapshot()
            self.assertEqual(report["root_proof_status"], "kernel_checked")
            with self.assertRaises(ResourceLimitError):
                plan.gap_snapshot(max_replays=1)
            self.assertFalse(mem.db.in_transaction)
            mem.quarantine(mem.reuse_exact(TRUE)["id"], "withdraw premise")
            report = plan.gap_snapshot()
            self.assertEqual(report["root_proof_status"], "unusable_pointer")
            self.assertEqual(report["verified_goals"], {})
            self.assertEqual(report["planning"]["minimal_completion_sets"], [[obligation(TRUE)["id"]]])
        finally:
            mem.close()

    def test_cycle_rejected_and_quarantined_routes(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._cycle_lifecycle()

    def _cycle_lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            rid = mem.admit(CYCLE, {"kind": "term", "term": CYCLE_TERM})
            plan = ProofDiscovery(mem, FALSE)
            self.assertEqual(plan.step()["status"], "expanded")
            report = plan.gap_snapshot()
            self.assertEqual(report["planning"]["status"], "NO_GROUNDED_ROUTE")
            self.assertEqual(report["planning"]["minimal_blocking_sets"], [[]])
            with mem.db:
                mem.db.execute("UPDATE discovery_route SET state='rejected' WHERE project=?",
                               (plan.project,))
            report = plan.gap_snapshot()
            self.assertIn("rejected", report["excluded_routes"].values())
            self.assertEqual(report["planning"]["minimal_completion_sets"], [[plan.root]])
            with mem.db:
                mem.db.execute("UPDATE discovery_route SET state='pending' WHERE project=?",
                               (plan.project,))
            mem.quarantine(rid, "withdraw route")
            report = plan.gap_snapshot()
            self.assertIn("function_replay_unusable", report["excluded_routes"].values())
            self.assertEqual(report["planning"]["minimal_completion_sets"], [[plan.root]])
        finally:
            mem.close()

    def test_rehashed_wrong_route_and_wrong_goal_pointer(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                plan = ProofDiscovery(mem, AND)
                plan.step()
                proof = mem.admit(TRUE, {"kind": "term", "term": graph({"op": "const", "name": "True.intro"})})
                with mem.db:
                    mem.db.execute("UPDATE discovery_goal SET proof=? WHERE project=? AND id=?",
                                   (proof, plan.project, plan.root))
                report = plan.gap_snapshot()
                self.assertEqual(report["root_proof_status"], "unusable_pointer")
                self.assertNotIn(plan.root, report["verified_goals"])
                with self.assertRaises(ResourceLimitError):
                    plan.gap_snapshot(limits=Limits(max_nodes=1))
                recipe = {"kind": "or_left", "goals": [obligation(TRUE)["id"]], "function": None}
                bad = _digest({"goal": plan.root, "recipe": recipe})
                with mem.db:
                    mem.db.execute("INSERT INTO discovery_route(project,id,goal,recipe) VALUES (?,?,?,?)",
                                   (plan.project, bad, plan.root, _json(recipe)))
                with self.assertRaisesRegex(ValueError, "logical route"):
                    plan.gap_snapshot()
                self.assertFalse(mem.db.in_transaction)
            finally:
                mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_logical_lifecycle(self):
        self._logical_lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_cycle_lifecycle(self):
        self._cycle_lifecycle()


if __name__ == "__main__":
    unittest.main()
