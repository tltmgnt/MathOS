"""Retrospective minimax ordinal regret on a fixed budget-transfer study.

All candidate policies are compared on identical complete observations.
Ties use objective vectors, not policy names. This analysis uses evaluation
cases already observed, so its shortlist is exploratory, not a new held-out
selection or evidence of deployment performance.
"""
import argparse
import json
from pathlib import Path

from remetheon.memory.theorem_memory import _digest
from scripts.resilience_cost_calibration import (
    CONTRACT, EVALUATION, calibrate, evaluate, summarize,
)


def objective(score):
    return (-score["complete"], -score["survival"], -score["resilience"],
            score["checks"], score["work"])


def minimax(rows):
    """Ordinal loss = number of distinct strictly better objective vectors."""
    if not rows or not rows[0]["scores"]:
        raise ValueError("empty regret grid")
    arms = sorted(rows[0]["scores"])
    losses = {a: [] for a in arms}
    gaps = {a: [] for a in arms}
    for row in rows:
        scores = row["scores"]
        if sorted(scores) != arms:
            raise ValueError("unequal candidate sets")
        vectors = {a: objective(scores[a]) for a in arms}
        levels = sorted(set(vectors.values()))
        best = levels[0]
        for arm in arms:
            v = vectors[arm]
            losses[arm].append(levels.index(v))
            # Expenditure differences are only reported when quality matches.
            gaps[arm].append({"quality_matched": v[:3] == best[:3],
                              "checker_gap": v[3] - best[3] if v[:3] == best[:3] else None,
                              "work_gap": v[4] - best[4] if v[:3] == best[:3] else None})
    totals = {a: {"ordinal_regret": losses[a], "worst": max(losses[a]),
                  "sum": sum(losses[a]), "gaps": gaps[a]} for a in arms}
    optimum = min((v["worst"], v["sum"]) for v in totals.values())
    shortlist = [a for a in arms if (totals[a]["worst"], totals[a]["sum"]) == optimum]
    return {"policies": totals, "minimax_shortlist": shortlist,
            "selection_objective": "minimize_worst_then_sum_ordinal_regret"}


def analyze(reference, study):
    policy = calibrate(reference["calibration_runs"])
    if (reference.get("schema") != "mathos.resilience-cost-calibration/v1"
            or policy != reference["policy"]
            or evaluate(policy, reference["evaluation_runs"]) != reference["summary"]):
        raise ValueError("invalid reference report")
    contract = policy["contract"]
    if any(s["complete"] != len(policy["calibration"]) for s in policy["scores"].values()):
        raise ValueError("incomplete reference calibration")
    body = {k: v for k, v in study.items() if k != "study_id"}
    manifests = [c["manifest_id"] for c in reference["evaluation_runs"]["cases"]]
    if (study.get("schema") != "mathos.resilience-budget-stability/v1"
            or _digest(body) != study["study_id"]
            or study["reference_report_digest"] != _digest(reference)
            or study["reference_policy_id"] != policy["policy_id"]
            or study["reference_contract"] != contract
            or study["frozen_arm"] != policy["chosen_arm"]
            or study["frozen_weight"] != policy["chosen_weight"]
            or study["reference_manifests"] != manifests):
        raise ValueError("invalid budget-study binding")
    rows, incomplete, seen = [], [], set()
    for row in study["results"]:
        steps = row["max_discovery_steps"]
        if type(steps) is not int or steps < 1 or steps in seen:
            raise ValueError("invalid budget grid")
        seen.add(steps)
        obs = row["observations"]
        expected = {**contract, "max_discovery_steps": steps}
        if ({k: obs[k] for k in CONTRACT} != expected
                or [c["manifest_id"] for c in obs["cases"]] != manifests
                or (steps == contract["max_discovery_steps"]
                    and obs != reference["evaluation_runs"])):
            raise ValueError("budget observation mismatch")
        scores = summarize(obs, EVALUATION)
        complete = all(s["complete"] == len(EVALUATION) for s in scores.values())
        if (scores != row["all_arm_scores"] or complete != row["all_observations_complete"]
                or row["frozen_arm"] != policy["chosen_arm"]
                or row["frozen_scores"] != scores[policy["chosen_arm"]]):
            raise ValueError("budget summary mismatch")
        if not complete:
            incomplete.append(steps)
        rows.append({"budget": steps, "scores": scores})
    if not rows:
        raise ValueError("empty budget study")
    rows.sort(key=lambda r: r["budget"])
    result = None if incomplete else minimax(rows)
    out = {"schema": "mathos.resilience-policy-regret/v1",
           "study_id": study["study_id"], "reference_policy_id": policy["policy_id"],
           "frozen_arm": policy["chosen_arm"], "budgets": [r["budget"] for r in rows],
           "incomplete_budgets": sorted(incomplete),
           "status": "incomplete" if incomplete else "evaluated",
           "retrospective_analysis": result,
           "generalization_certification": "NOT_CERTIFIED"}
    return {**out, "analysis_id": _digest(out)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--study", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(json.loads(args.reference.read_text()),
                             json.loads(args.study.read_text())), sort_keys=True))


if __name__ == "__main__":
    main()
