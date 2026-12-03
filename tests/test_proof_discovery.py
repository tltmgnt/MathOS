import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.proof_discovery import ProofDiscovery, subgraph
from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


TRUE = graph({"op": "const", "name": "True"})
FALSE = graph({"op": "const", "name": "False"})
TARGET = graph(
    {"op": "const", "name": "True"},
    {"op": "const", "name": "False"},
    {"op": "or", "left": 1, "right": 0},
    {"op": "and", "left": 0, "right": 2},
)
IMP_GOAL = graph({"op": "const", "name": "False"},
                 {"op": "const", "name": "True"},
                 {"op": "arrow", "left": 0, "right": 1})
IMP_RULE = graph({"op": "const", "name": "True"},
                 {"op": "const", "name": "False"},
                 {"op": "arrow", "left": 1, "right": 0},
                 {"op": "arrow", "left": 0, "right": 2})
IMP_TERM = graph({"op": "const", "name": "True"},
                 {"op": "const", "name": "False"},
                 {"op": "const", "name": "True.intro"},
                 {"op": "lambda", "binder": 1, "domain": 1, "body": 2},
                 {"op": "lambda", "binder": 0, "domain": 0, "body": 3})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class DiscoveryTests(unittest.TestCase):
    def test_restart_and_alternative_routes(self):
        with tempfile.TemporaryDirectory() as d, patch(
                "remetheon.memory.general_theorem.check", side_effect=simulated_check):
            path = Path(d) / "discovery.sqlite"
            mem = TheoremMemory(path)
            plan = ProofDiscovery(mem, TARGET)
            self.assertEqual(plan.step()["status"], "expanded")
            mem.close()
            mem = TheoremMemory(path)
            plan = ProofDiscovery(mem, TARGET)
            result = list(plan.run())[-1]
            self.assertEqual(result["status"], "proved")
            self.assertEqual(mem.replay(result["proof"])["evidence"]["id"], obligation(TARGET)["id"])
            self.assertIsNotNone(mem.reuse_exact(TRUE))
            self.assertEqual(plan.step(), result)
            mem.close()

    def test_deep_dag_extraction_no_recursive_frames(self):
        nodes = [{"op": "const", "name": "True"}]
        for i in range(1, 1501):
            nodes.append({"op": "and", "left": i-1, "right": 0})
        g = {"nodes": nodes, "root": 1500}
        self.assertEqual(len(subgraph(g, 1499)["nodes"]), 1500)

    def test_deferred_checkpoint_is_not_refutation(self):
        with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
            mem = TheoremMemory(":memory:")
            plan = ProofDiscovery(mem, TRUE)
            self.assertEqual(list(plan.run())[-1]["status"], "deferred")
            self.assertEqual(list(mem.exact_candidates(TRUE)), [])
            mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_logical_discovery_and_quarantine(self):
        mem = TheoremMemory(":memory:")
        plan = ProofDiscovery(mem, TARGET)
        result = list(plan.run())[-1]
        self.assertEqual(result["status"], "proved", result)
        item = mem.replay(result["proof"])
        self.assertEqual(item["record"]["recipe"]["kind"], "construct")
        t = mem.reuse_exact(TRUE)["id"]
        mem.quarantine(t, "test withdrawal")
        self.assertEqual(plan.step()["status"], "deferred")
        mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_indexed_implication_and_cycle(self):
        mem = TheoremMemory(":memory:")
        f = mem.admit(IMP_RULE, {"kind": "term", "term": IMP_TERM})
        plan = ProofDiscovery(mem, IMP_GOAL)
        result = list(plan.run())[-1]
        self.assertEqual(result["status"], "proved", result)
        self.assertIn(f, mem.replay(result["proof"])["record"]["dependencies"])
        cycle = graph({"op": "const", "name": "False"},
                      {"op": "arrow", "left": 0, "right": 0})
        cycle_term = graph({"op": "const", "name": "False"}, {"op": "var", "binder": 0},
                           {"op": "lambda", "binder": 0, "domain": 0, "body": 1})
        mem.admit(cycle, {"kind": "term", "term": cycle_term})
        self.assertEqual(list(ProofDiscovery(mem, FALSE).run())[-1]["status"], "unresolved")
        mem.close()


if __name__ == "__main__":
    unittest.main()
