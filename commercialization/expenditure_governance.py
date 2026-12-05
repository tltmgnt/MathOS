"""Offline evidence-bound expenditure review. Never authorizes spending or workflow changes."""
import argparse
import hashlib
import json
from pathlib import Path

from commercialization.reconcile import money, reference
from commercialization.research_optimization import optimize

MEASURES = ("gross_cents", "billed_cents", "cash_paid_cents", "runner_minutes")


def fingerprint(sponsorship, plan):
    payload = json.dumps([sponsorship, plan], sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def template(sponsorship, plan):
    result = optimize(sponsorship, plan)
    return {
        "schema_version": 1, "mode": result["mode"], "period": result["period"],
        "proposal_digest": fingerprint(sponsorship, plan),
        "cash_and_commitments_reviewed": False,
        "finance_review_ref": "", "finance_reviewer": "",
        "milestones": [
            {"task_id": ident, "objective": "", "acceptance_criteria": "",
             "required_checks": [], "required_checks_reviewed": False,
             "alternatives_reviewed": False, "review_ref": "", "technical_reviewer": "",
             "decision": "pending"}
            for ident in result["selected_ids"]],
        "comparisons": [],
    }


def checks(value):
    if not isinstance(value, list) or not value:
        raise ValueError("nonempty explicit required-check list expected")
    out = {reference(x) for x in value}
    if len(out) != len(value):
        raise ValueError("duplicate required check")
    return out


def compare(row, mode):
    """Matched workload comparisons, not causal savings or authenticated receipts."""
    if row["mode"] != mode:
        raise ValueError("mixed comparison mode")
    for key in ("comparison_id", "repository", "review_ref"):
        reference(row[key])
    before, after = row["before"], row["after"]
    reasons = []
    for record in (before, after):
        for key in ("workload_digest", "environment_digest", "evidence_ref"):
            reference(record[key])
        checks(record["required_checks"])
        checks(record["passed_checks"])
        if set(record["required_checks"]) - set(record["passed_checks"]):
            reasons.append("required_checks_not_all_passed")
        for key in MEASURES:
            money(record[key])
        if record["billed_cents"] > record["gross_cents"]:
            raise ValueError("billed usage exceeds gross")
    for key in ("workload_digest", "environment_digest"):
        if before[key] != after[key]:
            reasons.append("different_" + key)
    if set(before["required_checks"]) != set(after["required_checks"]):
        reasons.append("required_check_set_changed")
    if type(row["cash_attribution_reviewed"]) is not bool:
        raise ValueError("cash_attribution_reviewed must be boolean")
    if not row["cash_attribution_reviewed"]:
        reasons.append("cash_attribution_unreviewed")
    differences = None if reasons else {k: before[k] - after[k] for k in MEASURES}
    return {
        "comparison_id": row["comparison_id"], "repository": row["repository"],
        "status": "INCOMPARABLE" if reasons else
                  "SYNTHETIC_COMPARISON" if mode == "synthetic" else
                  "OPERATOR_REPORTED_DIFFERENCE_NOT_AUDITED",
        "blockers": sorted(set(reasons)), "before_minus_after": differences,
        "verified_savings": False,
    }


def assess(sponsorship, plan, review):
    proposal = optimize(sponsorship, plan)
    if type(review.get("schema_version")) is not int or review["schema_version"] != 1:
        raise ValueError("expected governance schema v1")
    if review["mode"] != proposal["mode"] or review["period"] != proposal["period"]:
        raise ValueError("review mode and period must match")
    blockers = list(proposal["blockers"])
    if review["proposal_digest"] != fingerprint(sponsorship, plan):
        blockers.append("proposal_changed_review_required")
    if type(review["cash_and_commitments_reviewed"]) is not bool:
        raise ValueError("cash review flag must be boolean")
    if not review["cash_and_commitments_reviewed"]:
        blockers.append("cash_and_commitments_unreviewed")
    finance = review["finance_reviewer"]
    if not isinstance(finance, str) or not finance.strip() or not isinstance(review["finance_review_ref"], str) or not review["finance_review_ref"].strip():
        blockers.append("finance_review_missing")
    selected = set(proposal["selected_ids"])
    seen = set()
    if not selected:
        blockers.append("no_selected_tasks")
    for row in review["milestones"]:
        ident = reference(row["task_id"])
        if ident in seen or ident not in selected:
            raise ValueError("duplicate or unselected milestone")
        seen.add(ident)
        for key in ("objective", "acceptance_criteria", "review_ref", "technical_reviewer"):
            if not isinstance(row[key], str) or not row[key].strip():
                blockers.append(ident + ":" + key + "_missing")
        if isinstance(finance, str) and isinstance(row["technical_reviewer"], str) and finance.strip().casefold() == row["technical_reviewer"].strip().casefold():
            blockers.append(ident + ":separate_reviewers_required")
        for key in ("required_checks_reviewed", "alternatives_reviewed"):
            if type(row[key]) is not bool:
                raise ValueError("review flags must be boolean")
            if not row[key]:
                blockers.append(ident + ":" + key + "_missing")
        if row["required_checks"]:
            checks(row["required_checks"])
        else:
            blockers.append(ident + ":required_checks_missing")
        if row["decision"] not in ("pending", "reviewed", "rejected"):
            raise ValueError("unknown milestone decision")
        if row["decision"] != "reviewed":
            blockers.append(ident + ":milestone_not_reviewed")
    for ident in sorted(selected - seen):
        blockers.append(ident + ":milestone_missing")
    comparisons = []
    comparison_ids = set()
    for row in review["comparisons"]:
        if row["comparison_id"] in comparison_ids:
            raise ValueError("duplicate comparison")
        comparison_ids.add(row["comparison_id"])
        if row["repository"] not in sponsorship["repository_budgets"]:
            raise ValueError("comparison outside reviewed repository scope")
        comparisons.append(compare(row, proposal["mode"]))
    return {
        "mode": proposal["mode"], "period": proposal["period"],
        "status": "BLOCKED" if blockers else "SYNTHETIC_REVIEW_COMPLETE" if proposal["mode"] == "synthetic" else "OPERATOR_REPORTED_REVIEW_COMPLETE_NOT_AUTHORIZED",
        "proposal_digest": fingerprint(sponsorship, plan),
        "selected_tasks": proposal["selected_ids"], "proposed_cash_cents": proposal["proposed_cash_cents"],
        "proposed_runner_minutes": proposal["proposed_runner_minutes"],
        "review_complete": not blockers, "blockers": blockers,
        "comparisons": comparisons, "verified_savings": False,
        "spending_authorized": False, "workflow_changes_authorized": False,
        "jobs_scheduled": False, "transfers_performed": False,
        "note": "Digest binds input content, not reviewer identity or evidence authenticity. Separate review labels do not prove independent reviewers. Comparisons are descriptive, never causal savings. Refresh balances, scope, required checks and approvals outside this tool before execution.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sponsorship", type=Path)
    p.add_argument("plan", type=Path)
    p.add_argument("--review", type=Path)
    args = p.parse_args()
    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    s, plan = load(args.sponsorship), load(args.plan)
    result = assess(s, plan, load(args.review)) if args.review else template(s, plan)
    print(json.dumps(result, indent=2, sort_keys=True))
    if args.review:
        raise SystemExit(0 if result["review_complete"] else 1)


if __name__ == "__main__":
    main()
