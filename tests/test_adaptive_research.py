import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from remetheon.memory.adaptive_research import AdaptiveResearch, methods, context
from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE
from remetheon.memory.universal_ir import obligation


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes)-1}


def eq(a, b):
    return graph({"op": "nat", "value": a}, {"op": "nat", "value": b},
                 {"op": "eq", "left": 0, "right": 1})


IDENTITY = graph({"op": "prop"}, {"op": "var", "binder": 0},
                 {"op": "arrow", "left": 1, "right": 1},
                 {"op": "forall", "binder": 0, "domain": 0, "body": 2})


def simulated_check(goal, **kwargs):
    # Deliberately synthetic backend, used only for scheduling tests.
    if kwargs.get("strategy") == "simplify":
        return {**obligation(goal), "status": "kernel_checked"}
    return {"status": "rejected"}


class AdaptiveTests(unittest.TestCase):
    def test_checkpoint_and_context_learning(self):
        with tempfile.TemporaryDirectory() as d, patch(
                "remetheon.memory.general_theorem.check", side_effect=simulated_check):
            path = Path(d) / "research.sqlite"
            mem = TheoremMemory(path)
            first = AdaptiveResearch(mem, eq(2, 3))
            events = list(first.run(work_budget=2))
            self.assertEqual(events[-1]["reason"], "work budget")
            self.assertEqual(len(list(first.history())), 2)
            mem.close()

            mem = TheoremMemory(path)
            first = AdaptiveResearch(mem, eq(2, 3))
            result = list(first.run())[-1]
            self.assertEqual(result["status"], "proved")
            self.assertEqual(result["method"], "tactic:simplify")
            history = list(first.history())
            self.assertEqual(history[-1]["outcome"], "proved")
            self.assertEqual(len({x["seq"] for x in history}), len(history))
            self.assertEqual(mem.replay(result["proof"])["evidence"]["id"],
                             obligation(eq(2, 3))["id"])
            second = AdaptiveResearch(mem, eq(7, 9))
            self.assertEqual(first.context, second.context)
            ranks = {r["method"]: r for r in second.ranking()}
            self.assertEqual(ranks["tactic:simplify"]["successes"], 1)
            self.assertEqual(ranks["tactic:reflexivity"]["failures"], 1)
            self.assertGreater(ranks["tactic:simplify"]["score"],
                               ranks["tactic:reflexivity"]["score"])
            # Exact reuse after restart does not create a second learning win.
            self.assertEqual(first.step()["proof"], result["proof"])
            self.assertEqual(list(first.history()), history)
            mem.close()

    def test_deferral_fairness_and_retry(self):
        with patch("remetheon.memory.general_theorem.check", return_value={"status": "deferred"}):
            mem = TheoremMemory(":memory:")
            plan = AdaptiveResearch(mem, eq(2, 3))
            result = list(plan.run())[-1]
            self.assertEqual(result["status"], "deferred")
            history = list(plan.history())
            self.assertEqual({h["method"] for h in history}, set(methods(INIT_PROFILE)))
            self.assertTrue(all(r["successes"] == r["failures"] == 0
                                for r in plan.ranking() if r["method"] != "recursive"))
            self.assertEqual(list(mem.exact_candidates(eq(2, 3))), [])
            plan.retry()
            event = plan.step()
            self.assertEqual(event["round"], 1)
            self.assertEqual(len(list(plan.history())), len(history)+1)
            mem.close()

    def test_forged_goal_evidence_is_not_a_win(self):
        with patch("remetheon.memory.general_theorem.check", return_value={
                **obligation(eq(1, 1)), "status": "kernel_checked"}):
            mem = TheoremMemory(":memory:")
            plan = AdaptiveResearch(mem, eq(2, 3))
            self.assertEqual(list(plan.run())[-1]["status"], "unresolved")
            self.assertTrue(all(h["outcome"] != "proved" for h in plan.history()))
            self.assertEqual(list(mem.exact_candidates(eq(2, 3))), [])
            mem.close()

    def test_context_ignores_unreachable_nodes_and_profile_separates(self):
        a = eq(2, 3)
        b = {"nodes": [*a["nodes"], {"op": "const", "name": "True"}], "root": 2}
        self.assertEqual(context(a, INIT_PROFILE), context(b, INIT_PROFILE))
        mem = TheoremMemory(":memory:")
        with self.assertRaises(ValueError):
            AdaptiveResearch(mem, a, profile="unknown")
        plan = AdaptiveResearch(mem, a)
        self.assertEqual(list(plan.run(work_budget=0))[-1]["reason"], "work budget")
        self.assertEqual(list(plan.history()), [])
        mem.close()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_success_and_quarantine(self):
        mem = TheoremMemory(":memory:")
        plan = AdaptiveResearch(mem, IDENTITY)
        result = list(plan.run())[-1]
        self.assertEqual(result["status"], "proved", result)
        self.assertEqual(mem.replay(result["proof"])["evidence"]["id"], obligation(IDENTITY)["id"])
        mem.quarantine(result["proof"], "test withdrawal")
        self.assertEqual(plan.step()["status"], "deferred")
        mem.close()


if __name__ == "__main__":
    unittest.main()
