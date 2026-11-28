"""Offline opportunity funnel summary. No outreach, customer storage or payment API."""
import argparse
import datetime as dt
import json
from pathlib import Path

STAGES = ("prospect", "qualified", "proposal", "signed", "paid", "accepted")
OBLIGATIONS = {
    "qualified": ("fit_ref",),
    "proposal": ("scope_ref",),
    "signed": ("agreement_ref",),
    "paid": ("payment_ref",),
    "accepted": ("acceptance_ref",),
}


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("nonempty text required")
    return value


def cents(value):
    if type(value) is not int or value < 0:
        raise ValueError("nonnegative integer cents required")
    return value


def summarize(data):
    if data.get("schema_version") != 1 or data.get("currency") != "USD":
        raise ValueError("expected schema v1, USD")
    mode = data.get("mode")
    if mode not in {"synthetic", "operator_reported"}:
        raise ValueError("invalid mode")
    as_of = dt.date.fromisoformat(data["as_of"])
    counts = dict.fromkeys((*STAGES, "lost"), 0)
    values = dict.fromkeys(counts, 0)
    ids = set()
    due = []
    reached = dict.fromkeys(STAGES, 0)
    for row in data["opportunities"]:
        ident = text(row["id"])
        if ident in ids:
            raise ValueError("duplicate opportunity")
        ids.add(ident)
        if row["mode"] != mode:
            raise ValueError("mixed synthetic and operator records")
        stage = row["stage"]
        if stage not in counts:
            raise ValueError("invalid stage")
        amount = cents(row["quoted_cents"])
        refs = row["evidence"]
        if stage == "lost":
            text(refs.get("loss_ref"))
        else:
            idx = STAGES.index(stage)
            for prior in STAGES[:idx + 1]:
                reached[prior] += 1
                for field in OBLIGATIONS.get(prior, ()):
                    text(refs.get(field))
            if stage not in {"paid", "accepted"}:
                deadline = dt.date.fromisoformat(row["next_action_date"])
                text(row["next_action"])
                if deadline <= as_of:
                    due.append(ident)
        counts[stage] += 1
        values[stage] += amount
    return {
        "mode": mode, "as_of": as_of.isoformat(), "stage_counts": counts,
        "reached_by_current_active_stage": reached,
        "stage_quoted_value_cents": values,
        "open_pipeline_quote_cents": sum(values[s] for s in STAGES[:4]),
        "follow_up_due_ids": sorted(due),
        "status": "SYNTHETIC_ONLY" if mode == "synthetic" else "OPERATOR_REPORTED_NOT_VERIFIED",
        "actual_revenue_cents": None,
        "note": "Quotes and stage labels are not cash receipts. Lost opportunities lack stage history; reached counts exclude them and are not conversion rates. Reconcile actual collections separately.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(json.loads(args.input.read_text(encoding="utf-8"))), indent=2))


if __name__ == "__main__":
    main()
