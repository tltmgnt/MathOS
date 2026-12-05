"""Evaluate an unchanged logic-calibrated policy on new arithmetic instances.

This is a prospective transfer experiment, not a representative sample of
arithmetic or evidence of general theorem-proving performance.
"""
import argparse
import json
from pathlib import Path

from remetheon.memory.theorem_memory import _digest
from scripts.contextual_strategy_source_evaluation import CROSS_DOMAIN_CASES
from scripts.resilience_cost_calibration import CONTRACT
from scripts.resilience_policy_regret import minimax
from scripts.resilience_prospective_policy import evaluate, freeze, grid


def transfer(reference):
    body = {k: v for k, v in reference.items() if k != "study_id"}
    if (reference.get("schema") != "mathos.resilience-prospective-policy/v1"
            or _digest(body) != reference["study_id"]
            or reference["status"] != "evaluated"):
        raise ValueError("invalid or incomplete prospective reference")
    policy = freeze(reference["calibration"])
    if (policy is None or policy != reference["policy"]
            or evaluate(policy, reference["calibration"], reference["evaluation"])
            != reference["summary"]):
        raise ValueError("reference policy or evaluation mismatch")
    contract = policy["contract"]
    options = dict(checker_weights=tuple(contract["checker_weights"]),
                   check_cap=contract["check_cap"], work_cap=contract["work_cap"],
                   timeout=contract["per_check_timeout"],
                   max_expansions=contract["max_expansions"],
                   missing_antecedent=True, allocation_comparison=True)
    old_goals = {c["goal"] for row in reference["calibration"] + reference["evaluation"]
                 for c in row["observations"]["cases"]}
    rows = grid(CROSS_DOMAIN_CASES, policy["budgets"], options)
    incomplete = []
    for row in rows:
        obs = row["observations"]
        if ({k: obs[k] for k in CONTRACT} != {**contract, "max_discovery_steps": row["budget"]}
                or {c["goal"] for c in obs["cases"]} & old_goals):
            raise ValueError("changed contract or overlapping evaluation goals")
        if any(s["complete"] != len(CROSS_DOMAIN_CASES) for s in row["scores"].values()):
            incomplete.append(row["budget"])
    chosen = policy["chosen_arm"]
    result = {"schema": "mathos.resilience-cross-domain/v1",
              "reference_study_id": reference["study_id"],
              "policy_id": policy["policy_id"], "chosen_arm": chosen,
              "cases": list(CROSS_DOMAIN_CASES), "budgets": policy["budgets"],
              "status": "incomplete" if incomplete else "evaluated",
              "incomplete_budgets": incomplete,
              "chosen_scores": [row["scores"][chosen] for row in rows],
              "retrospective_analysis": None if incomplete else minimax(rows),
              "observations": rows, "generalization_certification": "NOT_CERTIFIED"}
    return {**result, "transfer_id": _digest(result)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(transfer(json.loads(args.reference.read_text())), sort_keys=True))


if __name__ == "__main__":
    main()
