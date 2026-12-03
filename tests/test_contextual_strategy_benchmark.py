import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.universal_ir import obligation
from scripts.contextual_strategy_benchmark import compare, fixture, fingerprint


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class StrategyBenchmarkTests(unittest.TestCase):
    def _comparison(self, *, emit=False):
        mem = TheoremMemory(":memory:", timeout=30)
        try:
            ctx, ids = fixture(mem, "redundant_chain")
            before = fingerprint(mem)
            report = compare(ctx, ids)
            runs = report["runs"]
            self.assertEqual([r["direct_selected_records"] for r in runs], [3, 2, 2], report)
            self.assertTrue(all(r["verified_success"] for r in runs), report)
            self.assertTrue(all(r["baseline"] == before for r in runs))
            self.assertTrue(all(0 < r["checker_calls"] <= report["check_cap"] for r in runs))
            self.assertTrue(all(r["charged_work_units"] <= report["work_cap"] for r in runs))
            self.assertEqual(fingerprint(mem), before)
            if emit:
                print("CONTEXTUAL_BENCHMARK " + json.dumps(
                    {"fixture": "redundant_chain", "corpus": "synthetic_regression", **report},
                    sort_keys=True), flush=True)
        finally:
            mem.close()

    def test_simulated_isolated_comparison(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._comparison()

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_comparison(self):
        self._comparison(emit=True)

    def test_shared_caps_and_final_replay(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                ctx, ids = fixture(mem, "local_only")
                baseline = fingerprint(mem)
                report = compare(ctx, ids, check_cap=2)
                for run in report["runs"]:
                    self.assertEqual(run["checker_calls"], 2)
                    self.assertFalse(run["verified_success"])
                    self.assertIsNone(run["proof"])
                    self.assertGreater(run["denied_checker_calls"], 0)
                report = compare(ctx, ids, work_cap=1)
                for run in report["runs"]:
                    self.assertLessEqual(run["charged_work_units"], 1)
                    self.assertFalse(run["verified_success"])
                    self.assertGreater(run["denied_work_charges"], 0)
                self.assertEqual(fingerprint(mem), baseline)
            finally:
                mem.close()

    def test_unresolved_and_arm_order_independence(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            mem = TheoremMemory(":memory:")
            try:
                ctx, ids = fixture(mem, "unresolved")
                a = compare(ctx, ids)
                b = compare(ctx, ids, arms=("full_then_minimize", "guided", "full_pool"))
                fields = ("candidate_status", "verified_success", "checker_calls",
                          "charged_work_units", "direct_selected_records", "new_theorem_records")
                def summary(report):
                    return {r["arm"]: tuple(r[k] for k in fields) for r in report["runs"]}
                self.assertEqual(summary(a), summary(b))
                self.assertTrue(all(not r["verified_success"] for r in a["runs"]))
                self.assertTrue(all(r["candidate_status"] == "unresolved" for r in a["runs"]))
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
