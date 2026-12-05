import copy
import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory.universal_ir import obligation
from scripts.contextual_strategy_evaluation import (
    CALIBRATION, EVALUATION, calibrate, evaluate, measure_case, rank, run,
)


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class StrategyEvaluationTests(unittest.TestCase):
    def test_disjoint_split_and_frozen_policy(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = run(check_cap=128)
            self.assertFalse(set(CALIBRATION) & set(EVALUATION))
            policy = report["policy"]
            self.assertEqual(policy["chosen"], rank(policy["scores"])[0])
            self.assertEqual(report["summary"]["chosen"], policy["chosen"])
            self.assertEqual(report["summary"]["generalization_certification"], "NOT_CERTIFIED")
            altered = copy.deepcopy(report["evaluation_runs"])
            # Timing does not influence either calibration or evaluation rank.
            for r in altered:
                for arm in r["runs"]:
                    arm["elapsed_seconds"] = 999.0
            self.assertEqual(evaluate(policy, altered), report["summary"])
            with self.assertRaises(ValueError):
                calibrate(report["evaluation_runs"])
            with self.assertRaises(ValueError):
                evaluate(policy, report["calibration_runs"])
            altered[0]["check_cap"] += 1
            with self.assertRaises(ValueError):
                evaluate(policy, altered)
            altered_policy = dict(policy, chosen="full_then_minimize")
            if altered_policy["chosen"] == policy["chosen"]:
                altered_policy["chosen"] = "full_pool"
            with self.assertRaises(ValueError):
                evaluate(altered_policy, report["evaluation_runs"])

    def test_budget_specific_calibration(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            low, high = run(check_cap=2), run(check_cap=128)
            self.assertNotEqual(low["policy"]["policy_id"], high["policy"]["policy_id"])
            self.assertTrue(all(s["successes"] == 0 for s in low["policy"]["scores"].values()))
            self.assertGreater(high["policy"]["scores"][high["policy"]["chosen"]]["successes"], 0)
            with self.assertRaises(ValueError):
                evaluate(low["policy"], high["evaluation_runs"])

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_evaluation(self):
        report = run(check_cap=128)
        by_case = {r["case"]: r for r in report["evaluation_runs"]}
        for name in ("boolean_bridge", "logical_projection", "alternative_chains"):
            self.assertTrue(any(r["verified_success"] for r in by_case[name]["runs"]), name)
        self.assertFalse(any(r["verified_success"] for r in by_case["unresolved"]["runs"]))
        print("CONTEXTUAL_EVALUATION " + json.dumps({
            "policy": report["policy"], "summary": report["summary"],
            "runs": [{"case": r["case"], "runs": [{k: a[k] for k in (
                "arm", "verified_success", "checker_calls", "charged_work_units",
                "direct_selected_records", "elapsed_seconds")} for a in r["runs"]]}
                for r in report["evaluation_runs"]]}, sort_keys=True), flush=True)


if __name__ == "__main__":
    unittest.main()
