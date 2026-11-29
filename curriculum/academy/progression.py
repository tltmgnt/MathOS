"""Private, evidence-gated study recommendations; not a grade issuer.

The caller supplies human review records. This module validates metadata and
prerequisites only. It cannot authenticate reviewers or inspect artifact truth.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from .validate import CATALOG, validate

RUBRIC = ("precision", "reasoning", "reproducibility", "falsification", "scope")
REVIEW_FIELDS = {"course", "assessment", "artifact_sha256", "revision",
                 "reviewer_ref", "rationale", "scores", "decision",
                 "critical_defect", "independent_review_ref"}


def catalog_digest(catalog):
    raw = json.dumps(catalog, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def empty_record(catalog):
    return {"schema_version": 1, "catalog_sha256": catalog_digest(catalog), "reviews": []}


def assessment_ids(course):
    return [a["id"] for a in course["assessments"]] if "assessments" in course else ["review"]


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _hex(value, digits):
    return isinstance(value, str) and re.fullmatch(f"[0-9a-f]{{{digits}}}", value) is not None


def review_index(catalog, record):
    errors = validate(catalog)
    if errors:
        raise ValueError("invalid catalog: " + "; ".join(errors))
    if (not isinstance(record, dict) or set(record) != {"schema_version", "catalog_sha256", "reviews"}
            or type(record["schema_version"]) is not int or record["schema_version"] != 1
            or record["catalog_sha256"] != catalog_digest(catalog)
            or not isinstance(record["reviews"], list)):
        raise ValueError("record must match the exact catalog and schema")
    courses = {c["id"]: c for c in catalog["courses"]}
    latest = {}
    for row in record["reviews"]:
        if not isinstance(row, dict) or set(row) != REVIEW_FIELDS:
            raise ValueError("invalid human review fields")
        course, assessment = row["course"], row["assessment"]
        if (not isinstance(course, str) or course not in courses
                or not isinstance(assessment, str)
                or assessment not in assessment_ids(courses[course])):
            raise ValueError("unknown course or assessment")
        scores = row["scores"]
        if (not isinstance(scores, dict) or set(scores) != set(RUBRIC)
                or any(type(s) is not int or not 0 <= s <= 4 for s in scores.values())):
            raise ValueError("rubric requires five integer scores in 0..4")
        if (not _hex(row["artifact_sha256"], 64) or not _hex(row["revision"], 40)
                or not _text(row["reviewer_ref"]) or not _text(row["rationale"])
                or row["decision"] not in ("pass", "revise")
                or type(row["critical_defect"]) is not bool
                or (row["independent_review_ref"] is not None and not _text(row["independent_review_ref"]))):
            raise ValueError("invalid review evidence metadata")
        latest[course, assessment] = row
    return latest


def _assessment_state(course, aid, latest):
    row = latest.get((course, aid))
    if row is None:
        return {"assessment": aid, "state": "awaiting_review"}
    weak = [k for k in RUBRIC if row["scores"][k] < 3]
    independent_required = (course, aid) in {("math-510", "exam"), ("agentic-clay", "review")}
    missing_independent = independent_required and not _text(row["independent_review_ref"])
    passing = (row["decision"] == "pass" and sum(row["scores"].values()) >= 16
               and row["scores"]["scope"] >= 3 and not row["critical_defect"]
               and not missing_independent)
    return {"assessment": aid, "state": "review_gate_recorded" if passing else "revise",
            "score": sum(row["scores"].values()), "weak_dimensions": weak,
            "independent_review_reference_missing": missing_independent,
            "critical_defect": row["critical_defect"]}


def plan(catalog, record, *, target=None):
    """Return prerequisite-first next steps from the latest recorded review.

    Later review rows supersede earlier ones, including a revoked pass.
    All earlier rows remain in the caller's private record.
    """
    latest = review_index(catalog, record)
    courses = {c["id"]: c for c in catalog["courses"]}
    if target is not None and (not isinstance(target, str) or target not in courses):
        raise ValueError("unknown target course")
    memo = {}

    def visit(cid):
        if cid in memo:
            return memo[cid]
        course = courses[cid]
        blocked = [dep for dep in course["prerequisites"]
                   if visit(dep)["state"] != "review_gates_recorded"]
        assessments = [_assessment_state(cid, aid, latest) for aid in assessment_ids(course)]
        pending = next((a for a in assessments if a["state"] != "review_gate_recorded"), None)
        if blocked:
            state, next_step = "prerequisites_pending", {"study": blocked}
        elif pending is None:
            state, next_step = "review_gates_recorded", {"request": "human progression decision"}
        else:
            state = pending["state"]
            next_step = {"review": pending["assessment"], "syllabus": course["syllabus"]}
            if state == "revise":
                next_step["focus"] = pending["weak_dimensions"]
                next_step["independent_review_reference_missing"] = pending["independent_review_reference_missing"]
        result = {"course": cid, "state": state, "blocked_by": blocked,
                  "assessments": assessments, "next": next_step}
        memo[cid] = result
        return result

    if target is None:
        for cid in courses:
            visit(cid)
    else:
        visit(target)
    return {"status": "recommendation_only", "certification": "NOT_CERTIFIED",
            "completion_awarded": False, "reviewer_identity_verified": False,
            "external_validation": "NOT_ESTABLISHED",
            "target": target, "courses": list(memo.values())}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True, type=Path,
                        help="private JSON file outside the repository")
    parser.add_argument("--target")
    parser.add_argument("--init", action="store_true")
    args = parser.parse_args(argv)
    try:
        catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
        if args.init:
            record = empty_record(catalog)
            with args.record.open("x", encoding="utf-8") as f:
                json.dump(record, f, indent=2)
                f.write("\n")
        else:
            record = json.loads(args.record.read_text(encoding="utf-8"))
        print(json.dumps(plan(catalog, record, target=args.target), indent=2))
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(2, f"Unable to plan: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
