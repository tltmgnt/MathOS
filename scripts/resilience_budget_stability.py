"""Measure transfer of a frozen allocation policy across discovery-step caps.

Only the discovery-step allowance changes; per-arm checker and work caps,
case manifests, and candidate policies are fixed. Lower-budget observations
never retune the reference policy. Each row is a fresh matched experiment,
not a prefix of a higher-budget run. Authored cases, no generalization claim.
"""
import argparse
import json
from pathlib import Path

from remetheon.memory.theorem_memory import _digest
from scripts.resilience_cost_calibration import (
    CONTRACT, EVALUATION, calibrate, evaluate, rank, run as calibrate_run, summarize,
)
from scripts.source_resilience_benchmark import run as benchmark

DEFAULT_CAPS = (2, 4, 8)


def compare(reference, *, step_caps=DEFAULT_CAPS):
    if reference.get("schema") != "mathos.resilience-cost-calibration/v1":
        raise ValueError("invalid reference report")
    policy = calibrate(reference["calibration_runs"])
    original = reference["evaluation_runs"]
    if policy != reference["policy"] or evaluate(policy, original) != reference["summary"]:
        raise ValueError("invalid reference selection or evaluation")
    contract = policy["contract"]
    if (not isinstance(step_caps, (tuple, list)) or not step_caps
            or len(step_caps) > 8 or any(type(n) is not int or n < 1 for n in step_caps)
            or len(set(step_caps)) != len(step_caps)):
        raise ValueError("invalid discovery-step grid")
    # A frozen policy must come from completed calibration, not a failed run.
    if any(s["complete"] != len(policy["calibration"]) for s in policy["scores"].values()):
        raise ValueError("incomplete reference calibration")
    reference_manifests = [c["manifest_id"] for c in original["cases"]]
    chosen = policy["chosen_arm"]
    results = []
    for steps in sorted(step_caps):
        if steps == contract["max_discovery_steps"]:
            observations = original
        else:
            observations = benchmark(
                cases=EVALUATION, checker_weights=tuple(contract["checker_weights"]),
                check_cap=contract["check_cap"], work_cap=contract["work_cap"],
                max_expansions=contract["max_expansions"],
                max_discovery_steps=steps, timeout=contract["per_check_timeout"],
                missing_antecedent=True, allocation_comparison=True)
        expected = {**contract, "max_discovery_steps": steps}
        if {k: observations[k] for k in CONTRACT} != expected:
            raise ValueError("unexpected budget-transfer contract")
        scores = summarize(observations, EVALUATION)
        if [c["manifest_id"] for c in observations["cases"]] != reference_manifests:
            raise ValueError("case baseline changed during budget transfer")
        best = rank(scores)[0]
        complete = all(s["complete"] == len(EVALUATION) for s in scores.values())
        results.append({
            "max_discovery_steps": steps, "all_observations_complete": complete,
            "frozen_arm": chosen, "frozen_scores": scores[chosen],
            "retrospective_best_fixed_arm": best,
            "frozen_is_retrospective_best": chosen == best if complete else None,
            "all_arm_scores": scores, "observations": observations,
        })
    body = {"schema": "mathos.resilience-budget-stability/v1",
            "reference_report_digest": _digest(reference),
            "reference_policy_id": policy["policy_id"], "reference_contract": contract,
            "frozen_arm": chosen, "frozen_weight": policy["chosen_weight"],
            "reference_manifests": reference_manifests, "results": results,
            "generalization_certification": "NOT_CERTIFIED"}
    return {**body, "study_id": _digest(body)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path,
                        help="Reuse a complete calibration report; otherwise generate one")
    parser.add_argument("--step-cap", type=int, action="append")
    args = parser.parse_args()
    reference = (json.loads(args.reference.read_text()) if args.reference else
                 calibrate_run())
    print(json.dumps(compare(reference, step_caps=tuple(args.step_cap or DEFAULT_CAPS)),
                     sort_keys=True))


if __name__ == "__main__":
    main()
