"""Read-only acceptance gap report, not a release or scientific attestation."""
import argparse
import json
from pathlib import Path

from mathos.research.roadmap_acceptance import audit, _REQUIRED
from remetheon.memory.theorem_memory import _digest


def reassess(readme,register,*,root=None):
    structural=audit(readme,register,root=root)
    rows=[]
    for obj in register["objectives"]:
        evidence=obj["evidence"]
        required=_REQUIRED[obj["category"]]
        review=obj.get("review")
        reviewed_sha=review.get("source_sha") if isinstance(review,dict) else None
        reports=[item for item in evidence if item["kind"]==required]
        matching=[item for item in reports if reviewed_sha and item["source_sha"]==reviewed_sha]
        gaps=[]
        if not evidence:
            gaps.append("no_registered_evidence")
        if not reports:
            gaps.append("category_report_missing")
        if not reviewed_sha:
            gaps.append("recorded_review_missing")
        elif not matching:
            gaps.append("category_report_on_reviewed_sha_missing")
        if not obj["readme_checked"]:
            gaps.append("readme_unchecked")
        if obj["acceptance_status"]=="blocked":
            gaps.append("recorded_blocker")
        if obj["acceptance_status"]!="accepted":
            gaps.append("strict_acceptance_not_recorded")
        rows.append({"id":obj["id"],"title":obj["title"],"category":obj["category"],
                     "criterion":obj["acceptance"],"recorded_status":obj["acceptance_status"],
                     "required_report_kind":required,"source_entries":sum(x["kind"]=="source" for x in evidence),
                     "category_report_entries":len(reports),"reviewed_sha":reviewed_sha,
                     "gaps":gaps})
    total=structural["objectives"]
    counts=structural["acceptance_counts"]
    payload={"version":"roadmap-gap-report/v1","register_digest":_digest(register),
             "scope":"offline_metadata_assessment_not_evidence_authentication",
             "structural":structural,"objectives":rows,
             "metrics":{"total":total,"readme_checked":structural["readme_checked"],
                        "strictly_accepted":counts["accepted"],
                        "source_backed":sum(row["source_entries"]>0 for row in rows),
                        "category_report_present":sum(row["category_report_entries"]>0 for row in rows),
                        "review_sha_present":sum(row["reviewed_sha"] is not None for row in rows)},
             "automatic_promotion":False,"external_validation_performed":False}
    return {**payload,"digest":_digest(payload)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("."))
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    readme=(args.root/"README.md").read_text(encoding="utf-8")
    register=json.loads((args.root/"docs/portfolio/ROADMAP_ACCEPTANCE.v1.json").read_text(encoding="utf-8"))
    report=reassess(readme,register,root=args.root)
    args.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
