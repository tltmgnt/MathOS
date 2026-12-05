"""Read-only ATGA-R release assurance; never grants operational authority.

Live GitHub metadata is a scoped transport observation, not runner attestation.
Independent review artifacts must be obtained outside this program.
"""
import argparse
import http.client
import json
from pathlib import Path
import re
import ssl

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_advisory as adv
from remetheon.research import atga_benchmark as bench
from remetheon.research import atga_installed_browser as installed
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner
from remetheon.research import interface_gaps as gaps

REPO = "tltmgnt/REMETHEON-AI"
WORKFLOWS = {
    "integration": (".github/workflows/atga-repair.yml", {"offline-planner"}),
    "execution": (".github/workflows/atga-execution.yml", {"offline", "sandbox-fixture"}),
    "benchmark": (".github/workflows/atga-benchmark.yml", {"benchmark", "native-browser"}),
}
REQUIRED_STEPS = {
    "offline-planner": {"Interface gap tests", "Pinned planner tests", "Plan replay",
                        "Review acceptance tests", "Dashboard tests", "Dashboard export and syntax",
                        "Multi-model advisory fixtures", "Workspace synthesis fixtures",
                        "Workspace JavaScript syntax", "Exact workspace candidate replay"},
    "offline": {"Offline executor tests", "Offline cycle tests", "Offline feature execution tests", "Offline model candidate tests", "Offline feature transition tests"},
    "sandbox-fixture": {"Real isolation fixture", "Real recursive fixture", "Real multi-file workspace fixture", "Real isolated model candidate comparison", "Real feature-to-replan fixture"},
    "benchmark": {"Benchmark harness tests", "Release audit tests", "Signed production evidence tests", "Required benchmark"},
    "native-browser": {"Install reviewed browser version", "Native browser harness tests", "Native workspace browser benchmark"},
}
EXTERNAL = {
    "runner_provenance": "Independent runner and artifact provenance, aggregate containment and hostile workload review",
    "security_review": "Independent threat review, vulnerability assessment and remediation",
    "reviewer_trust": "Independent reviewer identity, asymmetric provenance, revocation and key custody",
    "native_acceptance": "Actual interface-specific acceptance evidence on exact release",
    "browser_accessibility": "Independent browser, accessibility and privacy evaluation",
    "upstream_release": "TopoRepair operational release acceptance and supply-chain/license review",
    "maintainer_release": "Explicit independent release authorization for exact subject",
}
MAX_RESPONSE = 4 * 1024 * 1024


def positive_int(value):
    return type(value) is int and 0 < value < 2**63


def get_json(path):
    """Fixed public GitHub API destination, no credentials, redirects or retries."""
    if not re.fullmatch(r"/repos/tltmgnt/REMETHEON-AI/(?:git/ref/heads/main|git/commits/[0-9a-f]{40}|actions/runs/[0-9]+(?:/attempts/[0-9]+/jobs\?per_page=100)?)", path):
        raise ValueError("Unapproved API path")
    con = http.client.HTTPSConnection("api.github.com", timeout=20,
                                      context=ssl.create_default_context())
    try:
        con.request("GET", path, headers={"Accept": "application/vnd.github+json",
                    "User-Agent": "ATGA-R-release-audit", "X-GitHub-Api-Version": "2022-11-28"})
        response = con.getresponse()
        if response.status != 200:
            raise ValueError("Public GitHub metadata unavailable")
        data = response.read(MAX_RESPONSE + 1)
        if len(data) > MAX_RESPONSE:
            raise ValueError("Metadata exceeds limit")
        return json.loads(data)
    finally:
        con.close()


