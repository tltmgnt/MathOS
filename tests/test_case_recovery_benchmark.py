import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from scripts.case_recovery_benchmark import compare, source_fixture


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class CaseRecoveryBenchmarkTests(unittest.TestCase):
    def test_paired_preacquired_retention(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = compare(mode="preacquired")
        self.assertEqual(report["generalization_certification"], "NOT_CERTIFIED")
        all_run, delete_run = report["runs"]
        self.assertEqual(all_run["initial"], delete_run["initial"])
        self.assertEqual(report["withdrawal"], report["pool"][0])
        self.assertTrue(all_run["first"]["verified_success"])
        self.assertTrue(delete_run["first"]["verified_success"])
        self.assertEqual(all_run["first"]["direct_acquisition_edges"], 4)
        self.assertEqual(delete_run["first"]["direct_acquisition_edges"], 2)
        self.assertEqual(all_run["after_withdrawal"]["preserved_leaf_paths"], [])
        self.assertEqual(delete_run["after_withdrawal"]["preserved_leaf_paths"], ["R"])
        for run in report["runs"]:
            for phase in ("first", "after_withdrawal"):
                self.assertLessEqual(run[phase]["checker_calls"], report["check_cap_per_phase"])
                self.assertLessEqual(run[phase]["charged_work_units"], report["work_cap_per_phase"])

    def test_library_mode_has_no_preacquired_credit_under_tiny_budget(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = compare(mode="library", check_cap=1, steps=1)
        self.assertEqual(report["runs"][0]["initial"], report["runs"][1]["initial"])
        for run in report["runs"]:
            self.assertFalse(run["first"]["verified_success"])
            self.assertFalse(run["recovered_verified_success"])
            for phase in ("first", "after_withdrawal"):
                self.assertLessEqual(run[phase]["checker_calls"], 1)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_source_library_replay(self):
        mem = TheoremMemory(":memory:")
        try:
            context, pool = source_fixture(mem)
            self.assertEqual(len(pool), 2)
            for graph, rid in pool:
                context._checked(rid, graph)
        finally:
            mem.close()


if __name__ == "__main__":
    unittest.main()
