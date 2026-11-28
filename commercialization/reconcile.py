"""Offline monthly operator reconciliation. No provider API or money movement."""
import argparse
import datetime as dt
import json
import re
from pathlib import Path

CATEGORIES = {"labor", "compute", "overhead", "other", "tax_reserve"}
KINDS = {"receipt", "refund", "fee", "dispute_debit", "dispute_credit"} | CATEGORIES


def money(value):
    if type(value) is not int or value < 0:
        raise ValueError("amount must be nonnegative integer cents")
    return value


def reference(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("nonempty evidence reference required")
    return value


def reconcile(data):
    if data.get("schema_version") != 1 or data.get("currency") != "USD":
        raise ValueError("expected schema v1 and USD")
    mode = data.get("mode")
    if mode not in {"synthetic", "operator_reported_actual"}:
        raise ValueError("invalid ledger mode")
    month = data["month"]
    if not isinstance(month, str) or not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError("month must be YYYY-MM")
    dt.date.fromisoformat(month + "-01")
    reference(data["statement_ref"])
    opening = money(data["opening_processor_cents"])
    closing = money(data["closing_processor_cents"])
    payouts = money(data["payouts_cents"])
    totals = dict.fromkeys(sorted(KINDS), 0)
    seen = set()
    for row in data["entries"]:
        ident = reference(row["id"])
        if ident in seen:
            raise ValueError("duplicate ledger entry")
        seen.add(ident)
        reference(row["evidence_ref"])
        if row["mode"] != mode:
            raise ValueError("mixed test and actual entries")
        date = dt.date.fromisoformat(row["date"])
        if date.isoformat()[:7] != month:
            raise ValueError("entry outside period")
        kind = row["kind"]
        if kind not in KINDS:
            raise ValueError("unknown entry kind")
        totals[kind] += money(row["amount_cents"])
    processor_net = (totals["receipt"] - totals["refund"] - totals["fee"]
                     - totals["dispute_debit"] + totals["dispute_credit"])
    expected_closing = opening + processor_net - payouts
    processor_difference = closing - expected_closing
    costs = sum(totals[k] for k in CATEGORIES)
    return {
        "month": month,
        "mode": mode,
        "currency": "USD",
        "totals_cents": totals,
        "processor_net_cents": processor_net,
        "processor_difference_cents": processor_difference,
        "processor_balanced": processor_difference == 0,
        "payouts_cents": payouts,
        "operating_surplus_after_reserve_cents": processor_net - costs,
        "bank_cash_surplus_after_reserve_cents": payouts - costs,
        "status": "SYNTHETIC_ONLY" if mode == "synthetic" else "OPERATOR_REPORTED_NOT_VERIFIED",
        "self_funding": "NOT_DEMONSTRATED",
        "note": "Payouts are transfers, not additional revenue. Balance matching does not authenticate evidence. Independently reconcile bank deposits, liabilities and all costs; this is not an accounting statement.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    result = reconcile(json.loads(args.input.read_text(encoding="utf-8")))
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["processor_balanced"] else 1)


if __name__ == "__main__":
    main()
