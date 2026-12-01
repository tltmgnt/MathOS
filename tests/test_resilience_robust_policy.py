import copy
from fractions import Fraction
import os
import unittest
from unittest.mock import patch

from mathos.memory.universal_ir import obligation
from scripts.resilience_robust_policy import (
    CALIBRATION, EVALUATION, _rank, calibrate, evaluate, run, summarize,
)
from scripts.source_resilience_benchmark import run as benchmark


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class RobustPolicyTests(unittest.TestCase):
    def test_exact_minimax_and_completion_gate(self):
        scores = {
            "fast": dict(complete=2, survival=2, utility={"r": Fraction(0), "c": Fraction(1)}),
            "strong": dict(complete=2, survival=2, utility={"r": Fraction(1), "c": Fraction(0)}),
            "balanced": dict(complete=2, survival=2,
                             utility={"r": Fraction(2, 3), "c": Fraction(2, 3)}),
            "incomplete": dict(complete=1, survival=1,
                               utility={"r": Fraction(10), "c": Fraction(10)}),
        }
        chosen, eligible, regret = _rank(scores)
        self.assertEqual(chosen, "balanced")
        self.assertNotIn("incomplete", eligible)
        self.assertEqual(max(regret[chosen].values()), Fraction(1, 3))

    def test_frozen_split_and_tampering(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            report = run()
        policy = report["policy"]
        calibration, heldout = report["calibration_runs"], report["evaluation_runs"]
        self.assertEqual(policy, calibrate(calibration))
        self.assertEqual(report["summary"], evaluate(policy, calibration, heldout))
        self.assertEqual(report["summary"]["generalization_certification"], "NOT_CERTIFIED")
        self.assertEqual(tuple(c["case"] for c in calibration["cases"]), CALIBRATION)
        self.assertEqual(tuple(c["case"] for c in heldout["cases"]), EVALUATION)
        changed = copy.deepcopy(heldout)
        changed["check_cap"] += 1
        with self.assertRaises(ValueError):
            evaluate(policy, calibration, changed)
        changed = copy.deepcopy(calibration)
        changed["cases"][0]["runs"][0]["checker_calls"] += 1
        with self.assertRaises(ValueError):
            evaluate(policy, changed, heldout)
        changed = copy.deepcopy(heldout)
        changed["cases"][0]["runs"][0]["baseline"] = "other"
        with self.assertRaises(ValueError):
            evaluate(policy, calibration, changed)
        with self.assertRaises(ValueError):
            evaluate(policy, calibration, calibration)
        with self.assertRaises(ValueError):
            calibrate(calibration, {"zero": (0, 0, 0)})

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_single_case_priority_audit(self):
        case = ("or_comm_forward",)
        report = benchmark(cases=case, missing_antecedent=True)
        _, _, scores = summarize(report, case)
        chosen, eligible, regret = _rank(scores)
        self.assertEqual(chosen, "multistep_expansion")
        self.assertEqual(eligible, [chosen])
        self.assertEqual(scores[chosen]["survival"], 1)
        self.assertEqual(max(regret[chosen].values()), 0)


if __name__ == "__main__":
    unittest.main()
