import json
import os
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import _digest
from remetheon.memory.universal_ir import obligation
from scripts.contextual_strategy_source_evaluation import CASES, UPSTREAM, provenance
from scripts.source_resilience_benchmark import ARMS, THREE_ARMS, ALLOCATION_ARMS, run
from scripts.resilience_cost_calibration import (
    CALIBRATION, EVALUATION, evaluate, run as calibrate_run,
)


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
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._check(run(), CASES)

    def test_shared_check_cap_is_not_negative_evidence(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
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


    def _check_missing(self, report, cases):
        self.assertEqual(report["schema"], "mathos.source-resilience-benchmark/v2")
        self.assertTrue(report["missing_antecedent"])
        self.assertEqual(tuple(c["case"] for c in report["cases"]), cases)
        for case in report["cases"]:
            self.assertEqual(case["status"], "evaluated", case)
            self.assertIsNone(case["antecedent"])
            self.assertEqual(case["antecedent_mode"], "missing")
            self.assertEqual(case["sources"], provenance(case["case"]))
            manifest = {k: case[k] for k in (
                "case", "sources", "goal", "baseline", "selected_records",
                "authored_bridge", "antecedent", "antecedent_goal", "antecedent_mode")}
            self.assertEqual(case["manifest_id"], _digest(manifest))
            self.assertEqual(tuple(a["arm"] for a in case["runs"]), THREE_ARMS)
            first, one, multi = case["runs"]
            for arm in case["runs"]:
                self.assertEqual(arm["first_status"], "kernel_checked", arm)
                self.assertIsNone(arm["evaluation_failure"], arm)
                self.assertEqual(arm["baseline"], case["baseline"])
                self.assertEqual(arm["first_proof"], first["first_proof"])
                self.assertEqual(arm["before_expansion"], first["before_expansion"])
                self.assertLessEqual(arm["checker_calls"], report["check_cap"])
                self.assertLessEqual(arm["charged_work_units"], report["work_cap"])
            self.assertFalse(first["survived_withdrawal"])
            self.assertFalse(one["survived_withdrawal"])
            self.assertTrue(multi["survived_withdrawal"], multi)
            self.assertEqual(one["expansion_events"][0]["status"], "no_improving_route")
            self.assertTrue(any(e["status"] == "portfolio_expanded" and
                                e.get("acquired_antecedent") and e.get("antecedent_search")
                                for e in multi["expansion_events"]), multi)
            self.assertGreater(multi["before_withdrawal"]["routes"],
                               one["before_withdrawal"]["routes"])
            expected = 1 if case["case"] == "nat_add_identities" else 2
            self.assertEqual(multi["before_withdrawal"]["minimum_withdrawal_count"], expected)

    def test_simulated_three_arm_missing_antecedent(self):
        cases = ("or_comm_forward", "nat_add_identities")
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            self._check_missing(run(cases=cases, missing_antecedent=True), cases)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_three_arm_missing_antecedent(self):
        cases = ("or_comm_forward",)
        report = run(cases=cases, missing_antecedent=True)
        self._check_missing(report, cases)
        print("SOURCE_RESILIENCE_THREE_ARM " + json.dumps(report, sort_keys=True), flush=True)

    def _check_allocation(self, report, cases):
        self.assertEqual(report["schema"], "mathos.source-resilience-benchmark/v3")
        self.assertEqual(tuple(c["case"] for c in report["cases"]), cases)
        for case in report["cases"]:
            self.assertEqual(case["status"], "evaluated", case)
            manifest = {k: case[k] for k in (
                "case", "sources", "goal", "baseline", "selected_records",
                "authored_bridge", "antecedent", "antecedent_goal",
                "antecedent_mode", "competing_antecedents")}
            self.assertEqual(case["manifest_id"], _digest(manifest))
            self.assertEqual(tuple(a["arm"] for a in case["runs"]), ALLOCATION_ARMS)
            goals = {a["goal"] for a in case["competing_antecedents"]}
            self.assertEqual(len(goals), 2)
            sequential, adaptive = case["runs"]
            for arm in case["runs"]:
                self.assertEqual(arm["first_status"], "kernel_checked", arm)
                self.assertIsNone(arm["evaluation_failure"], arm)
                self.assertEqual(arm["baseline"], case["baseline"])
                self.assertEqual(arm["first_proof"], sequential["first_proof"])
                self.assertEqual(arm["before_expansion"], sequential["before_expansion"])
                self.assertLessEqual(arm["checker_calls"], report["check_cap"])
                self.assertLessEqual(arm["charged_work_units"], report["work_cap"])
                self.assertEqual(arm["discovery_steps"], 2)
                self.assertEqual(sum(arm["discovery_distribution"].values()), 2)
                self.assertTrue(set(arm["discovery_distribution"]) <= goals)
            self.assertEqual(list(sequential["discovery_distribution"].values()), [2])
            self.assertEqual(sorted(adaptive["discovery_distribution"].values()), [1, 1])

    def test_simulated_matched_allocation(self):
        cases = ("or_comm_forward", "nat_add_identities")
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = run(cases=cases, missing_antecedent=True, allocation_comparison=True,
                         max_expansions=1, max_discovery_steps=2)
        self._check_allocation(report, cases)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_matched_allocation(self):
        cases = ("or_comm_forward",)
        report = run(cases=cases, missing_antecedent=True, allocation_comparison=True,
                     max_expansions=1, max_discovery_steps=2)
        self._check_allocation(report, cases)
        print("SOURCE_RESILIENCE_ALLOCATION " + json.dumps(report, sort_keys=True), flush=True)

    def test_simulated_frozen_cost_calibration(self):
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = calibrate_run(checker_weights=(16, 64), max_discovery_steps=4)
        policy = report["policy"]
        self.assertIn(policy["chosen_weight"], (16, 64))
        self.assertEqual(policy["policy_id"], report["summary"]["policy_id"])
        self.assertEqual(tuple(c["case"] for c in report["calibration_runs"]["cases"]),
                         CALIBRATION)
        self.assertEqual(tuple(c["case"] for c in report["evaluation_runs"]["cases"]),
                         EVALUATION)
        self.assertEqual(set(report["summary"]["all_arm_scores"]),
                         {*ALLOCATION_ARMS, "cost_sensitive_16", "cost_sensitive_64"})
        self.assertEqual(report["summary"]["generalization_certification"], "NOT_CERTIFIED")
        broken = dict(policy, chosen_weight=999)
        with self.assertRaises(ValueError):
            evaluate(broken, report["evaluation_runs"])
        with self.assertRaises(ValueError):
            evaluate(policy, dict(report["evaluation_runs"], check_cap=1))
        with self.assertRaises(ValueError):
            evaluate(policy, report["calibration_runs"])

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_cost_weight_comparison(self):
        report = run(cases=("or_comm_forward",), missing_antecedent=True,
                     allocation_comparison=True, checker_weights=(16, 64),
                     max_expansions=1, max_discovery_steps=2)
        self.assertEqual(report["schema"], "mathos.source-resilience-benchmark/v4")
        arms = report["cases"][0]["runs"]
        self.assertEqual(tuple(a["arm"] for a in arms),
                         (*ALLOCATION_ARMS, "cost_sensitive_16", "cost_sensitive_64"))
        for arm in arms:
            self.assertEqual(arm["first_status"], "kernel_checked", arm)
            self.assertIsNone(arm["evaluation_failure"], arm)
            self.assertEqual(arm["first_proof"], arms[0]["first_proof"])
            self.assertLessEqual(arm["checker_calls"], report["check_cap"])
            self.assertLessEqual(arm["charged_work_units"], report["work_cap"])
            if arm["checker_weight"] is not None:
                self.assertTrue(all("discovery_work" in e and "checker_dispatches" in e
                                    for event in arm["expansion_events"]
                                    for e in event.get("antecedent_search", [])))
        print("SOURCE_RESILIENCE_COST_GRID " + json.dumps(report, sort_keys=True), flush=True)

    def test_simulated_full_calibration_receipt(self):
        from copy import deepcopy
        from scripts.validate_resilience_calibration import receipt
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = calibrate_run()
        metadata = dict(commit="a"*40, lean_version="Lean (version 4.14.0, simulated)")
        result = receipt(report, **metadata)
        self.assertEqual(len(result["cases"]), 4)
        self.assertTrue(all(len(c["arms"]) == 5 for c in result["cases"]))
        self.assertEqual(result["report_digest"], _digest(report))
        self.assertEqual(result["receipt_id"], _digest({
            k: v for k, v in result.items() if k != "receipt_id"}))
        bad = deepcopy(report)
        bad["summary"]["chosen_weight"] = 999
        with self.assertRaises(ValueError):
            receipt(bad, **metadata)
        bad = deepcopy(report)
        bad["calibration_runs"]["cases"][0]["runs"][0]["evaluation_failure"] = "deferred"
        with self.assertRaises(ValueError):
            receipt(bad, **metadata)

    def test_simulated_budget_transfer_without_retuning(self):
        from copy import deepcopy
        from scripts.resilience_budget_stability import compare
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            reference = calibrate_run(checker_weights=(16, 64), max_discovery_steps=4)
            result = compare(reference, step_caps=(2, 4))
        self.assertEqual(result["reference_policy_id"], reference["policy"]["policy_id"])
        self.assertEqual(result["reference_report_digest"], _digest(reference))
        self.assertEqual(result["study_id"], _digest({
            k: v for k, v in result.items() if k != "study_id"}))
        self.assertEqual([r["max_discovery_steps"] for r in result["results"]], [2, 4])
        for row in result["results"]:
            self.assertEqual(row["frozen_arm"], reference["policy"]["chosen_arm"])
            self.assertEqual(row["frozen_scores"], row["all_arm_scores"][row["frozen_arm"]])
            self.assertEqual([c["manifest_id"] for c in row["observations"]["cases"]],
                             result["reference_manifests"])
        self.assertEqual(result["results"][1]["observations"], reference["evaluation_runs"])
        with self.assertRaises(ValueError):
            compare(reference, step_caps=(2, 2))
        corrupted = deepcopy(reference)
        corrupted["policy"]["chosen_weight"] = 999
        with self.assertRaises(ValueError):
            compare(corrupted, step_caps=(2,))
        with patch("scripts.resilience_budget_stability.benchmark",
                   return_value=reference["evaluation_runs"]):
            with self.assertRaises(ValueError):
                compare(reference, step_caps=(2,))

    def test_regret_ties_and_quality_precedence(self):
        from scripts.resilience_policy_regret import minimax
        def score(survival, checks):
            return dict(complete=2, survival=survival, resilience=3,
                        checks=checks, work=100)
        rows = [{"budget": 2, "scores": {"a": score(2, 30), "b": score(2, 30),
                                       "c": score(1, 1)}},
                {"budget": 8, "scores": {"a": score(2, 40), "b": score(2, 30),
                                       "c": score(2, 20)}}]
        result = minimax(rows)
        self.assertEqual(result["minimax_shortlist"], ["b", "c"])
        self.assertEqual(result["policies"]["a"]["ordinal_regret"], [0, 2])
        self.assertEqual(result["policies"]["b"]["ordinal_regret"], [0, 1])
        self.assertEqual(result["policies"]["c"]["ordinal_regret"], [1, 0])
        # b and c tie in minimax and sum; quality gap is not a cost saving.
        self.assertIsNone(result["policies"]["c"]["gaps"][0]["checker_gap"])

    def test_simulated_budget_regret_evidence(self):
        from copy import deepcopy
        from scripts.resilience_budget_stability import compare
        from scripts.resilience_policy_regret import analyze
        from scripts.resilience_cost_calibration import summarize
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            reference = calibrate_run(checker_weights=(16, 64), max_discovery_steps=4)
            study = compare(reference, step_caps=(2, 4))
        result = analyze(reference, study)
        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(result["budgets"], [2, 4])
        self.assertEqual(result["analysis_id"], _digest({
            k: v for k, v in result.items() if k != "analysis_id"}))
        bad = deepcopy(study)
        bad["results"][0]["all_arm_scores"]["adaptive_allocation"]["checks"] += 1
        bad["study_id"] = _digest({k: v for k, v in bad.items() if k != "study_id"})
        with self.assertRaises(ValueError):
            analyze(reference, bad)
        incomplete = deepcopy(study)
        row = incomplete["results"][0]
        row["observations"]["cases"][0]["runs"][0]["evaluation_failure"] = "deferred"
        row["all_arm_scores"] = summarize(row["observations"], EVALUATION)
        row["frozen_scores"] = row["all_arm_scores"][row["frozen_arm"]]
        row["all_observations_complete"] = False
        incomplete["study_id"] = _digest({k: v for k, v in incomplete.items() if k != "study_id"})
        report = analyze(reference, incomplete)
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["incomplete_budgets"], [2])
        self.assertIsNone(report["retrospective_analysis"])

    def test_simulated_prospective_robust_policy(self):
        from copy import deepcopy
        from scripts.contextual_strategy_source_evaluation import PROSPECTIVE_CASES
        from scripts.resilience_prospective_policy import run as prospective, evaluate
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = prospective(caps=(2, 4), checker_weights=(16, 64))
        self.assertEqual(report["status"], "evaluated")
        policy = report["policy"]
        self.assertIn(policy["chosen_arm"], policy["shortlist"])
        self.assertEqual(policy["evaluation_cases"], list(PROSPECTIVE_CASES))
        self.assertEqual(report["summary"], evaluate(policy, report["calibration"], report["evaluation"]))
        self.assertEqual(report["study_id"], _digest({
            k: v for k, v in report.items() if k != "study_id"}))
        bad = deepcopy(policy)
        bad["chosen_arm"] = "unregistered"
        with self.assertRaises(ValueError):
            evaluate(bad, report["calibration"], report["evaluation"])
        with self.assertRaises(ValueError):
            evaluate(policy, report["calibration"], report["calibration"])

    def test_incomplete_calibration_does_not_construct_evaluation(self):
        from scripts.resilience_prospective_policy import run as prospective
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            report = prospective(caps=(2,), checker_weights=(16,), check_cap=1)
        self.assertEqual(report["status"], "calibration_incomplete")
        self.assertIsNone(report["policy"])
        self.assertEqual(report["evaluation"], [])

    def test_simulated_cross_domain_transfer(self):
        from scripts.contextual_strategy_source_evaluation import CROSS_DOMAIN_CASES
        from scripts.resilience_prospective_policy import run as prospective
        from scripts.resilience_cross_domain import transfer
        with patch("remetheon.memory.general_theorem.check", side_effect=simulated_check):
            reference = prospective(caps=(2,), checker_weights=(16,))
            result = transfer(reference)
        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(result["policy_id"], reference["policy"]["policy_id"])
        self.assertEqual(result["chosen_arm"], reference["policy"]["chosen_arm"])
        self.assertEqual(result["cases"], list(CROSS_DOMAIN_CASES))
        self.assertEqual(result["transfer_id"], _digest({
            k: v for k, v in result.items() if k != "transfer_id"}))
        self.assertTrue(all(a["first_status"] == "kernel_checked"
                            for row in result["observations"]
                            for c in row["observations"]["cases"] for a in c["runs"]))
        with self.assertRaises(ValueError):
            transfer(dict(reference, status="incomplete"))

    def test_resilience_baseline_independent_of_python_hash_seed(self):
        import subprocess
        import sys
        script = """
from unittest.mock import patch
import json
from remetheon.memory.universal_ir import obligation
from scripts.source_resilience_benchmark import run
with patch("remetheon.memory.general_theorem.check",
           side_effect=lambda goal, **kwargs: {**obligation(goal), "status": "kernel_checked"}):
    report = run(cases=("or_comm_forward", "nat_add_identities"), check_cap=1)
print(json.dumps([c["manifest_id"] for c in report["cases"]]))
"""
        outputs = []
        for seed in ("0", "42"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            outputs.append(json.loads(subprocess.check_output(
                [sys.executable, "-c", script], env=env, text=True, timeout=60)))
        self.assertEqual(outputs[0], outputs[1])
        self.assertNotEqual(outputs[0][0], outputs[0][1])

if __name__ == "__main__":
    unittest.main()
