"""Persistent recursive schema instantiation and kernel replay lifecycle."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_research import ContextualResearch
from remetheon.memory.schema_research import SchemaResearch
from remetheon.memory.theorem_memory import TheoremMemory, _append
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


def eq(n):
    return graph({"op": "nat", "value": n}, {"op": "eq", "left": 0, "right": 0})


def expression(nodes, kind, arg):
    if kind == "target":
        nodes.append({"op": "nat", "value": 99})
        return len(nodes)-1
    fn = len(nodes)
    nodes.append({"op": "const", "name": "Nat.add" if kind == "a" else "Nat.succ"})
    args = [arg]
    if kind == "a":
        args.append(len(nodes))
        nodes.append({"op": "nat", "value": 0})
    nodes.append({"op": "app", "fn": fn, "args": args})
    return len(nodes)-1


def equality(nodes, kind, arg):
    root = expression(nodes, kind, arg)
    nodes.append({"op": "eq", "left": root, "right": root})
    return len(nodes)-1


def local_a(n):
    nodes = [{"op": "nat", "value": n}]
    root = equality(nodes, "a", 0)
    return {"nodes": nodes, "root": root}


def schema(mem, left, right):
    nodes = [{"op": "const", "name": "Nat"}, {"op": "var", "binder": 0}]
    premise, conclusion = equality(nodes, left, 1), equality(nodes, right, 1)
    nodes.append({"op": "arrow", "left": premise, "right": conclusion})
    nodes.append({"op": "forall", "binder": 0, "domain": 0, "body": len(nodes)-1})
    goal = {"nodes": nodes, "root": len(nodes)-1}
    terms = [{"op": "const", "name": "Nat"}, {"op": "var", "binder": 0}]
    domain = equality(terms, left, 1)
    arg = expression(terms, right, 1)
    fn = len(terms)
    terms.append({"op": "const", "name": "Eq.refl"})
    terms.append({"op": "app", "fn": fn, "args": [arg]})
    terms.append({"op": "lambda", "binder": 1, "domain": domain, "body": len(terms)-1})
    terms.append({"op": "lambda", "binder": 0, "domain": 0, "body": len(terms)-1})
    return mem.admit(goal, {"kind": "term", "term": {"nodes": terms, "root": len(terms)-1}})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class SchemaResearchTests(unittest.TestCase):
    def _lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "schema.sqlite"
            mem = TheoremMemory(path)
            try:
                first, second = schema(mem, "a", "b"), schema(mem, "b", "target")
                ctx = ContextualDiscovery(mem, [local_a(7)], eq(99))
                agenda = ContextualResearch(ctx).schema_agenda()
                start = agenda.step()
                self.assertEqual(start["status"], "progress", start)
                self.assertEqual(start["instance_count"], 1)
                self.assertEqual(start["round"], 1)
                project = agenda.project
                inventory = agenda._state()[2]
                self.assertEqual(set(inventory), {first, second})
                before = agenda._state()
                self.assertEqual(agenda.step(limits=Limits(max_work=1))["status"], "deferred")
                self.assertEqual(agenda._state(), before)
            finally:
                mem.close()
            mem = TheoremMemory(path)
            try:
                ctx = ContextualDiscovery(mem, [local_a(7)], eq(99))
                agenda = SchemaResearch(ctx)
                self.assertEqual(agenda.project, project)
                self.assertEqual(agenda._state()[3], before[3])
                result = agenda.step()
                self.assertEqual(result["status"], "kernel_checked", result)
                self.assertEqual(result["instance_count"], 2)
                self.assertEqual(result["round"], 2)
                self.assertEqual(agenda.step()["proof"], result["proof"])
                self.assertEqual(list(mem.exact_candidates(local_a(7))), [])
                self.assertEqual(list(mem.exact_candidates(eq(99))), [])
                pool = agenda._state()[3]
                self.assertEqual({mem.replay(r)["record"]["recipe"]["function"] for r in pool},
                                 {first, second})
                mem.quarantine(first, "withdraw bridge")
                self.assertEqual(agenda.step()["status"], "deferred")
                previous = list(agenda.history())
                agenda.refresh()
                self.assertEqual(agenda._state()[0:2], (1, 0))
                self.assertEqual(agenda._state()[3], [])
                self.assertEqual(list(agenda.history()), previous)
            finally:
                mem.close()

    def test_simulated_recursive_restart(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_recursive_restart(self):
        self._lifecycle()

    def test_no_new_and_frozen_inventory(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                ctx = ContextualDiscovery(mem, [], eq(99))
                agenda = SchemaResearch(ctx)
                rid = schema(mem, "b", "target")
                self.assertEqual(agenda._state()[2], [])
                self.assertEqual(agenda.step()["status"], "no_new_instances")
                agenda.refresh()
                self.assertEqual(agenda._state()[2], [rid])
                self.assertEqual(agenda.step()["status"], "no_new_instances")
                self.assertEqual(list(mem.exact_candidates(eq(99))), [])
                schema(mem, "a", "b")
                before = list(mem.db.iterdump())
                with self.assertRaises(ResourceLimitError):
                    agenda.refresh(limits=Limits(max_nodes=1))
                self.assertEqual(list(mem.db.iterdump()), before)
            finally:
                mem.close()

    def test_unavailable_schema_does_not_advance(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                schema(mem, "a", "b")
                agenda = SchemaResearch(ContextualDiscovery(mem, [local_a(7)], eq(99)))
                before = agenda._state()
                with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
                    self.assertEqual(agenda.step()["status"], "deferred")
                self.assertEqual(agenda._state(), before)
                self.assertEqual(agenda.step()["status"], "progress")
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
