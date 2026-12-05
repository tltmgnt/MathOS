"""Recovery-aware fixed policy selection on authored arithmetic instances.

No held-out generalization claim: the evaluation numerals are distinct but
share the calibration scaffold. The replacement is a separately checked
certificate for the same proposition, not autonomous invention of a theorem.
"""
import argparse
import json

from remetheon.memory.theorem_memory import _digest
from scripts.case_recovery_benchmark import ARMS, compare

CALIBRATION = ("calibration",)
EVALUATION = ("evaluation_a", "evaluation_b")


def _contract(report):
    return {k: report[k] for k in (
        "profile", "mode", "replacement", "check_cap_per_phase",
        "work_cap_per_phase", "step_cap_per_phase", "max_replays", "per_check_timeout")}


def summarize(reports, cases):
    if tuple(r["case"] for r in reports) != cases:
        raise ValueError("unexpected case split")
    common = _contract(reports[0])
    if not common["replacement"]:
        raise ValueError("replacement experiment required")
    scores = {arm: {"initial_successes": 0, "recovery_successes": 0,
                    "checker_calls": 0, "work_units": 0, "preserved_leaves": 0}
              for arm in ARMS}
    goals = set()
    for report in reports:
        if _contract(report) != common or report["goal"] in goals:
            raise ValueError("incompatible or duplicate observation")
        goals.add(report["goal"])
        runs = report["runs"]
        if tuple(r["arm"] for r in runs) != ARMS or len({r["initial"] for r in runs}) != 1:
            raise ValueError("unpaired observations")
        for run in runs:
            score = scores[run["arm"]]
            phases = [run["first"], run["after_withdrawal"]]
            for phase in phases:
                ok = phase["verified_success"]
                if type(ok) is not bool or ok != (phase["status"] == "kernel_checked"):
                    raise ValueError("inconsistent replay status")
                if ok and not phase.get("proof"):
                    raise ValueError("missing credited proof")
                for key, cap in (("checker_calls", "check_cap_per_phase"),
                                 ("charged_work_units", "work_cap_per_phase")):
                    if type(phase[key]) is not int or not 0 <= phase[key] <= common[cap]:
                        raise ValueError("resource contract violated")
                score["checker_calls"] += phase["checker_calls"]
                score["work_units"] += phase["charged_work_units"]
            recovered = phases[0]["verified_success"] and phases[1]["verified_success"]
            if run["recovered_verified_success"] is not recovered:
                raise ValueError("inconsistent recovery credit")
            score["initial_successes"] += int(phases[0]["verified_success"])
            score["recovery_successes"] += int(recovered)
            score["preserved_leaves"] += len(phases[1].get("preserved_leaf_paths") or [])
    return common, scores


def rank(scores):
    # Predeclared objective: recover first; initial success second;
    # lower total checker cost, then charged work and branch retention.
    return sorted(ARMS, key=lambda a: (
        -scores[a]["recovery_successes"], -scores[a]["initial_successes"],
        scores[a]["checker_calls"], scores[a]["work_units"],
        -scores[a]["preserved_leaves"], ARMS.index(a)))


def calibrate(reports):
    contract, scores = summarize(reports, CALIBRATION)
    policy = {"schema": "mathos.case-strategy-policy/v1", "contract": contract,
              "calibration": list(CALIBRATION), "goals": [r["goal"] for r in reports],
              "scores": scores, "chosen": rank(scores)[0]}
    return {**policy, "policy_id": _digest(policy)}


def evaluate(policy, reports):
    body = {k: v for k, v in policy.items() if k != "policy_id"}
    if (_digest(body) != policy["policy_id"] or
            policy["calibration"] != list(CALIBRATION) or
            policy["chosen"] != rank(policy["scores"])[0]):
        raise ValueError("invalid frozen policy")
    contract, scores = summarize(reports, EVALUATION)
    if contract != policy["contract"] or set(policy["goals"]) & {r["goal"] for r in reports}:
        raise ValueError("evaluation contract or goal leakage")
    best = rank(scores)[0]
    chosen = policy["chosen"]
    return {"chosen": chosen, "chosen_scores": scores[chosen],
            "all_scores": scores, "retrospective_best": best,
            "recovery_shortfall": scores[best]["recovery_successes"] -
                                  scores[chosen]["recovery_successes"],
            "generalization_certification": "NOT_CERTIFIED"}


def run(*, mode="preacquired", check_cap=256, work_cap=5_000_000, steps=32, timeout=30):
    def measure(case):
        return compare(case=case, mode=mode, replacement=True, check_cap=check_cap,
                       work_cap=work_cap, steps=steps, timeout=timeout)
    calibration = [measure(case) for case in CALIBRATION]
    policy = calibrate(calibration)
    evaluation = [measure(case) for case in EVALUATION]
    return {"schema": "mathos.case-strategy-selection/v1", "policy": policy,
            "summary": evaluate(policy, evaluation), "calibration_runs": calibration,
            "evaluation_runs": evaluation}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("preacquired", "library"), default="preacquired")
    parser.add_argument("--check-cap", type=int, default=256)
    args = parser.parse_args()
    print(json.dumps(run(mode=args.mode, check_cap=args.check_cap), sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
