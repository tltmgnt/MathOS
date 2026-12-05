"""Validate a complete calibration report and emit an auditable receipt.

The digest binds an observation, not an independently authenticated kernel
certificate. Only a trusted pinned-Lean execution produces actual evidence.
"""
import argparse
import json
import re
from pathlib import Path

from remetheon.memory.theorem_memory import _digest
from scripts.resilience_cost_calibration import (
    CALIBRATION, EVALUATION, DEFAULT_WEIGHTS, calibrate, evaluate,
)


def receipt(report, *, commit, lean_version):
    if (not re.fullmatch(r"[0-9a-f]{40}", commit)
            or not lean_version.startswith("Lean (version 4.14.0,")
            or report["schema"] != "mathos.resilience-cost-calibration/v1"):
        raise ValueError("invalid source, toolchain or report identity")
    calibration, heldout = report["calibration_runs"], report["evaluation_runs"]
    policy = calibrate(calibration)
    if policy != report["policy"] or evaluate(policy, heldout) != report["summary"]:
        raise ValueError("report policy or evaluation mismatch")
    contract = policy["contract"]
    if (contract["checker_weights"] != list(DEFAULT_WEIGHTS)
            or contract["check_cap"] != 512 or contract["work_cap"] != 5_000_000
            or contract["max_discovery_steps"] != 8 or contract["max_expansions"] != 1
            or contract["per_check_timeout"] != 30):
        raise ValueError("unexpected full calibration resource contract")
    for scores, count in ((policy["scores"], len(CALIBRATION)),
                          (report["summary"]["all_arm_scores"], len(EVALUATION))):
        if any(s["complete"] != count for s in scores.values()):
            raise ValueError("full calibration contains incomplete observations")
    case_summaries = []
    for split, observations in (("calibration", calibration), ("evaluation", heldout)):
        for case in observations["cases"]:
            case_summaries.append({"split": split, "case": case["case"],
                "manifest_id": case["manifest_id"],
                "arms": [{"arm": a["arm"], "rho": a["before_withdrawal"]["minimum_withdrawal_count"],
                          "survived": a["survived_withdrawal"],
                          "checks": a["checker_calls"], "work": a["charged_work_units"]}
                         for a in case["runs"]]})
    body = {"schema": "mathos.resilience-calibration-receipt/v1", "commit": commit,
            "lean_version": lean_version, "report_digest": _digest(report),
            "policy_id": policy["policy_id"], "contract": contract,
            "chosen_arm": policy["chosen_arm"], "chosen_weight": policy["chosen_weight"],
            "calibration_scores": policy["scores"], "evaluation": report["summary"],
            "cases": case_summaries, "certification": "NOT_CERTIFIED"}
    return {**body, "receipt_id": _digest(body)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--lean-version", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = receipt(json.loads(args.report.read_text()), commit=args.commit,
                     lean_version=args.lean_version)
    args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print("FULL_RESILIENCE_CALIBRATION " + json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
