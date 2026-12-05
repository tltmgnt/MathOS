"""Budget-specific strategy selection with a frozen synthetic evaluation split.

No timings enter the selector. Cases are authored regression fixtures, not
independently sourced mathematical benchmarks. Only the Init backend is used.
Run sequentially: python -m scripts.contextual_strategy_evaluation
"""
import argparse
import json

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.proof_discovery import _arrow
from remetheon.memory.theorem_memory import TheoremMemory, _append, _digest
from scripts.contextual_strategy_benchmark import ARMS, FALSE, TRUE, compare, eq, fixture, graph, rule


CALIBRATION = ("local_only", "redundant_chain")
EVALUATION = ("alternative_chains", "unresolved", "boolean_bridge", "logical_projection")


def binary(op, a, b):
    nodes = []
    left, right = _append(nodes, a), _append(nodes, b)
    nodes.append({"op": op, "left": left, "right": right})
    return {"nodes": nodes, "root": len(nodes)-1}


def bool_equality():
    return graph({"op": "const", "name": "Bool.true"}, {"op": "eq", "left": 0, "right": 0})


def eval_fixture(mem, name):
    if name in ("local_only", "redundant_chain", "alternative_chains", "unresolved"):
        return fixture(mem, name)
    if name == "logical_projection":
        # Goal True / (False -> False) is reachable using a record
        # for the implication; another record is unnecessary.
        identity = _arrow(FALSE, FALSE)
        term = graph({"op": "const", "name": "False"}, {"op": "var", "binder": 0},
                     {"op": "lambda", "binder": 0, "domain": 0, "body": 1})
        rid = mem.admit(identity, {"kind": "term", "term": term})
        target = binary("and", TRUE, identity)
        return ContextualDiscovery(mem, [], target), [rule(mem, TRUE, 43), rid]
    if name == "boolean_bridge":
        # A closed equality of Booleans, reached through two implications.
        boolean = bool_equality()
        nodes = [{"op": "const", "name": "False"},
                 {"op": "const", "name": "Eq.refl"},
                 {"op": "const", "name": "Bool.true"},
                 {"op": "app", "fn": 1, "args": [2]},
                 {"op": "lambda", "binder": 0, "domain": 0, "body": 3}]
        rid = mem.admit(_arrow(FALSE, boolean), {"kind": "term", "term": {
            "nodes": nodes, "root": len(nodes)-1}})
        return ContextualDiscovery(mem, [FALSE], eq(37)), [
            rule(mem, TRUE, 44), rid, rule(mem, boolean, 37)]
    raise ValueError("unknown evaluation case")


def measure_case(name, *, check_cap, work_cap, timeout=30, arms=ARMS):
    mem = TheoremMemory(":memory:", timeout=timeout)
    try:
        ctx, records = eval_fixture(mem, name)
        report = compare(ctx, records, check_cap=check_cap, work_cap=work_cap, arms=arms)
        return {"case": name, **report}
    finally:
        mem.close()


def summarize(reports):
    """Require complete paired observations with one common resource contract."""
    if not reports:
        raise ValueError("empty strategy observations")
    def contract(r):
        return (r["profile"], r["check_cap"], r["work_cap"], r["phase_limits"],
                r["max_replays"], r["per_check_timeout"])
    common = contract(reports[0])
    scores = {arm: {"successes": 0, "checker_calls": 0, "work": 0,
                    "successful_direct_records": 0} for arm in ARMS}
    cases = set()
    for report in reports:
        if report["case"] in cases or contract(report) != common:
            raise ValueError("duplicate case or incompatible benchmark contract")
        cases.add(report["case"])
        runs = report["runs"]
        if len(runs) != len(ARMS) or {r["arm"] for r in runs} != set(ARMS):
            raise ValueError("incomplete paired strategy observations")
        for run in runs:
            if (run["baseline"] != report["baseline"] or run["goal"] != report["goal"]
                    or type(run["verified_success"]) is not bool):
                raise ValueError("inconsistent paired observation")
            checks, work = run["checker_calls"], run["charged_work_units"]
            if (type(checks) is not int or not 0 <= checks <= report["check_cap"]
                    or type(work) is not int or not 0 <= work <= report["work_cap"]):
                raise ValueError("invalid recorded resource usage")
            ok = run["verified_success"]
            direct = run["direct_selected_records"]
            if ok != (run["final_replay"] == "kernel_checked") or (
                    ok and (type(direct) is not int or direct < 0 or run["proof"] is None)):
                raise ValueError("inconsistent recorded success")
            score = scores[run["arm"]]
            score["successes"] += int(ok)
            score["checker_calls"] += checks
            score["work"] += work
            if ok:
                score["successful_direct_records"] += direct
    return scores


