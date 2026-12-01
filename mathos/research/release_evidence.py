"""Live GitHub evidence for a narrowly scoped, pinned MathOS release gate.

Trust boundary: the operator trusts GitHub HTTPS, the repository's maintainers
and its CI configuration. This does not independently attest runner execution,
branch protection, scientific correctness, or all future research branches.
No supplied JSON verdict, arbitrary repository or user-selected check list
can close the fixed consolidation gate.
"""
import argparse
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

REPO = "tltmgnt/MathOS"
REPO_ID = 1436427356
BASE = "https://api.github.com/repos/" + REPO
SCOPE = "Competitive integration, recursive CAD, arithmetic/Hodge and competitive TGA"
REQUIRED_PRS = (451, 452, 453, 458)
REQUIRED_WORKFLOWS = (
    "mathlib-theorems.yml", "competitive-gaps.yml",
    "proof-analysis-tests.yml", "topo406-tests.yml", "tect-evidence.yml",
)
SHA = re.compile(r"[0-9a-f]{40}\Z")
MAX_REPLY = 4 * 1024 * 1024


class EvidenceUnavailable(RuntimeError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _get_json(path, expected_type):
    token = os.environ.get("MATHOS_GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "MathOS-release-audit",
               "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(BASE + path, headers=headers)
    try:
        with urllib.request.build_opener(_NoRedirect()).open(request, timeout=20) as response:
            data = response.read(MAX_REPLY + 1)
        if len(data) > MAX_REPLY:
            raise EvidenceUnavailable("GitHub response exceeded local budget")
        result = json.loads(data)
        if type(result) is not expected_type:
            raise EvidenceUnavailable("unexpected GitHub response")
        return result
    except (OSError, ValueError, RecursionError) as exc:
        raise EvidenceUnavailable("GitHub evidence unavailable") from exc


def _get(path):
    return _get_json(path, dict)


def _get_list(path):
    return _get_json(path, list)


def _sha(value):
    if type(value) is not str or not SHA.fullmatch(value):
        raise ValueError("full lowercase release commit SHA required")
    return value


def _repo(obj):
    return type(obj) is dict and obj.get("id") == REPO_ID and obj.get("full_name") == REPO


def _ancestor(before, after):
    result = _get("/compare/" + _sha(before) + "..." + after + "?per_page=1")
    return (result.get("status") in ("ahead", "identical")
            and result.get("merge_base_commit", {}).get("sha") == before)


def _pr(number, release):
    p = _get("/pulls/" + str(number))
    merge = p.get("merge_commit_sha")
    if (p.get("number") != number or p.get("merged") is not True
            or p.get("state") != "closed" or p.get("base", {}).get("ref") != "main"
            or not _repo(p.get("base", {}).get("repo"))
            or type(merge) is not str or not SHA.fullmatch(merge)):
        return {"pr": number, "status": "not_verified_merged_into_main"}
    return {"pr": number, "merge_sha": merge,
            "status": "included" if _ancestor(merge, release) else "not_in_release"}


def _workflow(filename, release):
    query = urllib.parse.urlencode({"head_sha": release, "branch": "main", "per_page": 100})
    r = _get("/actions/workflows/" + filename + "/runs?" + query)
    runs, count = r.get("workflow_runs"), r.get("total_count")
    if (type(runs) is not list or type(count) is not int or count < 0
            or count != len(runs) or count > 100):
        raise EvidenceUnavailable("incomplete workflow history")
    relevant = []
    for run in runs:
        if (run.get("head_sha") != release or run.get("head_branch") != "main"
                or run.get("event") not in ("push", "workflow_dispatch")
                or not _repo(run.get("repository")) or not _repo(run.get("head_repository"))
                or run.get("path", "").split("@", 1)[0] != ".github/workflows/" + filename):
            continue
        if any(type(run.get(k)) is not int or run[k] < 1
               for k in ("id", "run_number", "run_attempt")):
            raise EvidenceUnavailable("invalid workflow identity")
        relevant.append(run)
    if not relevant:
        return {"workflow": filename, "status": "missing_exact_release_run"}
    latest = max(relevant, key=lambda x: (x["run_number"], x["run_attempt"], x["id"]))
    success = latest.get("status") == "completed" and latest.get("conclusion") == "success"
    return {"workflow": filename, "run_id": latest["id"], "attempt": latest["run_attempt"],
            "status": "passed" if success else "not_passed",
            "run_status": latest.get("status"), "conclusion": latest.get("conclusion")}


def audit(release_sha):
    """Query live source, check ancestry and exact-main-run CI, fail closed."""
    release = _sha(release_sha)
    body = {"version": "mathos-release-evidence/v1", "repository": REPO,
            "release_sha": release, "scope": SCOPE,
            "prs": [], "workflows": [], "on_main": False, "accepted": False}
    try:
        body["on_main"] = _ancestor(release, "main")
        if not body["on_main"]:
            return body
        for number in REQUIRED_PRS:
            body["prs"].append(_pr(number, release))
        for filename in REQUIRED_WORKFLOWS:
            body["workflows"].append(_workflow(filename, release))
        body["accepted"] = (all(x["status"] == "included" for x in body["prs"])
                            and all(x["status"] == "passed" for x in body["workflows"]))
    except (EvidenceUnavailable, TypeError, KeyError, AttributeError, ValueError):
        body["error"] = "incomplete or unavailable live evidence"
    return body


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("release_sha")
    a = p.parse_args(argv)
    result = audit(a.release_sha)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