def check_benchmark(packet, subject, expected_digest):
    """Check the complete benchmark summary, not an independently replayed result."""
    if not ex.valid_sha(expected_digest) or packet.get("digest") != expected_digest or ex.fingerprint(packet["body"]) != expected_digest:
        raise ValueError("Benchmark identity mismatch")
    b = packet["body"]
    if (b.get("schema") != "mathos.atga-benchmark/1" or b.get("subject") != subject
            or b.get("tru_commit") != planner.TRU_COMMIT or b.get("module_pins") != ex.PINS
            or b.get("advisory_module_pins") != adv.PINS
            or b.get("sandbox_probe_passed") is not True or b.get("status") != "PASS"
            or b.get("release_disposition") != "HOLD" or b.get("execution_authorized") is not False
            or type(b.get("real_interface_gates_verified")) is not int or b["real_interface_gates_verified"] != 0):
        raise ValueError("Benchmark scope or outcome mismatch")
    count = sum(bench.SUITES.values())
    if any(type(b.get(k)) is not int or b[k] != count for k in ("expected_tests", "executed_tests")):
        raise ValueError("Incomplete benchmark denominator")
    rows = b["suites"]
    if type(rows) is not list or len(rows) != len(bench.SUITES) or {r["suite"] for r in rows} != set(bench.SUITES):
        raise ValueError("Missing suite")
    for row in rows:
        n = bench.SUITES[row["suite"]]
        expected = {"expected": n, "executed": n, "failures": 0, "errors": 0,
                    "skipped": 0, "expected_failures": 0, "unexpected_successes": 0}
        if (row["status"] != "PASS" or any(type(row.get(k)) is not int or row[k] != v for k, v in expected.items())
                or type(row.get("elapsed_ms")) is not int or row["elapsed_ms"] < 0):
            raise ValueError("Suite failed or incomplete")
    routes = b["routes"]
    if type(routes) is not list or len(routes) != len(gaps.TARGETS) or {r["target"] for r in routes} != set(gaps.TARGETS):
        raise ValueError("Missing planning target")
    for row in routes:
        elapsed = row["elapsed_ms"]
        if (row["status"] != "PASS" or row["reproduced"] is not True
                or type(row["repetitions"]) is not int or row["repetitions"] != bench.REPETITIONS
                or not ex.valid_sha(row["plan_digest"]) or type(elapsed) is not list
                or len(elapsed) != bench.REPETITIONS or any(type(v) is not int or v < 0 for v in elapsed)):
            raise ValueError("Planning trial incomplete")
    return {"digest": expected_digest, "tests": count,
            "planning_trials": len(gaps.TARGETS) * bench.REPETITIONS,
            "status": "summary-consistent-not-attested"}


def check_run(run, jobs, subject, kind, run_id):
    path, expected = WORKFLOWS[kind]
    if (not positive_int(run_id) or run.get("id") != run_id
            or not positive_int(run.get("run_attempt"))
            or run.get("head_sha") != subject["commit"] or run.get("head_branch") != "main"
            or run.get("event") not in ("push", "workflow_dispatch")
            or run.get("repository", {}).get("full_name") != REPO
            or run.get("head_repository", {}).get("full_name") != REPO
            or run.get("path") != path or run.get("status") != "completed"
            or run.get("conclusion") != "success"):
        raise ValueError("Run not successful on exact main subject")
    rows = jobs["jobs"]
    if (type(rows) is not list or type(jobs["total_count"]) is not int
            or jobs["total_count"] != len(rows) or len(rows) != len(expected)
            or {row["name"] for row in rows} != expected):
        raise ValueError("Missing, duplicate or unexpected jobs")
    for row in rows:
        if (not positive_int(row.get("id")) or row.get("run_id") != run_id
                or row.get("run_attempt") != run["run_attempt"]
                or row.get("head_sha") != subject["commit"]
                or row.get("status") != "completed" or row.get("conclusion") != "success"):
            raise ValueError("Required exact-attempt job did not succeed")
        steps = row.get("steps")
        if (type(steps) is not list or not steps or any(
                step.get("status") != "completed" or step.get("conclusion") not in ("success", "skipped")
                for step in steps)):
            raise ValueError("Incomplete job steps")
        for name in REQUIRED_STEPS[row["name"]]:
            matches = [s for s in steps if s.get("name") == name]
            if len(matches) != 1 or matches[0]["conclusion"] != "success":
                raise ValueError("Mandatory step missing, skipped or unsuccessful")
    return {"workflow": kind, "run_id": run_id, "attempt": run["run_attempt"],
            "jobs": sorted(row["name"] for row in rows), "status": "metadata-success"}


