"""Offline three-month self-funding gate. Evidence is operator supplied, not audited."""
import argparse
import datetime as dt
import json
from pathlib import Path

from commercialization.reconcile import CATEGORIES, money, reconcile, reference


def month_index(value):
    date = dt.date.fromisoformat(value + "-01")
    return date.year * 12 + date.month - 1


def assess(data):
    if data.get("schema_version") != 1:
        raise ValueError("expected sustainability schema v1")
    mode = data.get("mode")
    if mode not in {"synthetic", "operator_reported_actual"}:
        raise ValueError("invalid mode")
    as_of = dt.date.fromisoformat(data["as_of"])
    current = as_of.year * 12 + as_of.month - 1
    reserve_months = money(data["reserve_months"])
    if not 1 <= reserve_months <= 12:
        raise ValueError("reserve_months must be 1 to 12")
    reserve_floor = money(data["reserve_floor_cents"])
    if len(data["months"]) != 3:
        raise ValueError("exactly three completed consecutive months required")
    results = []
    blockers = []
    prior_cash = prior_processor = None
    seen = set()
    for i, item in enumerate(data["months"]):
        ledger = item["ledger"]
        result = reconcile(ledger)
        month = result["month"]
        if result["mode"] != mode:
            raise ValueError("mixed ledger modes")
        if month_index(month) != current - 3 + i:
            raise ValueError("use the three most recent completed calendar months")
        for entry in ledger["entries"]:
            ident = entry["id"]
            if ident in seen:
                raise ValueError("duplicate entry across months")
            seen.add(ident)
        for key in ("bank_statement_ref", "cost_review_ref", "acceptance_ref", "review_ref"):
            reference(item[key])
        opening = money(item["opening_available_cash_cents"])
        closing = money(item["closing_available_cash_cents"])
        deposits = money(item["bank_deposits_cents"])
        funding = money(item["external_funding_cents"])
        distributions = money(item["owner_distributions_cents"])
        obligations = money(item["unfunded_obligations_cents"])
        compute_cap = money(item["compute_budget_cents"])
        planned_revenue = money(item["planned_revenue_cents"])
        planned_cost = money(item["planned_cost_cents"])
        totals = result["totals_cents"]
        costs = sum(totals[k] for k in CATEGORIES)
        total_cost = costs + totals["fee"] + totals["refund"] + totals["dispute_debit"]
        cash_delta = deposits - costs
        expected_cash = opening + cash_delta + funding - distributions
        checks = {
            "processor_balanced": result["processor_balanced"],
            "processor_continuity": prior_processor is None or ledger["opening_processor_cents"] == prior_processor,
            "bank_deposits_match_payouts": deposits == result["payouts_cents"],
            "available_cash_balanced": closing == expected_cash,
            "cash_continuity": prior_cash is None or opening == prior_cash,
            "positive_operating_surplus": result["operating_surplus_after_reserve_cents"] > 0,
            "positive_cash_surplus": cash_delta > 0,
            "customer_receipts": totals["receipt"] > 0,
            "no_external_funding": funding == 0,
            "compute_within_budget": totals["compute"] <= compute_cap,
            "no_unfunded_obligations": obligations == 0,
        }
        blockers.extend(month + ":" + name for name, ok in checks.items() if not ok)
        results.append({
            "month": month, "checks": checks,
            "gross_receipts_cents": totals["receipt"],
            "costs_and_reserve_cents": total_cost,
            "operating_surplus_cents": result["operating_surplus_after_reserve_cents"],
            "cash_surplus_cents": cash_delta,
            "closing_available_cash_cents": closing,
            "revenue_variance_cents": totals["receipt"] - planned_revenue,
            "cost_variance_cents": total_cost - planned_cost,
            "compute_spend_cents": totals["compute"],
            "compute_budget_cents": compute_cap,
        })
        prior_cash = closing
        prior_processor = ledger["closing_processor_cents"]
    required = max(reserve_floor, reserve_months * max(r["costs_and_reserve_cents"] for r in results))
    available = results[-1]["closing_available_cash_cents"]
    if available < required:
        blockers.append("reserve_shortfall")
    policy_pass = not blockers
    return {
        "mode": mode, "as_of": as_of.isoformat(), "months": results,
        "three_month_receipts_cents": sum(r["gross_receipts_cents"] for r in results),
        "three_month_operating_surplus_cents": sum(r["operating_surplus_cents"] for r in results),
        "required_reserve_cents": required, "available_cash_cents": available,
        "cash_above_reserve_cents": max(0, available - required),
        "policy_pass": policy_pass, "blockers": blockers,
        "self_funding": ("SYNTHETIC_ONLY" if mode == "synthetic" else
                         "OPERATOR_REPORTED_CRITERIA_MET_NOT_AUDITED" if policy_pass else "NOT_DEMONSTRATED"),
        "distribution_authorized": False,
        "note": "Available cash excludes segregated reserves. Evidence references are not authenticated; no actual revenue, audit, solvency or distribution authorization is established by this tool.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    result = assess(json.loads(args.input.read_text(encoding="utf-8")))
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["policy_pass"] else 1)


if __name__ == "__main__":
    main()
