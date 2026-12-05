"""Offline structural audit of the roadmap acceptance register.

A syntactically complete register is not evidence that its reviewers are
independent, referenced reports are authentic, or workflows have passed.
This tool never modifies the README or promotes scientific claims.
"""
import argparse
import json
import re
from pathlib import Path

_SHA = re.compile(r"[0-9a-f]{40}")
_CATEGORIES = {"software", "formal", "evaluation", "external", "governance"}
_STATUSES = {"not_assessed", "partial", "blocked", "accepted"}
_EVIDENCE = {"source", "test_report", "kernel_report", "evaluation_report",
             "external_report", "governance_report"}
_REQUIRED = {"software": "test_report", "formal": "kernel_report",
             "evaluation": "evaluation_report", "external": "external_report",
             "governance": "governance_report"}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def _sha(value):
    return isinstance(value, str) and bool(_SHA.fullmatch(value))


def readme_objectives(readme):
    sections = readme.split("\n## Roadmap\n")
    _require(len(sections) == 2, "expected one Roadmap section")
    block = sections[1].split("\n## ", 1)[0]
    rows = re.findall(r"^- \[([ x])\] (.+)$", block, re.M)
    _require(bool(rows), "missing roadmap checklist")
    return [(title, mark == "x") for mark, title in rows]


def audit(readme, register, *, root=None):
    """Check scope, exact checklist binding, evidence metadata and snapshots."""
    _require(isinstance(register, dict) and register.get("schema_version") == 1,
             "unsupported acceptance schema")
    _require(_sha(register.get("baseline_sha")), "invalid baseline SHA")
    _require(_nonempty(register.get("scope")), "missing register scope")
    rows = readme_objectives(readme)
    objectives = register.get("objectives")
    _require(isinstance(objectives, list) and len(objectives) == len(rows),
             "roadmap coverage mismatch")
    counts = dict.fromkeys(sorted(_STATUSES), 0)
    categories = {k: {"total": 0, "readme_checked": 0,
                      "acceptance_counts": dict.fromkeys(sorted(_STATUSES), 0),
                      "remaining_objectives": []} for k in sorted(_CATEGORIES)}
    for index, (row, obj) in enumerate(zip(rows, objectives), 1):
        ident = f"R{index:02d}"
        _require(isinstance(obj, dict) and obj.get("id") == ident,
                 "objective identity/order mismatch")
        _require(obj.get("title") == row[0] and obj.get("readme_checked") is row[1],
                 f"{ident}: README binding mismatch")
        category = obj.get("category")
        status = obj.get("acceptance_status")
        _require(isinstance(category, str) and category in _CATEGORIES,
                 f"{ident}: invalid category")
        _require(isinstance(status, str) and status in _STATUSES,
                 f"{ident}: invalid acceptance status")
        _require(_nonempty(obj.get("acceptance")), f"{ident}: missing acceptance criteria")
        evidence = obj.get("evidence")
        _require(isinstance(evidence, list), f"{ident}: missing evidence list")
        for item in evidence:
            _require(isinstance(item, dict) and item.get("kind") in _EVIDENCE
                     and _nonempty(item.get("reference"))
                     and _sha(item.get("source_sha"))
                     and _nonempty(item.get("scope")), f"{ident}: invalid evidence")
            if root is not None and item["kind"] == "source":
                path = (Path(root) / item["reference"]).resolve()
                _require(path.is_relative_to(Path(root).resolve()) and path.is_file(),
                         f"{ident}: missing or out-of-tree source")
        if status == "accepted":
            review = obj.get("review")
            _require(isinstance(review, dict) and _nonempty(review.get("reviewer"))
                     and _nonempty(review.get("reference"))
                     and _sha(review.get("source_sha")),
                     f"{ident}: accepted status needs a recorded review")
            _require(row[1], f"{ident}: accepted but README unchecked")
            _require(any(e["kind"] == _REQUIRED[category]
                         and e["source_sha"] == review["source_sha"] for e in evidence),
                     f"{ident}: missing category-specific evidence on reviewed SHA")
        counts[status] += 1
        summary = categories[category]
        summary["total"] += 1
        summary["readme_checked"] += int(row[1])
        summary["acceptance_counts"][status] += 1
        if not row[1] or status != "accepted":
            summary["remaining_objectives"].append(ident)
    integration = register.get("integration")
    _require(isinstance(integration, dict)
             and _nonempty(integration.get("observed_on"))
             and _nonempty(integration.get("scope")), "missing integration snapshot")
    observations = integration.get("observations")
    blockers = integration.get("blockers")
    _require(isinstance(observations, list) and bool(observations),
             "empty workflow observations")
    _require(isinstance(blockers, list) and all(_nonempty(b) for b in blockers),
             "invalid blockers")
    prs = set()
    for entry in observations:
        _require(isinstance(entry, dict) and type(entry.get("pr")) is int
                 and entry["pr"] > 0 and entry["pr"] not in prs
                 and _sha(entry.get("sha")) and type(entry.get("merged")) is bool,
                 "invalid or duplicate PR observation")
        prs.add(entry["pr"])
        _require(all(type(entry.get(k)) is int and entry[k] >= 0
                     for k in ("passed", "total", "pending"))
                 and isinstance(entry.get("failed"), list), "invalid workflow counts")
        _require(entry["total"] > 0 and
                 entry["passed"] + entry["pending"] + len(entry["failed"]) == entry["total"],
                 "inconsistent workflow counts")
        for failure in entry["failed"]:
            _require(isinstance(failure, dict) and type(failure.get("run")) is int
                     and failure["run"] > 0 and _nonempty(failure.get("name"))
                     and _nonempty(failure.get("conclusion"))
                     and failure["conclusion"] != "success"
                     and _nonempty(failure.get("diagnostic")),
                     "invalid failed workflow evidence")
    integration_open = [e["pr"] for e in observations
                        if not e["merged"] or e["failed"] or e["pending"]]
    complete = counts["accepted"] == len(rows) and not integration_open and not blockers
    return {"status": "structurally_consistent", "objectives": len(rows),
            "readme_checked": sum(mark for _, mark in rows),
            "acceptance_counts": counts, "categories": categories,
            "open_observed_prs": integration_open,
            "recorded_blockers": blockers, "recorded_acceptance_complete": complete,
            "external_validation_performed": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--require-complete", action="store_true",
                        help="fail unless the recorded acceptance fields are complete")
    args = parser.parse_args(argv)
    try:
        result = audit((args.root / "README.md").read_text(encoding="utf-8"),
                       json.loads((args.root / "docs/portfolio/ROADMAP_ACCEPTANCE.v1.json")
                                  .read_text(encoding="utf-8")), root=args.root)
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({"status": "invalid_register", "diagnostic": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return int(args.require_complete and not result["recorded_acceptance_complete"])


if __name__ == "__main__":
    raise SystemExit(main())
