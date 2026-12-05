"""Offline surplus planning; never transfers funds or authorizes distributions."""
import argparse
import datetime as dt
import json
from pathlib import Path

from commercialization.reconcile import money, reference
from commercialization.sustainability import assess

BUCKETS = ("retained_buffer", "research", "infrastructure", "customer_acquisition", "owner_compensation")


def propose(sustainability, policy):
    result = assess(sustainability)
    if policy.get("schema_version") != 1:
        raise ValueError("expected allocation schema v1")
    as_of = dt.date.fromisoformat(policy["as_of"])
    if as_of.isoformat() != result["as_of"]:
        raise ValueError("allocation and sustainability dates must match")
    weights = policy["weights_bps"]
    if set(weights) != set(BUCKETS) or sum(money(v) for v in weights.values()) != 10000:
        raise ValueError("exactly five nonnegative basis-point weights totaling 10000 required")
    if weights["retained_buffer"] < 2500:
        raise ValueError("at least 25 percent additional retention required")
    cap = money(policy["max_allocation_cents"])
    upcoming = money(policy["additional_commitments_cents"])
    current = money(policy["current_available_cash_cents"])
    already = money(policy["prior_reserved_allocations_cents"])
    reference(policy["cash_review_ref"])
    reference(policy["commitment_review_ref"])
    reference(policy["policy_review_ref"])
    # Use the lower of current and last reconciled cash, never new deposits.
    cash = min(current, result["available_cash_cents"])
    reserve = result["required_reserve_cents"]
    headroom = max(0, cash - reserve - upcoming - already)
    # Only allocate earned surplus during the window, not opening capital.
    distributions = sum(m["owner_distributions_cents"] for m in sustainability["months"])
    earned = max(0, result["three_month_operating_surplus_cents"] - distributions - already)
    envelope = min(headroom, earned, cap) if result["policy_pass"] else 0
    amounts = {k: envelope * weights[k] // 10000 for k in BUCKETS}
    amounts["retained_buffer"] += envelope - sum(amounts.values())
    blockers = list(result["blockers"])
    if cash < reserve + upcoming + already:
        blockers.append("insufficient_uncommitted_cash")
    if not envelope:
        blockers.append("no_discretionary_envelope")
    return {
        "mode": result["mode"],
        "as_of": as_of.isoformat(),
        "status": "SYNTHETIC_PLAN_ONLY" if result["mode"] == "synthetic" else "OPERATOR_REPORTED_PROPOSAL_ONLY",
        "protected_reserve_cents": reserve,
        "additional_commitments_cents": upcoming,
        "prior_reserved_allocations_cents": already,
        "uncommitted_cash_above_reserve_cents": headroom,
        "earned_surplus_limit_cents": earned,
        "proposed_envelope_cents": envelope,
        "proposed_buckets_cents": amounts,
        "proposed_discretionary_spend_cents": envelope - amounts["retained_buffer"],
        "blockers": blockers,
        "distribution_authorized": False,
        "transfers_performed": False,
        "note": "Operator-provided records are not independently authenticated. Proposal is not a spending authorization, investment recommendation or accounting determination.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sustainability", type=Path)
    p.add_argument("policy", type=Path)
    args = p.parse_args()
    print(json.dumps(propose(json.loads(args.sustainability.read_text(encoding="utf-8")),
                             json.loads(args.policy.read_text(encoding="utf-8"))), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
