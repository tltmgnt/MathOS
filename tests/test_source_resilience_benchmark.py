import json
import os
import unittest
from unittest.mock import patch

from mathos.memory.theorem_memory import _digest
from mathos.memory.universal_ir import obligation
from scripts.contextual_strategy_source_evaluation import CASES, UPSTREAM, provenance
from scripts.source_resilience_benchmark import ARMS, run


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class SourceResilienceBenchmarkTests(unittest.TestCase):
    def _check(self, report, cases):
        self.assertEqual(report["upstream_commit"], UPSTREAM)
        self.assertEqual(report["generalization_certification"], "NOT_CERTIFIED")
        self.assertEqual(tuple(c["case"] for c in report["cases"]), cases)
        for case in report["cases"]:
            self.assertEqual(case["status"], "evaluated", case)
            self.assertEqual(case["sources"], provenance(case["case"]))
            manifest = {k: case[k] for k in (
                "case", "sources", "goal", "baseline", "selected_records",
                "authored_bridge", "antecedent")}
            self.assertEqual(case["manifest_id"], _digest(manifest))
            self.assertEqual(tuple(a["arm"] for a in case["runs"]), ARMS)
            ordinary, expanded = case["runs"]
            self.assertEqual(ordinary["first_proof"], expanded["first_proof"])
            self.assertEqual(ordinary["before_expansion"], expanded["before_expansion"])
            for arm in case["runs"]:
                self.assertEqual(arm["first_status"], "kernel_checked", arm)
                self.assertIsNone(arm["evaluation_failure"], arm)
                self.assertEqual(arm["baseline"], case["baseline"])
                self.assertLessEqual(arm["checker_calls"], report["check_cap"])
                self.assertLessEqual(arm["charged_work_units"], report["work_cap"])
            self.assertFalse(ordinary["survived_withdrawal"])
            self.assertTrue(expanded["survived_withdrawal"], expanded)
            self.assertGreater(expanded["before_withdrawal"]["routes"],
                               ordinary["before_withdrawal"]["routes"])
            if case["case"] != "nat_add_identities":
                self.assertGreaterEqual(expanded["before_withdrawal"]["minimum_withdrawal_count"], 2)
            else:
                # Shared arithmetic records prevent two fully disjoint routes.
                self.assertEqual(expanded["before_withdrawal"]["minimum_withdrawal_count"], 1)

    def test_simulated_paired_source_cases(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self._check(run(), CASES)

    def test_shared_check_cap_is_not_negative_evidence(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            report = run(cases=("or_comm_forward",), check_cap=1)
        for arm in report["cases"][0]["runs"]:
            self.assertLessEqual(arm["checker_calls"], 1)
            self.assertIsNone(arm["survived_withdrawal"])

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_source_resilience_case(self):
        cases = ("or_comm_forward",)
        report = run(cases=cases)
        self._check(report, cases)
        print("SOURCE_RESILIENCE_BENCHMARK " + json.dumps(report, sort_keys=True), flush=True)


if __name__ == "__main__":
    unittest.main()
