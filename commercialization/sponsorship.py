"""Offline sponsorship close and repository resource budgets; no provider mutations."""
import argparse
import datetime as dt
import json
import re
from pathlib import Path

from commercialization.reconcile import money, reference

KINDS = ("receipt", "refund", "fee", "dispute_debit", "dispute_credit")
METRICS = ("gross_cents", "billed_cents", "cash_paid_cents", "runner_minutes")
CHANNEL = "github_sponsors"


def assess(data):
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("expected sponsorship schema v1")
    if data.get("currency") != "USD" or data.get("channel") != CHANNEL:
        raise ValueError("only USD GitHub sponsorships; no sales or charitable funds")
    mode = data["mode"]
    if mode not in {"synthetic", "operator_reported_actual"}:
        raise ValueError("invalid mode")
    period = data["period"]
    if not isinstance(period, str) or not re.fullmatch(r"\d{4}-\d{2}", period):
        raise ValueError("period must be YYYY-MM")
    dt.date.fromisoformat(period + "-01")
    for key in ("processor_statement_ref", "bank_statement_ref", "expense_review_ref",
                "coverage_ref", "budget_review_ref"):
        reference(data[key])
    if type(data["coverage_complete"]) is not bool:
        raise ValueError("coverage_complete must be boolean")
    totals = dict.fromkeys(KINDS, 0)
    seen = set()
    for row in data["entries"]:
        ident = reference(row["id"])
        if ident in seen:
            raise ValueError("duplicate sponsorship entry")
        seen.add(ident)
        if row["channel"] != CHANNEL or row["mode"] != mode:
            raise ValueError("mixed funding channels or evidence modes")
        if dt.date.fromisoformat(row["date"]).isoformat()[:7] != period:
            raise ValueError("entry outside reporting period")
        reference(row["evidence_ref"])
        kind = row["kind"]
        if kind not in totals:
            raise ValueError("unknown sponsorship entry kind")
        totals[kind] += money(row["amount_cents"])

    opening = money(data["opening_processor_cents"])
    closing = money(data["closing_processor_cents"])
    payouts = money(data["payouts_cents"])
    deposits = money(data["bank_deposits_cents"])
    transit_open = money(data["opening_in_transit_cents"])
    transit_close = money(data["closing_in_transit_cents"])
    net = totals["receipt"] - totals["refund"] - totals["fee"] - totals["dispute_debit"] + totals["dispute_credit"]
    processor_diff = closing - (opening + net - payouts)
    transit_diff = transit_close - (transit_open + payouts - deposits)
    other_expenses = money(data["other_research_cash_expenses_cents"])
    budgets = data["repository_budgets"]
    if not isinstance(budgets, dict) or not budgets:
        raise ValueError("explicit nonempty scope and budgets required")
    for name, limits in budgets.items():
        reference(name)
        if set(limits) != set(METRICS):
            raise ValueError("all four repository budget limits required")
        for v in limits.values():
            money(v)
    usage = {}
    blockers = []
    warnings = []
    aggregate = dict.fromkeys(METRICS + ("discount_cents",), 0)
    for row in data["repository_usage"]:
        name = reference(row["repository"])
        if name in usage:
            raise ValueError("duplicate repository usage")
        if row["mode"] != mode or row["period"] != period:
            raise ValueError("mixed usage mode or period")
        reference(row["evidence_ref"])
        values = {k: money(row[k]) for k in aggregate}
        if values["gross_cents"] - values["discount_cents"] != values["billed_cents"]:
            raise ValueError("gross minus included discounts must equal billed usage")
        limits = budgets.get(name)
        exceeded = []
        if limits is None:
            blockers.append("unbudgeted_repository:" + name)
        else:
            for k in METRICS:
                if values[k] > limits[k]:
                    exceeded.append(k)
                    blockers.append("budget_exceeded:" + name + ":" + k)
                elif limits[k] > 0 and values[k] * 5 >= limits[k] * 4:
                    warnings.append("budget_at_least_80_percent:" + name + ":" + k)
        usage[name] = {"usage": values, "limits": limits, "exceeded": exceeded}
        for k, v in values.items():
            aggregate[k] += v
    for name in sorted(set(budgets) - set(usage)):
        blockers.append("missing_usage:" + name)
    if not data["coverage_complete"]:
        blockers.append("scope_not_confirmed_complete")
    if processor_diff:
        blockers.append("processor_balance_mismatch")
    if transit_diff:
        blockers.append("payout_transit_mismatch")
    cash_expenses = aggregate["cash_paid_cents"] + other_expenses
    return {
        "period": period, "mode": mode, "currency": "USD", "channel": CHANNEL,
        "status": "SYNTHETIC_ONLY" if mode == "synthetic" else "OPERATOR_REPORTED_NOT_AUDITED",
        "sponsorship_totals_cents": totals, "net_processor_receipts_cents": net,
        "payouts_cents": payouts, "bank_deposits_cents": deposits,
        "processor_difference_cents": processor_diff, "transit_difference_cents": transit_diff,
        "repository_usage": usage, "resource_totals": aggregate,
        "other_research_cash_expenses_cents": other_expenses,
        "research_cash_expenses_cents": cash_expenses,
        "cash_after_reported_research_expenses_cents": deposits - cash_expenses,
        "blockers": blockers, "warnings": warnings, "policy_pass": not blockers,
        "publication_authorized": False, "distribution_authorized": False,
        "self_funding": "NOT_DEMONSTRATED",
        "note": "Only declared scope and operator-supplied evidence. Gross usage is not cash expense; payouts are transfers. No external records authenticated, portfolio completeness or solvency established, or budget enforced at GitHub.",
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
