import os
import unittest
from unittest.mock import patch

from mathos.memory.theorem_memory import TheoremMemory
from mathos.memory.proof_discovery import alternative_arithmetic_terms
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError
from mathos.memory.universal_ir import obligation
from scripts.case_recovery_benchmark import compare, source_fixture


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class CaseRecoveryBenchmarkTests(unittest.TestCase):
    def test_paired_preacquired_retention(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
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
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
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


    def test_arithmetic_candidates_are_structural_and_bounded(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                ctx, pool = source_fixture(mem)
                for (graph, _), name in zip(pool, ("Nat.add_zero", "Nat.zero_add")):
                    terms = alternative_arithmetic_terms(graph, ctx.profile)
                    self.assertEqual(len(terms), 1)
                    self.assertEqual(terms[0]["nodes"][0]["name"], name)
                    with self.assertRaises(ResourceLimitError):
                        alternative_arithmetic_terms(graph, ctx.profile,
                                                     limits=Limits(max_work=1))
                self.assertEqual(alternative_arithmetic_terms(ctx._conclusion, ctx.profile), [])
            finally:
                mem.close()

    def _autonomous_recovery(self):
        report = compare(mode="preacquired", autonomous_replacement=True,
                         check_cap=512, steps=64)
        self.assertTrue(report["autonomous_replacement"])
        self.assertFalse(report["replacement"])
        for run in report["runs"]:
            self.assertTrue(run["recovered_verified_success"], run)
            replacement = run["after_withdrawal"]["replacement_record"]
            self.assertIsNotNone(replacement)
            self.assertNotIn(replacement, report["pool"])

    def test_simulated_autonomous_recovery(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            self._autonomous_recovery()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_autonomous_recovery(self):
        self._autonomous_recovery()

if __name__ == "__main__":
    unittest.main()
