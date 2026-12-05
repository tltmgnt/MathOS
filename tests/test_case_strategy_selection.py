import os
import unittest
from unittest.mock import patch

from remetheon.memory.universal_ir import obligation
from scripts.case_recovery_benchmark import compare
from scripts.case_strategy_selection import calibrate, evaluate, run


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class CaseStrategySelectionTests(unittest.TestCase):
    def test_distinct_replacement_recovers_both_policies(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = compare(mode="preacquired", replacement=True)
        for arm in report["runs"]:
            self.assertTrue(arm["recovered_verified_success"], arm)
            self.assertNotEqual(arm["after_withdrawal"]["replacement_record"], report["withdrawal"])
        self.assertEqual(report["runs"][0]["after_withdrawal"]["replacement_record"],
                         report["runs"][1]["after_withdrawal"]["replacement_record"])

    def test_frozen_split_and_resource_contract(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = run(check_cap=1)
        policy = report["policy"]
        self.assertEqual(policy, calibrate(report["calibration_runs"]))
        self.assertEqual(report["summary"], evaluate(policy, report["evaluation_runs"]))
        self.assertEqual(report["summary"]["generalization_certification"], "NOT_CERTIFIED")
        with self.assertRaises(ValueError):
            evaluate({**policy, "chosen": "delete" if policy["chosen"] == "all" else "all"},
                     report["evaluation_runs"])
        with self.assertRaises(ValueError):
            evaluate(policy, report["evaluation_runs"][::-1])

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_replacement_kernel_recovery(self):
        report = compare(mode="preacquired", replacement=True, check_cap=512, steps=32)
        for arm in report["runs"]:
            self.assertTrue(arm["recovered_verified_success"], arm)


if __name__ == "__main__":
    unittest.main()
