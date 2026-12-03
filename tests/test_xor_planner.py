import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.planning_benchmark import corpus, run
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.xor_planner import prove_planned


class Planner(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)
        training, tests = corpus()
        self.ids = [self.k.prove_xor(p)["lemma_id"] for p in training[:3]]
        self.target = tests[0][1]

    def test_automatic_three_stage_plan(self):
        r = prove_planned(self.k, self.target)
        self.assertEqual(r["mode"], "planned")
        self.assertEqual(r["plan_depth"], 3)
        self.assertEqual([s["depth"] for s in r["plan"]], [1, 2, 3])
        self.assertEqual(set(r["source_ids"]), set(self.ids))
        self.assertEqual(r["certificate_indices"], [0,1,2,3,4])
        self.assertEqual(r["search_calls"], 0)

    def test_persisted_plan_quarantine(self):
        r = prove_planned(self.k, self.target, persist=True)
        self.assertEqual(set(self.k.lookup(r["lemma_id"])["dependencies"]), set(self.ids))
        quarantine(self.k, self.ids[0])
        self.assertIsNone(self.k.lookup(r["lemma_id"]))
        self.assertEqual(prove_planned(self.k, self.target)["mode"], "cold")

    def test_budgets_and_incomplete_library(self):
        r = prove_planned(self.k, self.target, max_depth=2)
        self.assertEqual(r["fallback_reason"], "depth_budget")
        self.assertEqual(r["mode"], "cold")
        r = prove_planned(self.k, self.target, max_rule_checks=1)
        self.assertEqual(r["fallback_reason"], "rule_budget")
        self.assertEqual(r["rule_checks"], 1)
        r = prove_planned(self.k, self.target, template_ids=self.ids[1:])
        self.assertEqual(r["fallback_reason"], "unresolved_premises")
        self.assertTrue(r["proof_checked"])
        with self.assertRaises(ValueError):
            prove_planned(self.k, self.target, template_ids=self.ids * 11)

    def test_cycle_cannot_create_assumption(self):
        a, b, c = eq("a", 0), eq("b", 0), eq("ab", 0)
        # Both directions are valid, but neither a nor b follows from c alone.
        x = self.k.prove_xor(problem("x", [a,c], b))["lemma_id"]
        y = self.k.prove_xor(problem("y", [b,c], a))["lemma_id"]
        r = prove_planned(self.k, problem("target", [c], a), template_ids=[x,y])
        self.assertEqual(r["mode"], "cold")
        self.assertEqual(r["status"], "COUNTERMODEL_FOUND")
        self.assertEqual(r["explored_steps"], 0)

    def test_inconsistent_target_not_credited(self):
        _, tests = corpus()
        r = prove_planned(self.k, tests[3][1])
        self.assertEqual(r["mode"], "cold")
        self.assertEqual(r["status"], "INCONSISTENT_AXIOMS")

    def test_benchmark(self):
        report = run()
        self.assertEqual(report, run())
        self.assertTrue(report["all_results_oracle_checked"])
        self.assertEqual(report["summary"]["cases"], 20)
        self.assertEqual(report["summary"]["planned_hits"], 4)
        self.assertEqual(report["summary"]["planner_search_calls"], 16)
        self.assertEqual(report["families"]["depth-limited"]["planned_hits"], 0)


if __name__ == "__main__":
    unittest.main()
