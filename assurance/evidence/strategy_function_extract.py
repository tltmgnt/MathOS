class Meter:
    """A shared allowance for checker calls and instrumented Budget.tick units."""

    def __init__(self, checker, tick, check_cap, work_cap):
        self.checker, self.original_tick = checker, tick
        self.check_cap, self.work_cap = check_cap, work_cap
        self.checks, self.work = 0, 0
        self.denied_checks, self.denied_work = 0, 0
        self.outcomes = Counter()
        self.checker_seconds = 0.0

    def check(self, graph, **kwargs):
        if self.checks >= self.check_cap:
            self.denied_checks += 1
            return {**obligation(graph), "status": "deferred",
                    "diagnostic": "benchmark shared checker allowance exhausted"}
        self.checks += 1
        begin = perf_counter()
        try:
            result = self.checker(graph, **kwargs)
            self.outcomes[result.get("status", "missing_status")] += 1
            return result
        finally:
            self.checker_seconds += perf_counter() - begin

    def tick(self, budget, amount=1):
        if type(amount) is not int or amount < 0:
            raise ValueError("invalid benchmark work charge")
        if self.work + amount > self.work_cap:
            self.denied_work += 1
            raise ResourceLimitError("benchmark shared measured-work allowance exhausted")
        self.work += amount
        return self.original_tick(budget, amount)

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

