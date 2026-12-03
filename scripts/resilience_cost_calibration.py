"""Freeze a resource-specific allocation policy before evaluating held-out cases.

Authored source-derived instances, not a representative theorem population.
Each weight is a separate arm under the same caps, not a single shared
calibration budget. Rank by completed outcomes, withdrawal survival,
resilience, then checker calls and measured work. No runtime calibration.
"""
import argparse
import json

from remetheon.memory.theorem_memory import _digest
from scripts.source_resilience_benchmark import ALLOCATION_ARMS, run as benchmark

CALIBRATION = ("and_imp_left", "and_imp")
EVALUATION = ("or_comm_forward", "nat_add_identities")
DEFAULT_WEIGHTS = (16, 64, 256)
CONTRACT = ("check_cap", "work_cap", "max_expansions", "per_check_timeout",
            "max_discovery_steps", "checker_weights", "upstream_commit")


def summarize(report, expected_cases):
    if (report["schema"] != "mathos.source-resilience-benchmark/v4"
            or not report["allocation_comparison"]
            or not report["missing_antecedent"]
            or tuple(c["case"] for c in report["cases"]) != expected_cases):
        raise ValueError("invalid calibration split or benchmark mode")
    weights = report["checker_weights"]
    if not weights or len(set(weights)) != len(weights) or any(
            type(w) is not int or w < 1 for w in weights):
        raise ValueError("invalid calibration weight grid")
    arms = (*ALLOCATION_ARMS, *(f"cost_sensitive_{w}" for w in weights))
    scores = {a: dict(complete=0, survival=0, resilience=0, checks=0, work=0) for a in arms}
    for case in report["cases"]:
        if case["status"] != "evaluated" or tuple(a["arm"] for a in case["runs"]) != arms:
            raise ValueError("incomplete paired observations")
        first = case["runs"][0]
        manifest = {k: case[k] for k in (
            "case", "sources", "goal", "baseline", "selected_records",
            "authored_bridge", "antecedent", "antecedent_goal",
            "antecedent_mode", "competing_antecedents")}
        if _digest(manifest) != case["manifest_id"]:
            raise ValueError("manifest digest mismatch")
        for arm in case["runs"]:
            name = arm["arm"]
            expected_weight = int(name.rsplit("_", 1)[1]) if name.startswith("cost_sensitive_") else None
            if (arm["baseline"] != case["baseline"] or arm["goal"] != case["goal"]
                    or arm["checker_weight"] != expected_weight):
                raise ValueError("inconsistent paired arm")
            checks, work = arm["checker_calls"], arm["charged_work_units"]
            if (type(checks) is not int or not 0 <= checks <= report["check_cap"]
                    or type(work) is not int or not 0 <= work <= report["work_cap"]):
                raise ValueError("invalid resource observation")
            complete = (arm["first_status"] == "kernel_checked"
                        and arm["evaluation_failure"] is None
                        and arm["before_withdrawal"] is not None
                        and arm["after_withdrawal"] is not None
                        and type(arm["survived_withdrawal"]) is bool)
            score = scores[name]
            score["checks"] += checks
            score["work"] += work
            if complete:
                if (arm["first_proof"] != first["first_proof"]
                        and first["first_status"] == "kernel_checked"):
                    raise ValueError("different first proof in paired observation")
                rho = arm["before_withdrawal"]["minimum_withdrawal_count"]
                remaining = arm["after_withdrawal"]["routes"]
                if (type(rho) is not int or rho < 1 or type(remaining) is not int
                        or remaining < 0 or bool(remaining) != arm["survived_withdrawal"]):
                    raise ValueError("inconsistent resilience observation")
                score["complete"] += 1
                score["survival"] += int(arm["survived_withdrawal"])
                score["resilience"] += rho
    return scores


def rank(scores):
    return sorted(scores, key=lambda a: (
        -scores[a]["complete"], -scores[a]["survival"], -scores[a]["resilience"],
        scores[a]["checks"], scores[a]["work"], a))


def calibrate(report):
    scores = summarize(report, CALIBRATION)
    cost_scores = {a: s for a, s in scores.items() if a.startswith("cost_sensitive_")}
    weight_arm = rank(cost_scores)[0]
    chosen = rank(scores)[0]
    body = {"version": "resilience-calibration/v1", "calibration": list(CALIBRATION),
            "contract": {k: report[k] for k in CONTRACT}, "scores": scores,
            "chosen_weight": int(weight_arm.rsplit("_", 1)[1]), "chosen_arm": chosen}
    return {**body, "policy_id": _digest(body)}


def evaluate(policy, report):
    body = {k: v for k, v in policy.items() if k != "policy_id"}
    if (_digest(body) != policy["policy_id"] or policy["calibration"] != list(CALIBRATION)
            or policy["contract"] != {k: report[k] for k in CONTRACT}):
        raise ValueError("invalid frozen policy or changed resource contract")
    cost_scores = {a: s for a, s in policy["scores"].items() if a.startswith("cost_sensitive_")}
    if (policy["chosen_arm"] != rank(policy["scores"])[0]
            or policy["chosen_weight"] != int(rank(cost_scores)[0].rsplit("_", 1)[1])):
        raise ValueError("frozen selection inconsistent with calibration scores")
    scores = summarize(report, EVALUATION)
    return {"policy_id": policy["policy_id"], "chosen_arm": policy["chosen_arm"],
            "chosen_weight": policy["chosen_weight"], "all_arm_scores": scores,
            "chosen_scores": scores[policy["chosen_arm"]],
            "retrospective_best_fixed_arm": rank(scores)[0],
            "generalization_certification": "NOT_CERTIFIED"}


def run(*, checker_weights=DEFAULT_WEIGHTS, check_cap=512, work_cap=5_000_000,
        max_expansions=1, max_discovery_steps=8, timeout=30):
    options = dict(checker_weights=checker_weights, check_cap=check_cap, work_cap=work_cap,
                   max_expansions=max_expansions, max_discovery_steps=max_discovery_steps,
                   timeout=timeout, missing_antecedent=True, allocation_comparison=True)
    calibration = benchmark(cases=CALIBRATION, **options)
    policy = calibrate(calibration)
    heldout = benchmark(cases=EVALUATION, **options)
    return {"schema": "mathos.resilience-cost-calibration/v1", "policy": policy,
            "summary": evaluate(policy, heldout), "calibration_runs": calibration,
            "evaluation_runs": heldout}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checker-weight", type=int, action="append")
    parser.add_argument("--check-cap", type=int, default=512)
    parser.add_argument("--max-discovery-steps", type=int, default=8)
    args = parser.parse_args()
    print(json.dumps(run(checker_weights=tuple(args.checker_weight or DEFAULT_WEIGHTS),
                         check_cap=args.check_cap, max_discovery_steps=args.max_discovery_steps),
                     sort_keys=True))


if __name__ == "__main__":
    main()
