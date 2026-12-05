import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_research import ContextualResearch
from remetheon.memory.proof_discovery import _arrow
from remetheon.memory.theorem_memory import TheoremMemory, _append
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


FALSE = graph({"op": "const", "name": "False"})
TRUE = graph({"op": "const", "name": "True"})


def eq(n):
    return graph({"op": "nat", "value": n}, {"op": "eq", "left": 0, "right": 0})


def rule(mem, antecedent, n):
    nodes = []
    domain = _append(nodes, antecedent)
    fn = len(nodes)
    nodes.append({"op": "const", "name": "Eq.refl"})
    arg = len(nodes)
    nodes.append({"op": "nat", "value": n})
    body = len(nodes)
    nodes.append({"op": "app", "fn": fn, "args": [arg]})
    nodes.append({"op": "lambda", "binder": 0, "domain": domain, "body": body})
    return mem.admit(_arrow(antecedent, eq(n)), {"kind": "term",
                    "term": {"nodes": nodes, "root": len(nodes)-1}})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class ContextualResearchTests(unittest.TestCase):
    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "research.sqlite"
            mem = TheoremMemory(path)
            a, b = rule(mem, FALSE, 0), rule(mem, eq(0), 1)
            research = ContextualResearch(ContextualDiscovery(mem, [FALSE], eq(1)))
            self.assertEqual(research.step()["cursor"], 1)
            project = research.project
            # A new theorem is not silently added to the frozen inventory.
            extra = rule(mem, TRUE, 99)
            mem.close()
            mem = TheoremMemory(path)
            try:
                research = ContextualResearch(ContextualDiscovery(mem, [FALSE], eq(1)))
                self.assertEqual(research.project, project)
                self.assertEqual(research.step()["status"], "progress")
                self.assertEqual(research.step(max_replays=1)["status"], "deferred")
                self.assertEqual(research._state()[1], 2)
                before = list(mem.db.iterdump())
                report = research.gap_snapshot()
                self.assertEqual(report["mathematical_certification"], "NOT_CERTIFIED")
                self.assertEqual(report["remaining_independent_sets"], [[]])
                self.assertEqual(list(mem.db.iterdump()), before)
                result = research.step()
                self.assertEqual(result["status"], "kernel_checked", result)
                self.assertEqual(result["pool_size"], 2)
                proof = result["proof"]
                deps = mem.replay(proof)["record"]["dependencies"]
                self.assertIn(a, deps)
                self.assertIn(b, deps)
                self.assertNotIn(extra, deps)
                self.assertEqual(list(mem.exact_candidates(FALSE)), [])
                self.assertEqual(list(mem.exact_candidates(eq(1))), [])
                self.assertEqual(research.step()["proof"], proof)
                mem.quarantine(a, "withdraw source")
                self.assertEqual(research.step()["status"], "deferred")
                previous = list(research.history())
                research.refresh()
                self.assertEqual(research._state()[0], 1)
                self.assertGreaterEqual(research._state()[2], 3)
                self.assertEqual(list(research.history()), previous)
                self.assertNotEqual(ContextualResearch(ContextualDiscovery(mem, [], _arrow(FALSE, eq(1)))).project,
                                    project)
            finally:
                mem.close()

    def test_simulated_restart_and_quarantine(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_restart_and_quarantine(self):
        self._lifecycle()

    def test_inventory_zero_overlap_and_atomic_refresh(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a = mem.admit(eq(0), {"kind": "term", "term": graph(
                    {"op": "const", "name": "Eq.refl"}, {"op": "nat", "value": 0},
                    {"op": "app", "fn": 0, "args": [1]})})
                research = ContextualResearch(ContextualDiscovery(mem, [], FALSE))
                row = mem.db.execute("SELECT record,score FROM contextual_candidate WHERE project=?",
                                     (research.project,)).fetchone()
                # Equality has no feature overlap with the constant False.
                self.assertEqual(row, (a, 0))
                rule(mem, TRUE, 1)
                before = list(mem.db.iterdump())
                with self.assertRaises(ResourceLimitError):
                    research.refresh(limits=Limits(max_nodes=1))
                self.assertEqual(list(mem.db.iterdump()), before)
                self.assertEqual(research.step()["status"], "progress")
                self.assertEqual(research.step()["status"], "pool_exhausted")
                self.assertEqual(list(mem.exact_candidates(FALSE)), [])
            finally:
                mem.close()

    def test_deferred_candidate_does_not_advance(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                rule(mem, FALSE, 0)
                research = ContextualResearch(ContextualDiscovery(mem, [FALSE], eq(0)))
                self.assertEqual(research.step()["cursor"], 1)
                with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
                    result = research.step()
                self.assertEqual(result["status"], "deferred")
                self.assertEqual(result["cursor"], 1)
                self.assertEqual(research.step()["status"], "kernel_checked")
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