def audit(source, benchmark=None, expected_digest=None, runs=None, *, allow_live=False, browser_report=None, expected_browser_digest=None):
    """Require a clean subject; missing or invalid evidence leaves explicit open gates."""
    current = ac.subject(source)
    checks, failures = {}, {}
    if benchmark is not None:
        try:
            checks["benchmark_summary"] = check_benchmark(benchmark, current, expected_digest)
        except (ValueError, TypeError, KeyError, AttributeError):
            failures["benchmark_summary"] = "rejected"
    if browser_report is not None:
        try:
            checks["native_browser_summary"] = installed.check_summary(browser_report, current, expected_browser_digest)
        except (ValueError, TypeError, KeyError, AttributeError):
            failures["native_browser_summary"] = "rejected"
    if allow_live is True:
        if type(runs) is not dict or set(runs) != set(WORKFLOWS) or any(not positive_int(v) for v in runs.values()) or len(set(runs.values())) != len(runs):
            raise ValueError("Provide distinct exact run IDs for all workflows")
        prefix = "/repos/" + REPO
        try:
            ref = get_json(prefix + "/git/ref/heads/main")
            commit = get_json(prefix + "/git/commits/" + current["commit"])
            if ref["object"]["sha"] != current["commit"] or commit["sha"] != current["commit"] or commit["tree"]["sha"] != current["tree"]:
                raise ValueError("Subject is not current remote main")
            checks["remote_subject"] = {"status": "metadata-match"}
        except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
            failures["remote_subject"] = "unavailable-or-mismatch"
        if "remote_subject" in checks:
            for kind, run_id in sorted(runs.items()):
                try:
                    path = prefix + "/actions/runs/" + str(run_id)
                    run = get_json(path)
                    attempt = run["run_attempt"]
                    if not positive_int(attempt):
                        raise ValueError("Invalid run attempt")
                    jobs = get_json(path + "/attempts/" + str(attempt) + "/jobs?per_page=100")
                    checks[kind] = check_run(run, jobs, current, kind, run_id)
                except (OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException):
                    failures[kind] = "unavailable-or-rejected"
            # Avoid accepting observations if main advanced while collecting them.
            try:
                if get_json(prefix + "/git/ref/heads/main")["object"]["sha"] != current["commit"]:
                    raise ValueError("Remote main changed")
            except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
                checks.pop("remote_subject", None)
                failures["remote_subject"] = "changed-or-unavailable"
    if ac.subject(source) != current:
        raise ValueError("Local subject changed during audit")
    required = {"benchmark_summary", "native_browser_summary", "remote_subject", *WORKFLOWS}
    body = {"schema": "mathos.atga-release-audit/1", "repository": REPO, "subject": current,
            "tru_commit": planner.TRU_COMMIT, "observations": checks, "failures": failures,
            "engineering_open": sorted(required - set(checks)),
            "external_open": EXTERNAL, "independent_security_certified": False,
            "release_disposition": "HOLD", "execution_authorized": False,
            "publication_authorized": False,
            "scope": "Benchmark and installed browser summary consistency and public CI metadata only; external gates cannot self-close"}
    return {"body": body, "digest": ex.fingerprint(body)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--benchmark", type=Path)
    p.add_argument("--expected-benchmark-sha256")
    p.add_argument("--runs", type=Path)
    p.add_argument("--browser-report", type=Path)
    p.add_argument("--expected-browser-sha256")
    p.add_argument("--allow-live-public-ci", action="store_true")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        result = audit(args.source, ex.read_json(args.benchmark) if args.benchmark else None,
                       args.expected_benchmark_sha256, ex.read_json(args.runs) if args.runs else None,
                       allow_live=args.allow_live_public_ci,
                       browser_report=ex.read_json(args.browser_report) if args.browser_report else None,
                       expected_browser_digest=args.expected_browser_sha256)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
            stream.write("\n")
        print("Release HOLD; inspect open engineering and external assurance gates")
    except (OSError, ValueError, TypeError, KeyError):
        p.exit(1, "Release audit rejected; no authorization\n")


if __name__ == "__main__":
    main()