def rank(scores):
    """Predeclared lexicographic objective: success, direct support, checks, work."""
    return sorted(ARMS, key=lambda arm: (
        -scores[arm]["successes"], scores[arm]["successful_direct_records"],
        scores[arm]["checker_calls"], scores[arm]["work"], ARMS.index(arm)))


def calibrate(reports):
    if tuple(r["case"] for r in reports) != CALIBRATION:
        raise ValueError("expected the fixed calibration split in declared order")
    scores = summarize(reports)
    r = reports[0]
    policy = {"version": "success-support-check-work/v1", "calibration": list(CALIBRATION),
              "check_cap": r["check_cap"], "work_cap": r["work_cap"],
              "profile": r["profile"], "phase_limits": r["phase_limits"],
              "max_replays": r["max_replays"], "per_check_timeout": r["per_check_timeout"],
              "chosen": rank(scores)[0], "scores": scores}
    return {**policy, "policy_id": _digest(policy)}


def evaluate(policy, reports):
    # Evaluate the frozen choice against paired alternatives; no retuning.
    body = {k: v for k, v in policy.items() if k != "policy_id"}
    if (_digest(body) != policy["policy_id"] or policy["calibration"] != list(CALIBRATION)
            or policy["chosen"] != rank(policy["scores"])[0]
            or tuple(r["case"] for r in reports) != EVALUATION):
        raise ValueError("invalid policy or evaluation split")
    for report in reports:
        for k in ("check_cap", "work_cap", "profile", "phase_limits", "max_replays", "per_check_timeout"):
            if report[k] != policy[k]:
                raise ValueError("evaluation resource contract differs from calibration")
    scores = summarize(reports)
    chosen = policy["chosen"]
    # The best fixed evaluation arm is a retrospective comparator only.
    best = rank(scores)[0]
    return {"policy_id": policy["policy_id"], "chosen": chosen,
            "chosen_scores": scores[chosen], "all_arm_scores": scores,
            "retrospective_best_fixed_arm": best,
            "success_shortfall": scores[best]["successes"] - scores[chosen]["successes"],
            "cases": list(EVALUATION), "corpus": "disjoint_authored_synthetic_cases",
            "generalization_certification": "NOT_CERTIFIED"}


def run(*, check_cap=128, work_cap=5_000_000, timeout=30):
    calibration = [measure_case(name, check_cap=check_cap, work_cap=work_cap, timeout=timeout)
                   for name in CALIBRATION]
    policy = calibrate(calibration)
    # Policy is frozen before any evaluation arm runs.
    evaluation = [measure_case(name, check_cap=check_cap, work_cap=work_cap, timeout=timeout)
                  for name in EVALUATION]
    return {"schema": "mathos.contextual-strategy-evaluation/v1", "policy": policy,
            "summary": evaluate(policy, evaluation), "calibration_runs": calibration,
            "evaluation_runs": evaluation}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-cap", type=int, action="append")
    parser.add_argument("--work-cap", type=int, default=5_000_000)
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    for cap in args.check_cap or [32, 128]:
        print(json.dumps(run(check_cap=cap, work_cap=args.work_cap, timeout=args.timeout),
                         sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
