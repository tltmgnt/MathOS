"""Integrated synthetic funding rehearsal; deliberately refuses real financial inputs."""
import argparse
import hashlib
import json
from pathlib import Path

from commercialization.sponsorship import assess
from commercialization.funding_dashboard import build, render
from commercialization.research_optimization import optimize
from commercialization.expenditure_governance import template, assess as review

ROOT = Path(__file__).parent
FIXTURES = ("sponsorship.synthetic.json", "dashboard-commercial.synthetic.json",
            "sustainability.synthetic.json", "research-optimization.synthetic.json")


def rehearse(output):
    raw = {name: (ROOT / name).read_bytes() for name in FIXTURES}
    s, c, sustainability, plan = (json.loads(raw[name]) for name in FIXTURES)
    if s["mode"] != "synthetic" or c["ledger"]["mode"] != "synthetic" or sustainability["mode"] != "synthetic" or plan["mode"] != "synthetic":
        raise ValueError("synthetic inputs only")
    baseline = assess(s)
    dashboard = build(s, c, sustainability)
    proposal = optimize(s, plan)
    pending = template(s, plan)
    pending_result = review(s, plan, pending)
    completed = template(s, plan)
    completed.update(cash_and_commitments_reviewed=True, finance_review_ref="synthetic rehearsal",
                     finance_reviewer="synthetic finance role")
    for milestone in completed["milestones"]:
        milestone.update(objective="synthetic bounded evidence replay",
                         acceptance_criteria="retained synthetic output and negative controls",
                         required_checks=["replay", "negative-control"],
                         required_checks_reviewed=True, alternatives_reviewed=True,
                         review_ref="synthetic rehearsal", technical_reviewer="synthetic technical role",
                         decision="reviewed")
    completed_result = review(s, plan, completed)
    if not baseline["policy_pass"] or proposal["blockers"] or not proposal["selected_ids"] or pending_result["review_complete"] or not completed_result["review_complete"]:
        raise ValueError("integrated synthetic gates did not behave as expected")
    if dashboard["publication_authorized"] or dashboard["distribution_authorized"] or proposal["spending_authorized"] or completed_result["spending_authorized"] or completed_result["workflow_changes_authorized"]:
        raise ValueError("unexpected authorization")
    output = Path(output)
    output.mkdir(parents=False, exist_ok=False)
    documents = {
        "index.html": render(dashboard),
        "dashboard.json": json.dumps(dashboard, indent=2, sort_keys=True),
        "optimization.json": json.dumps(proposal, indent=2, sort_keys=True),
        "review-template.json": json.dumps(pending, indent=2, sort_keys=True),
        "pending-review.json": json.dumps(pending_result, indent=2, sort_keys=True),
        "synthetic-review.json": json.dumps(completed_result, indent=2, sort_keys=True),
    }
    hashes = {}
    for name, value in documents.items():
        data = value.encode("utf-8")
        (output / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    manifest = {"schema_version": 1, "status": "SYNTHETIC_REHEARSAL_ONLY",
                "inputs_sha256": {k: hashlib.sha256(v).hexdigest() for k, v in raw.items()},
                "outputs_sha256": hashes, "spending_authorized": False,
                "publication_authorized": False, "verified_revenue": False}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(rehearse(args.output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
