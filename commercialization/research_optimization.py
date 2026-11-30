"""Bounded exact research portfolio proposals; never schedules or spends."""
import argparse
import json
from pathlib import Path

from commercialization.reconcile import money, reference
from commercialization.sponsorship import assess, METRICS, CHANNEL

MAX_TASKS = 16


def optimize(sponsorship, plan):
    r = assess(sponsorship)
    if type(plan.get("schema_version")) is not int or plan["schema_version"] != 1:
        raise ValueError("expected plan schema v1")
    if plan.get("channel") != CHANNEL or plan["period"] != r["period"] or plan["mode"] != r["mode"]:
        raise ValueError("plan must match sponsorship period, channel and mode")
    for k in ("cash_review_ref", "reserve_review_ref", "restrictions_review_ref", "priority_review_ref"):
        reference(plan[k])
    cash = money(plan["current_unrestricted_cash_cents"])
    reserve = money(plan["protected_reserve_cents"])
    obligations = money(plan["additional_commitments_cents"])
    cap = money(plan["max_incremental_cash_cents"])
    minute_cap = money(plan["max_incremental_runner_minutes"])
    remainder = max(0, r["cash_after_reported_research_expenses_cents"])
    # Only use reviewed unrestricted cash from this channel, and cap by the
    # reported period cash remainder. No assumptions about commercial funds.
    envelope = max(0, min(cash, remainder) - reserve - obligations)
    blockers = list(r["blockers"])
    if cash < reserve + obligations:
        blockers.append("protected_cash_shortfall")
    cash_limit = min(envelope, cap)
    raw = plan["tasks"]
    if not isinstance(raw, list) or len(raw) > MAX_TASKS:
        raise ValueError("at most 16 candidates")
    tasks = {}
    for t in raw:
        ident = reference(t["id"])
        if ident in tasks:
            raise ValueError("duplicate task id")
        repo = reference(t["repository"])
        if repo not in sponsorship["repository_budgets"]:
            raise ValueError("task repository outside reviewed budget scope")
        reference(t["review_ref"])
        score = money(t["value_points"])
        if not 1 <= score <= 100:
            raise ValueError("reviewed value must be an integer from 1 to 100")
        if type(t["reviewed"]) is not bool:
            raise ValueError("reviewed must be boolean")
        if set(t["cost"]) != set(METRICS):
            raise ValueError("all four incremental resource costs required")
        costs = {k: money(t["cost"][k]) for k in METRICS}
        # Do not budget on hoped-for future credits; assume gross equals billed
        # and reserve enough cash to cover the entire estimated gross cost.
        if costs["billed_cents"] != costs["gross_cents"] or costs["cash_paid_cents"] < costs["billed_cents"]:
            raise ValueError("incremental costs must assume no future discounts and cover billing")
        deps = t["requires"]
        if not isinstance(deps, list) or any(not isinstance(x, str) or not x for x in deps):
            raise ValueError("requires must be a list of task ids")
        if len(set(deps)) != len(deps):
            raise ValueError("duplicate dependency")
        group = t["exclusive_group"]
        if group is not None:
            reference(group)
        tasks[ident] = dict(t, cost=costs)
    for ident, t in tasks.items():
        if not set(t["requires"]) <= set(tasks):
            raise ValueError("unknown prerequisite")
    visiting, visited = set(), set()

    def visit(ident):
        if ident in visiting:
            raise ValueError("cyclic prerequisites")
        if ident in visited:
            return
        visiting.add(ident)
        for dep in tasks[ident]["requires"]:
            visit(dep)
        visiting.remove(ident)
        visited.add(ident)

    for ident in tasks:
        visit(ident)
    ids = sorted(tasks)
    headroom = {}
    for name, limits in sponsorship["repository_budgets"].items():
        item = r["repository_usage"].get(name)
        headroom[name] = None if item is None else {
            k: max(0, limits[k] - item["usage"][k]) for k in METRICS}
    best = ()
    best_score = 0
    best_cash = 0
    best_minutes = 0
    best_usage = {}
    evaluated = 0
    feasible = 0
    if not blockers:
        # At most 2**16 subsets. Objective: maximum reviewed points,
        # then minimum cash commitment, then runner minutes, then lexical ids.
        for mask in range(1 << len(ids)):
            chosen = tuple(x for i, x in enumerate(ids) if mask & (1 << i))
            evaluated += 1
            selected = set(chosen)
            groups = set()
            used = {}
            value = spend = minutes = 0
            valid = True
            for ident in chosen:
                task = tasks[ident]
                group = task["exclusive_group"]
                if not task["reviewed"] or not set(task["requires"]) <= selected or (group is not None and group in groups):
                    valid = False
                    break
                if group is not None:
                    groups.add(group)
                repo = task["repository"]
                u = used.setdefault(repo, dict.fromkeys(METRICS, 0))
                for k, v in task["cost"].items():
                    u[k] += v
                if headroom[repo] is None or any(u[k] > headroom[repo][k] for k in METRICS):
                    valid = False
                    break
                value += task["value_points"]
                spend += task["cost"]["cash_paid_cents"]
                minutes += task["cost"]["runner_minutes"]
                if spend > cash_limit or minutes > minute_cap:
                    valid = False
                    break
            if not valid:
                continue
            feasible += 1
            key = (-value, spend, minutes, chosen)
            if key < (-best_score, best_cash, best_minutes, best):
                best, best_score, best_cash, best_minutes, best_usage = chosen, value, spend, minutes, used
    alternatives = [
        {"id": ident, "reason": "not_reviewed" if not tasks[ident]["reviewed"] else
         "baseline_blocked" if blockers else "alternative_to_selected" if tasks[ident]["exclusive_group"] is not None and
         any(tasks[x]["exclusive_group"] == tasks[ident]["exclusive_group"] for x in best)
         else "not_selected_under_constraints"}
        for ident in ids if ident not in best
    ]
    return {
        "mode": r["mode"], "period": r["period"], "channel": CHANNEL,
        "status": "BLOCKED" if blockers else "SYNTHETIC_PROPOSAL_ONLY" if r["mode"] == "synthetic" else "OPERATOR_REPORTED_PROPOSAL_NOT_AUDITED",
        "protected_reserve_cents": reserve, "additional_commitments_cents": obligations,
        "cash_envelope_cents": cash_limit, "runner_minute_cap": minute_cap,
        "selected_ids": list(best), "deferred": alternatives, "value_points": best_score,
        "proposed_cash_cents": best_cash, "proposed_runner_minutes": best_minutes,
        "unallocated_envelope_cents": cash_limit - best_cash,
        "remaining_cash_after_proposal_cents": cash - best_cash,
        "repository_headroom_before": headroom, "proposed_repository_usage": best_usage,
        "subsets_evaluated": evaluated, "feasible_subsets": feasible,
        "blockers": blockers, "warnings": r["warnings"],
        "spending_authorized": False, "jobs_scheduled": False, "transfers_performed": False,
        "self_funding": "NOT_DEMONSTRATED",
        "note": "Exact only for the finite supplied candidate set and declared estimates. Scores are operator judgments, not scientific merit or returns. Reserve and commitments are supplied, not authenticated. No provider settings changed, savings measured, or budget enforced.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sponsorship", type=Path)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))
    result = optimize(load(args.sponsorship), load(args.plan))
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(1 if result["blockers"] else 0)


if __name__ == "__main__":
    main()
