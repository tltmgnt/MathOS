"""Finite empirical strategy sensitivity; not a theorem or risk model.

Gate policies by completed cases and withdrawal survival, then minimize
worst regret across fixed caller-declared priorities. Calibration and
evaluation are separate authored source-derived instances.
"""
import argparse
from fractions import Fraction
import json

from mathos.memory.theorem_memory import _digest, _id
from scripts.source_resilience_benchmark import run as benchmark

CALIBRATION = ("and_imp_left", "and_imp")
EVALUATION = ("or_comm_forward", "nat_add_identities")
PRIORITIES = {"resilience": (4, 1, 1), "checker": (1, 4, 1),
              "work": (1, 1, 4), "balanced": (1, 1, 1)}
ARMS = {
    "mathos.source-resilience-benchmark/v2": (
        "first_proof", "resilience_expansion", "multistep_expansion"),
    "mathos.source-resilience-benchmark/v3": (
        "sequential_allocation", "adaptive_allocation"),
    "mathos.source-resilience-benchmark/v4": (
        "sequential_allocation", "adaptive_allocation", "pareto_allocation"),
}
CONTRACT = ("schema", "upstream_commit", "check_cap", "work_cap",
            "max_expansions", "max_discovery_steps", "per_check_timeout")


def _priorities(priorities):
    if type(priorities) is not dict or not 1 <= len(priorities) <= 32:
        raise ValueError("expected bounded nonempty priority dictionary")
    result = {}
    for name, weights in sorted(priorities.items()):
        if (type(name) is not str or not name or type(weights) not in (tuple, list)
                or len(weights) != 3 or any(type(w) is not int or not 0 <= w <= 1000
                                            for w in weights) or not any(weights)):
            raise ValueError("invalid priority weights")
        result[name] = list(weights)
    return result


def _contract(report):
    schema = report["schema"]
    if schema not in ARMS or report["missing_antecedent"] is not True:
        raise ValueError("unsupported paired report")
    if schema.endswith("/v4") and report.get("pareto_comparison") is not True:
        raise ValueError("expected Pareto v4 rather than cost-grid v4")
    for key in ("check_cap", "work_cap", "max_expansions", "max_discovery_steps"):
        if type(report[key]) is not int or report[key] < 1:
            raise ValueError("invalid benchmark allowance")
    return {key: report[key] for key in CONTRACT}


def summarize(report, expected_cases, priorities=PRIORITIES):
    priorities = _priorities(priorities)
    contract = _contract(report)
    arms = ARMS[contract["schema"]]
    cases = report["cases"]
    if (not expected_cases or len(expected_cases) > 32
            or tuple(c["case"] for c in cases) != tuple(expected_cases)
            or len(set(expected_cases)) != len(expected_cases)):
        raise ValueError("invalid case split")
    scores = {a: {"complete": 0, "survival": 0, "checks": 0, "work": 0,
                  "utility": {p: Fraction(0) for p in priorities}} for a in arms}
    goals = set()
    for case in cases:
        if case["status"] != "evaluated" or tuple(a["arm"] for a in case["runs"]) != arms:
            raise ValueError("missing paired observations")
        manifest = {k: v for k, v in case.items() if k not in ("runs", "status", "manifest_id")}
        if _digest(manifest) != case["manifest_id"] or case["goal"] in goals:
            raise ValueError("changed manifest or duplicate goal")
        _id(case["goal"])
        goals.add(case["goal"])
        checked_ids = set()
        for arm in case["runs"]:
            if arm["baseline"] != case["baseline"] or arm["goal"] != case["goal"]:
                raise ValueError("unmatched arm")
            checks, work = arm["checker_calls"], arm["charged_work_units"]
            if (type(checks) is not int or not 0 <= checks <= contract["check_cap"]
                    or type(work) is not int or not 0 <= work <= contract["work_cap"]):
                raise ValueError("invalid resource observation")
            if arm["first_status"] == "kernel_checked":
                _id(arm["first_proof"])
                checked_ids.add(arm["first_proof"])
            complete = (arm["first_status"] == "kernel_checked"
                        and arm["evaluation_failure"] is None
                        and arm["before_withdrawal"] is not None
                        and arm["after_withdrawal"] is not None
                        and type(arm["survived_withdrawal"]) is bool)
            score = scores[arm["arm"]]
            score["checks"] += checks
            score["work"] += work
            rho = 0
            if complete:
                before, after = arm["before_withdrawal"], arm["after_withdrawal"]
                rho, routes, surviving = (before["minimum_withdrawal_count"],
                                         before["routes"], after["routes"])
                if (type(rho) is not int or type(routes) is not int or not 1 <= rho <= routes
                        or type(surviving) is not int or not 0 <= surviving <= routes
                        or bool(surviving) != arm["survived_withdrawal"]):
                    raise ValueError("inconsistent withdrawal observations")
                score["complete"] += 1
                score["survival"] += int(arm["survived_withdrawal"])
            # A fixed bounded monotone resilience transform. All costs are
            # normalized by the predeclared allowances, never by evaluation data.
            for p, (r, c, w) in priorities.items():
                score["utility"][p] += (r * Fraction(rho, 1 + rho)
                    - c * Fraction(checks, contract["check_cap"])
                    - w * Fraction(work, contract["work_cap"]))
        if len(checked_ids) > 1:
            raise ValueError("different first proof in paired arms")
    return contract, goals, scores


