import unittest
from unittest.mock import patch

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.adaptive_discovery import AdaptiveDiscovery, renamed_plan
from remetheon.memory.adaptive_benchmark import corpus, run
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle


class Adaptive(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)
        training, tests = corpus()
        self.ids = [self.k.prove_xor(p)["lemma_id"] for p in training]
        self.target = tests[2][1]
        self.engine = AdaptiveDiscovery(self.k)

    def test_renamed_multistage_and_provenance(self):
        result = renamed_plan(self.k, self.target, self.ids, persist=True)
        self.assertEqual(result["mode"], "renamed-plan")
        self.assertEqual(result["plan_depth"], 2)
        self.assertEqual(result["certificate_indices"], [0,1,2,3])
        self.assertEqual(set(self.k.lookup(result["lemma_id"])["dependencies"]),
                         set(result["source_ids"]))
        for lid in result["source_ids"]:
            quarantine(self.k, lid)
        self.assertIsNone(self.k.lookup(result["lemma_id"]))

    def test_feedback_reorders_and_no_cold_on_success(self):
        with patch.object(self.k, "prove_xor", wraps=self.k.prove_xor) as cold:
            first = self.engine.prove(self.target)
            self.assertEqual(first["mode"], "renamed-plan")
            self.assertEqual(self.engine._order()[0], "renamed-plan")
            second = self.engine.prove(corpus()[1][3][1])
            self.assertEqual(second["route_attempts"][0]["route"], "renamed-plan")
            cold.assert_not_called()

    def test_cold_once_and_inconsistent_control(self):
        target = corpus()[1][-1][1]
        with patch.object(self.k, "prove_xor", wraps=self.k.prove_xor) as cold:
            r = self.engine.prove(target)
            self.assertEqual(r["mode"], "cold")
            self.assertEqual(r["status"], "INCONSISTENT_AXIOMS")
            cold.assert_called_once()

    def test_budget_and_invalid_limits(self):
        r = renamed_plan(self.k, self.target, self.ids, max_mappings=1)
        self.assertEqual(r["mode"], "unavailable")
        self.assertTrue(r["mapping_truncated"])
        r = renamed_plan(self.k, self.target, self.ids, max_depth=1)
        self.assertEqual(r["mode"], "unavailable")
        with self.assertRaises(ValueError):
            renamed_plan(self.k, self.target, self.ids, max_checks=0)

    def test_discovery_certifies_and_respects_frozen_mode(self):
        before = self.k.memory.export()
        output = self.engine.discover(self.target, limit=2)
        self.assertEqual(len(output), 2)
        for item in output:
            self.assertEqual(item["result"]["status"], oracle(item["problem"]))
            self.assertTrue(item["result"]["proof_checked"])
        self.assertEqual(before, self.k.memory.export())
        self.assertTrue(self.engine.discover(self.target, limit=1, persist=True)[0]["result"]["lemma_id"])

    def test_benchmark(self):
        report = run()
        self.assertEqual(report, run())
        self.assertEqual(report["summary"], {"cases": 7, "baseline_search_calls": 7,
                                             "adaptive_search_calls": 3})
        self.assertTrue(report["all_results_oracle_checked"])


if __name__ == "__main__":
    unittest.main()
