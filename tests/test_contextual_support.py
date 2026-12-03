"""Compare modeled direct supports to independent subset forward search."""
import itertools
import os
import unittest
from unittest.mock import patch

from remetheon.memory.contextual_composition import forward_term, prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_support import record_supports, prove_guided
from remetheon.memory.proof_discovery import _arrow
from remetheon.memory.schema_research import SchemaResearch
from remetheon.memory.theorem_memory import TheoremMemory, _append
from remetheon.memory.universal_ir import obligation
from remetheon.proof_analysis.tga_engine import Limits


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


FALSE = graph({"op": "const", "name": "False"})
TRUE = graph({"op": "const", "name": "True"})


def eq(n):
    return graph({"op": "nat", "value": n}, {"op": "eq", "left": 0, "right": 0})


def rule(mem, premise, n):
    nodes = []
    d = _append(nodes, premise)
    fn = len(nodes)
    nodes.append({"op": "const", "name": "Eq.refl"})
    arg = len(nodes)
    nodes.append({"op": "nat", "value": n})
    nodes.append({"op": "app", "fn": fn, "args": [arg]})
    nodes.append({"op": "lambda", "binder": 0, "domain": d, "body": len(nodes)-1})
    return mem.admit(_arrow(premise, eq(n)), {"kind": "term", "term": {"nodes": nodes, "root": len(nodes)-1}})


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class SupportSelectionTests(unittest.TestCase):
    def test_model_supports_against_all_subsets(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                ids = [rule(mem, FALSE, 0), rule(mem, eq(0), 1),
                       rule(mem, FALSE, 2), rule(mem, eq(2), 1),
                       rule(mem, TRUE, 99)]
                graphs = {rid: mem.replay(rid)["record"]["graph"] for rid in ids}
                ctx = ContextualDiscovery(mem, [FALSE], eq(1))
                before = list(mem.db.iterdump())
                family = record_supports(ctx, ids)["minimal_record_sets"]
                expected = []
                for bits in itertools.product((False, True), repeat=len(ids)):
                    subset = [rid for rid, use in zip(ids,bits) if use]
                    candidate = ContextualDiscovery(mem, [graphs[r] for r in subset]+[FALSE], eq(1))
                    if forward_term(candidate) is not None:
                        expected.append(frozenset(subset))
                minima = {s for s in expected if not any(t < s for t in expected)}
                self.assertEqual({frozenset(s) for s in family}, minima)
                self.assertEqual(len(minima), 2)
                self.assertEqual(list(mem.db.iterdump()), before)
                self.assertEqual(record_supports(ContextualDiscovery(mem, [], FALSE), ids)["minimal_record_sets"], [])
                self.assertEqual(record_supports(ContextualDiscovery(mem, [FALSE], FALSE), ids)["minimal_record_sets"], [[]])
            finally:
                mem.close()

    def _lifecycle(self):
        mem = TheoremMemory(":memory:")
        try:
            a, b, noise = rule(mem,FALSE,0), rule(mem,eq(0),1), rule(mem,TRUE,99)
            ctx = ContextualDiscovery(mem,[FALSE],eq(1))
            result = prove_guided(ctx,[noise,a,b])
            self.assertEqual(result["status"],"kernel_checked",result)
            self.assertEqual(result["selected_records"],[a,b])
            self.assertEqual(result["selection"]["trials"][0]["mode"],"modeled_support")
            proof = result["proof"]
            self.assertEqual(list(mem.exact_candidates(eq(1))),[])
            self.assertEqual(list(mem.exact_candidates(FALSE)),[])
            mem.quarantine(noise,"withdraw unused record")
            self.assertEqual(mem.replay(proof)["evidence"]["id"],ctx.goal_id)
            mem.quarantine(a,"withdraw used record")
            with self.assertRaises(ValueError):
                mem.replay(proof)
        finally:
            mem.close()

    def test_simulated_selection(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated_check):
            self._lifecycle()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1","requires pinned Lean")
    def test_actual_kernel_selection(self):
        self._lifecycle()

    def test_fallback_and_persistent_policy(self):
        with patch("remetheon.memory.general_theorem.check",side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                a, b, noise = rule(mem,FALSE,0), rule(mem,eq(0),1), rule(mem,TRUE,99)
                ctx = ContextualDiscovery(mem,[FALSE],eq(1))
                with patch("remetheon.memory.contextual_support.prove_with_records",
                           side_effect=[{"status":"candidate_rejected"}, {"status":"unresolved"}]) as call:
                    result = prove_guided(ctx,[noise,a,b])
                    self.assertEqual(result["status"],"unresolved")
                    self.assertEqual(call.call_args_list[1].args[1],[noise,a,b])
                result = prove_guided(ctx,[noise,a,b],limits=Limits(max_work=1))
                self.assertEqual(result["selection"]["trials"][-1]["mode"],"full_pool")
                plain = SchemaResearch(ctx,records=[noise,a,b])
                guided = SchemaResearch(ctx,records=[noise,a,b],guided=True)
                self.assertNotEqual(plain.project,guided.project)
                result = guided.step()
                self.assertEqual(result["status"],"kernel_checked",result)
                self.assertIn("selection",list(guided.history())[-1]["detail"])
                self.assertEqual(SchemaResearch(ctx,records=[noise,a,b],guided=True).step()["proof"],result["proof"])
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
