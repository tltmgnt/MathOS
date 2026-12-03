"""Freeze a minimax policy on a calibration-only grid before new evaluation.

The evaluation declarations were not used by earlier resilience experiments.
They remain authored concrete instances, not a hidden independent corpus.
Every arm has a fresh matched baseline and separate resource caps.
"""
import argparse
import json

from remetheon.memory.theorem_memory import _digest
from scripts.contextual_strategy_source_evaluation import PROSPECTIVE_CASES, provenance
from scripts.resilience_cost_calibration import CALIBRATION, CONTRACT, DEFAULT_WEIGHTS, summarize
from scripts.resilience_policy_regret import minimax
from scripts.source_resilience_benchmark import run as benchmark

DEFAULT_CAPS = (2, 4, 8)


def grid(cases, caps, options):
    rows = []
    manifests = None
    for cap in caps:
        report = benchmark(cases=cases, max_discovery_steps=cap, **options)
        scores = summarize(report, cases)
        ids = [c["manifest_id"] for c in report["cases"]]
        if manifests is None:
            manifests = ids
        elif ids != manifests:
            raise ValueError("baseline changed across budgets")
        for case in report["cases"]:
            if case["sources"] != provenance(case["case"]):
                raise ValueError("source provenance mismatch")
        rows.append({"budget": cap, "scores": scores, "observations": report})
    return rows


def freeze(rows):
    if not rows:
        raise ValueError("empty calibration grid")
    budgets = [r["budget"] for r in rows]
    if budgets != sorted(set(budgets)) or any(type(n) is not int or n < 1 for n in budgets):
        raise ValueError("invalid budget grid")
    first = rows[0]["observations"]
    contract = {k: first[k] for k in CONTRACT if k != "max_discovery_steps"}
    manifests = [c["manifest_id"] for c in first["cases"]]
    for row in rows:
        obs = row["observations"]
        if ({k: obs[k] for k in CONTRACT} != {**contract, "max_discovery_steps": row["budget"]}
                or [c["manifest_id"] for c in obs["cases"]] != manifests
                or summarize(obs, CALIBRATION) != row["scores"]):
            raise ValueError("calibration grid mismatch")
        if any(s["complete"] != len(CALIBRATION) for s in row["scores"].values()):
            return None
    result = minimax(rows)
    body = {"version": "resilience-prospective-policy/v1",
            "budgets": budgets, "contract": contract,
            "calibration_cases": list(CALIBRATION), "evaluation_cases": list(PROSPECTIVE_CASES),
            "calibration_digest": _digest(rows),
            "shortlist": result["minimax_shortlist"],
            "chosen_arm": result["minimax_shortlist"][0]}
    return {**body, "policy_id": _digest(body)}


def evaluate(policy, calibration, rows):
    if freeze(calibration) != policy or policy is None:
        raise ValueError("invalid frozen policy")
    if [r["budget"] for r in rows] != policy["budgets"]:
        raise ValueError("changed evaluation budget grid")
    prior = {c["goal"] for r in calibration for c in r["observations"]["cases"]}
    manifests = None
    incomplete = []
    for row in rows:
        obs = row["observations"]
        ids = [c["manifest_id"] for c in obs["cases"]]
        if manifests is None:
            manifests = ids
        if (ids != manifests or {c["goal"] for c in obs["cases"]} & prior
                or {k: obs[k] for k in CONTRACT} != {
                    **policy["contract"], "max_discovery_steps": row["budget"]}
                or summarize(obs, PROSPECTIVE_CASES) != row["scores"]):
            raise ValueError("evaluation grid mismatch or overlapping goals")
        if any(c["sources"] != provenance(c["case"]) for c in obs["cases"]):
            raise ValueError("evaluation source mismatch")
        if any(s["complete"] != len(PROSPECTIVE_CASES) for s in row["scores"].values()):
            incomplete.append(row["budget"])
    result = None if incomplete else minimax(rows)
    return {"policy_id": policy["policy_id"], "chosen_arm": policy["chosen_arm"],
            "status": "incomplete" if incomplete else "evaluated",
            "incomplete_budgets": incomplete,
            "chosen_scores": [r["scores"][policy["chosen_arm"]] for r in rows],
            "retrospective_analysis": result,
            "generalization_certification": "NOT_CERTIFIED"}


def run(*, caps=DEFAULT_CAPS, checker_weights=DEFAULT_WEIGHTS, check_cap=512,
        work_cap=5_000_000, timeout=30):
    if (not isinstance(caps, (tuple, list)) or not caps or len(caps) > 8
            or any(type(n) is not int or n < 1 for n in caps) or len(set(caps)) != len(caps)):
        raise ValueError("invalid budget grid")
    caps = sorted(caps)
    options = dict(checker_weights=checker_weights, check_cap=check_cap, work_cap=work_cap,
                   timeout=timeout, max_expansions=1, missing_antecedent=True,
                   allocation_comparison=True)
    calibration = grid(CALIBRATION, caps, options)
    policy = freeze(calibration)
    # Never construct new evaluation instances before the policy is frozen.
    evaluation = [] if policy is None else grid(PROSPECTIVE_CASES, caps, options)
    body = {"schema": "mathos.resilience-prospective-policy/v1",
            "status": "calibration_incomplete" if policy is None else "evaluated",
            "policy": policy, "calibration": calibration, "evaluation": evaluation,
            "summary": None if policy is None else evaluate(policy, calibration, evaluation)}
    if body["summary"] is not None:
        body["status"] = body["summary"]["status"]
    return {**body, "study_id": _digest(body)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step-cap", type=int, action="append")
    parser.add_argument("--checker-weight", type=int, action="append")
    args = parser.parse_args()
    report = run(caps=tuple(args.step_cap or DEFAULT_CAPS),
                 checker_weights=tuple(args.checker_weight or DEFAULT_WEIGHTS))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
