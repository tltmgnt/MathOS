import os
import unittest
from unittest.mock import patch

from remetheon.memory.adaptive_research import AdaptiveResearch, RECURSIVE, RECURSIVE_OMEGA
from remetheon.memory.omega_scheduling import choose
from remetheon.memory.proof_discovery import ProofDiscovery
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


TRUE = graph({"op": "const", "name": "True"})
TARGET = graph({"op": "const", "name": "True"}, {"op": "and", "left": 0, "right": 0})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


def fixture(progress=1):
    return {"root": "root", "planning": {"minimal_completion_sets":
            [["a", "b"], ["b", "c"], ["d", "e", "f"]]},
            "scheduling": {"progress": progress,
                           "pending_expansions": [{"goal": g, "order": i}
                                                  for i, g in enumerate("abcdef")],
                           "ready_routes": [],
                           "retained_routes": [{"goal": "root", "recipe": {"goals": list("abcdef")}}]}}


class OmegaSchedulingTests(unittest.TestCase):
    def test_shortest_incidence_and_oldest_turn(self):
        self.assertEqual(choose(fixture())["goal"], "b")
        self.assertEqual(choose(fixture(2))["goal"], "a")
        report = fixture()
        report["scheduling"]["ready_routes"] = [
            {"goal": "root", "goal_order": 1, "order": 99,
             "route": "r", "recipe": {"goals": ["a"]}}]
        self.assertEqual(choose(report)["route"], "r")
        self.assertEqual(choose(report)["policy_turn"], "topology")

    def test_no_actions(self):
        report = fixture()
        report["scheduling"]["pending_expansions"] = []
        self.assertIsNone(choose(report))

    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            plan = ProofDiscovery(mem, TARGET)
            before = tuple(mem.db.iterdump())
            self.assertEqual(plan.step_omega(limits=Limits(max_work=1))["status"], "deferred")
            self.assertEqual(tuple(mem.db.iterdump()), before)
            self.assertEqual(plan.step_omega()["status"], "expanded")
            self.assertEqual(plan.step_omega()["status"], "proved_goal")
            snap = plan.gap_snapshot()
            self.assertEqual(snap["root_proof_status"], "no_pointer")
            self.assertEqual(snap["planning"]["minimal_completion_sets"], [[]])
            self.assertEqual(plan.step_omega()["status"], "proved_goal")
            final = plan.step_omega()
            self.assertEqual(final["status"], "proved")
            self.assertEqual(mem.replay(final["proof"])["evidence"]["id"], obligation(TARGET)["id"])
            mem.quarantine(mem.reuse_exact(TRUE)["id"], "test withdrawal")
            self.assertEqual(plan.step_omega()["status"], "deferred")
        finally:
            mem.close()

    def test_simulated_lifecycle(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    def test_distinct_adaptive_method_identity(self):
        mem = TheoremMemory(":memory:")
        try:
            old = AdaptiveResearch(mem, TARGET)
            new = AdaptiveResearch(mem, TARGET, recursive_policy="omega")
            self.assertNotEqual(old.project, new.project)
            self.assertIn(RECURSIVE, old.catalog)
            self.assertNotIn(RECURSIVE, new.catalog)
            self.assertIn(RECURSIVE_OMEGA, new.catalog)
            with patch.object(new.plan, "step_omega", return_value={"status": "expanded"}) as call:
                self.assertEqual(new._attempt(RECURSIVE_OMEGA), ("progress", None))
                call.assert_called_once_with()
        finally:
            mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_lifecycle(self):
        self._lifecycle()


if __name__ == "__main__":
    unittest.main()