def _rank(scores):
    # Completion and survival are hard lexicographic gates, not tradeable
    # against resource savings. Regret is relative to gate-eligible arms.
    gate = max((s["complete"], s["survival"]) for s in scores.values())
    eligible = sorted(a for a, s in scores.items() if (s["complete"], s["survival"]) == gate)
    names = tuple(scores[eligible[0]]["utility"])
    best = {p: max(scores[a]["utility"][p] for a in eligible) for p in names}
    regrets = {a: {p: best[p] - scores[a]["utility"][p] for p in names} for a in eligible}
    chosen = min(eligible, key=lambda a: (max(regrets[a].values()),
                                          sum(regrets[a].values()), a))
    return chosen, eligible, regrets


def _serial(scores):
    return {a: {**s, "utility": {p: str(v) for p, v in s["utility"].items()}}
            for a, s in scores.items()}


def _regret_serial(regrets):
    return {a: {p: str(v) for p, v in r.items()} for a, r in regrets.items()}


def calibrate(report, priorities=PRIORITIES):
    priorities = _priorities(priorities)
    contract, goals, scores = summarize(report, CALIBRATION, priorities)
    chosen, eligible, regrets = _rank(scores)
    body = {"schema": "mathos.resilience-robust-policy/v1", "contract": contract,
            "priorities": priorities, "calibration_goals": sorted(goals),
            "calibration_digest": _digest(report), "chosen": chosen,
            "eligible": eligible, "scores": _serial(scores), "regrets": _regret_serial(regrets)}
    return {**body, "policy_id": _digest(body)}


def evaluate(policy, calibration, report):
    # Recompute the frozen policy from the original calibration evidence.
    if policy != calibrate(calibration, policy["priorities"]):
        raise ValueError("changed calibration or policy")
    contract, goals, scores = summarize(report, EVALUATION, policy["priorities"])
    if contract != policy["contract"] or goals & set(policy["calibration_goals"]):
        raise ValueError("changed allowances or overlapping calibration goal")
    best, eligible, regrets = _rank(scores)
    chosen = policy["chosen"]
    return {"policy_id": policy["policy_id"], "chosen": chosen,
            "retrospective_best": best, "eligible": eligible, "scores": _serial(scores),
            "regrets": _regret_serial(regrets),
            "chosen_passes_evaluation_gate": chosen in eligible,
            "chosen_worst_regret": (str(max(regrets[chosen].values()))
                                     if chosen in eligible else None),
            "generalization_certification": "NOT_CERTIFIED"}


def run(*, check_cap=512, work_cap=5_000_000, max_expansions=2,
        max_discovery_steps=8, timeout=30, priorities=PRIORITIES):
    options = dict(check_cap=check_cap, work_cap=work_cap, max_expansions=max_expansions,
                   max_discovery_steps=max_discovery_steps, timeout=timeout,
                   missing_antecedent=True)
    calibration = benchmark(cases=CALIBRATION, **options)
    policy = calibrate(calibration, priorities)
    evaluation = benchmark(cases=EVALUATION, **options)
    return {"schema": "mathos.resilience-robust-evaluation/v1", "policy": policy,
            "summary": evaluate(policy, calibration, evaluation),
            "calibration_runs": calibration, "evaluation_runs": evaluation}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-cap", type=int, default=512)
    parser.add_argument("--max-discovery-steps", type=int, default=8)
    args = parser.parse_args()
    print(json.dumps(run(check_cap=args.check_cap,
                         max_discovery_steps=args.max_discovery_steps), sort_keys=True))


if __name__ == "__main__":
    main()
