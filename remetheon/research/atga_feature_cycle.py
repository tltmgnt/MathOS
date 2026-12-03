"""Review-bound transition from a workspace feature to the next ATGA task.

No candidate is applied here. A separately reviewed successor commit and
fresh acceptance receipts are mandatory. Checkpoints are integrity records,
not authenticated execution provenance.
"""
import argparse
import json
from pathlib import Path
import subprocess

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_cycle as cycle
from remetheon.research import atga_execute as ex
from remetheon.research import atga_feature_execute as fx
from remetheon.research import atga_model_candidates as mc
from remetheon.research import atga_repair as planner
from remetheon.research import atga_synthesis as syn


def passing(results):
    if type(results) is not dict or set(results) != set(ex.STEPS):
        raise ValueError("Invalid feature gate set")
    return all(type(results[k]) is dict and
               type(results[k].get("exit_code")) is int and
               type(results[k].get("expected_exit_code")) is int and
               results[k] == {"status": "passed", "exit_code": 42 if i == 0 else 0,
                              "expected_exit_code": 42 if i == 0 else 0}
               for i, k in enumerate(ex.STEPS))


def reproduce(checkout, baseline, previous, expected_digest, request, approved, submissions=None):
    """Independently reconstruct candidate and selection, not the execution itself."""
    if (type(previous) is not dict or set(previous) != {"body", "digest"}
            or not ex.valid_sha(expected_digest) or previous["digest"] != expected_digest
            or ex.fingerprint(previous["body"]) != expected_digest):
        raise ValueError("Retained feature report digest mismatch")
    body = previous["body"]
    if (body.get("status") != "candidate-review-required" or body.get("gate") != "workspace"
            or body.get("execution_authorized") is not False or body.get("source_mutation_authorized") is not False
            or body.get("release_disposition") != "HOLD" or body.get("tru_commit") != planner.TRU_COMMIT
            or body.get("module_pins") != ex.PINS or planner.canonical(body.get("probe")) != planner.canonical(fx.PROBE)
            or type(body.get("verified_gate_count")) is not int or body["verified_gate_count"] != 0):
        raise ValueError("Feature report scope or disposition mismatch")
    if submissions is None:
        fresh, candidate = fx.prepare(checkout, baseline)
        if (body.get("schema") != "mathos.atga-feature-execution/1" or not passing(body["results"])
                or body.get("candidate_digest") != candidate["digest"]
                or body.get("gate_scripts") != fresh["campaign"]["gate_scripts"]
                or body.get("runner_sha256") != fresh["campaign"]["runner_sha256"]):
            raise ValueError("Feature evidence is incomplete")
    else:
        fresh, candidates = mc.prepare(checkout, baseline, submissions)
        if body.get("schema") != "mathos.atga-model-comparison/1":
            raise ValueError("Wrong model comparison schema")
        attempts = body["attempts"]
        proposals = fresh["campaign"]["proposals"]
        if type(attempts) is not list or len(attempts) != len(proposals):
            raise ValueError("Missing comparison attempt")
        eligible = []
        for i, (row, proposal) in enumerate(zip(attempts, proposals)):
            if any(row.get(k) != v for k, v in proposal.items()):
                raise ValueError("Attempt differs from approved proposal")
            ok = passing(row["results"])
            if row["status"] != ("fixture-pass" if ok else "failed"):
                raise ValueError("Attempt outcome mismatch")
            if ok:
                eligible.append((proposal["asset_bytes"], proposal["candidate_digest"], i))
        selected = body["selected_index"]
        if not eligible or type(selected) is not int or selected != min(eligible)[2]:
            raise ValueError("Selected proposal did not reproduce")
        candidate = candidates[selected]
    if (not ex.valid_sha(approved) or fresh["sha256"] != approved
            or body.get("campaign_sha256") != approved
            or planner.canonical(request) != planner.canonical(fresh)
            or body.get("subject") != candidate["body"]["subject"]
            or planner.canonical(body.get("candidate")) != planner.canonical(candidate)):
        raise ValueError("Approved campaign or candidate mismatch")
    return candidate


def entry(source, commit, path):
    value = ac.git(source, "ls-tree", commit, "--", path).decode().strip()
    if not value:
        return None
    header, name = value.split("\t", 1)
    mode, kind, blob = header.split()
    if name != path or kind != "blob" or mode not in ("100644", "100755"):
        raise ValueError("Expected regular committed file")
    return mode, blob


def verify_successor(baseline, successor, candidate):
    before = ac.subject(baseline)
    after = ac.subject(successor)
    if candidate["body"]["subject"] != before:
        raise ValueError("Wrong baseline")
    rows = candidate["body"]["files"]
    paths = {r["path"] for r in rows}
    if len(rows) != 4 or paths != {syn.WEB, *syn.FILES}:
        raise ValueError("Unexpected workspace feature path set")
    parent = ac.git(successor, "rev-list", "--parents", "-n", "1", after["commit"]).decode().split()
    if parent != [after["commit"], before["commit"]]:
        raise ValueError("Expected exact single-parent successor")
    if ac.git(successor, "rev-parse", before["commit"] + "^{tree}").decode().strip() != before["tree"]:
        raise ValueError("Parent tree mismatch")
    diff = ac.git(successor, "diff-tree", "--no-commit-id", "--name-only",
                  "--no-renames", "-r", "-z", before["commit"], after["commit"])
    changed = diff.decode().split("\0")
    if changed[-1] != "" or len(changed) != len(paths) + 1 or set(changed[:-1]) != paths:
        raise ValueError("Missing or unrelated successor paths")
    for row in rows:
        path = row["path"]
        old = entry(baseline, before["commit"], path)
        new = entry(successor, after["commit"], path)
        data = ex.read_source(Path(successor).resolve(strict=True), path)
        if (new is None or data != row["content"].encode()
                or ex.sha(data) != row["after_sha256"] or planner.blob_id(data) != new[1]):
            raise ValueError("Successor candidate bytes mismatch")
        if row["operation"] == "modify":
            original = ex.read_source(Path(baseline).resolve(strict=True), path)
            if (old is None or new[0] != old[0] or planner.blob_id(original) != old[1]
                    or ex.sha(original) != row["before_sha256"]):
                raise ValueError("Modified file baseline or mode mismatch")
        elif row["operation"] == "add":
            if old is not None or new[0] != "100644" or row["before_sha256"] is not None:
                raise ValueError("New file must be regular nonexecutable addition")
        else:
            raise ValueError("Unknown candidate operation")
    if ac.subject(baseline) != before or ac.subject(successor) != after:
        raise ValueError("Source changed during transition")
    return before, after


def handoff(checkout, baseline, successor, artifacts, receipts, trust,
            previous, expected_digest, request, approved, *, submissions=None, target="unified"):
    candidate = reproduce(checkout, baseline, previous, expected_digest, request, approved, submissions)
    before, after = verify_successor(baseline, successor, candidate)
    fresh = ac.replan(checkout, successor, artifacts, receipts, trust, target=target)
    if fresh["body"]["subject"] != after or "workspace" not in fresh["body"]["accepted_reviews"]:
        raise ValueError("Fresh workspace review is required on exact successor")
    if ac.subject(baseline) != before or ac.subject(successor) != after:
        raise ValueError("Subject changed during replanning")
    body = {"schema": "mathos.atga-feature-handoff/1", "baseline": before, "subject": after,
            "target": target, "gate": "workspace", "feature_report_digest": expected_digest,
            "campaign_sha256": approved, "candidate_digest": candidate["digest"],
            "replan": fresh, "frontier": fresh["body"]["frontier"],
            "open_gates": fresh["body"]["open_gates"],
            "status": "reviewed-target" if not fresh["body"]["tasks"] else "next-campaign-review-required",
            "release_disposition": "HOLD", "execution_authorized": False,
            "source_mutation_authorized": False,
            "scope": "Exact multi-file transition and authenticated review-based replan; no automatic application or independent certification"}
    return {"body": body, "digest": ex.fingerprint(body)}


def continue_round(checkout, baseline, successor, artifacts, receipts, trust, previous,
                   expected_digest, request, approved, next_campaign, next_approved,
                   expected_handoff, *, submissions=None, target="unified", allow_run=False):
    """Resume the existing single-literal cycle from a freshly verified feature handoff."""
    if allow_run is not True:
        raise ValueError("Explicit experimental execution opt-in required")
    inputs = (checkout, baseline, successor, artifacts, receipts, trust,
              previous, expected_digest, request, approved)
    opts = {"submissions": submissions, "target": target}
    fresh = handoff(*inputs, **opts)
    if not ex.valid_sha(expected_handoff) or fresh["digest"] != expected_handoff:
        raise ValueError("Stale or unapproved handoff")
    ex.validate_campaign(next_campaign, next_approved, fresh["body"]["replan"])
    round_packet = cycle.step(checkout, successor, artifacts, receipts, trust,
                              next_campaign, next_approved, target=target, allow_run=True)
    if round_packet["body"]["replan_digest"] != fresh["body"]["replan"]["digest"]:
        raise ValueError("Round plan differs from approved handoff")
    if planner.canonical(handoff(*inputs, **opts)) != planner.canonical(fresh):
        raise ValueError("Handoff changed during execution")
    body = {"schema": "mathos.atga-feature-continuation/1", "handoff_digest": fresh["digest"],
            "round": round_packet, "status": round_packet["body"]["status"],
            "release_disposition": "HOLD", "execution_authorized": False,
            "source_mutation_authorized": False}
    return {"body": body, "digest": ex.fingerprint(body)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("checkout", "baseline", "successor", "artifacts", "receipts", "trust", "report", "campaign"):
        p.add_argument(name, type=Path)
    p.add_argument("--report-sha256", required=True)
    p.add_argument("--approve-sha256", required=True)
    p.add_argument("--submissions", type=Path)
    p.add_argument("--target", choices=sorted(ac.gaps.TARGETS), default="unified")
    p.add_argument("--next-campaign", type=Path)
    p.add_argument("--next-approve-sha256")
    p.add_argument("--handoff-sha256")
    p.add_argument("--allow-experimental-run", action="store_true")
    args = p.parse_args()
    try:
        roots = [args.baseline.resolve(strict=True), args.successor.resolve(strict=True)]
        paths = [args.artifacts, args.receipts, args.trust, args.report, args.campaign]
        paths += [v for v in (args.submissions, args.next_campaign) if v is not None]
        if any(path.resolve(strict=True).is_relative_to(root) for path in paths for root in roots):
            raise ValueError("Review material must be outside both checkouts")
        if args.trust.stat().st_mode & 0o077:
            raise ValueError("Trust policy must be private")
        inputs = (args.checkout, *roots, args.artifacts, ex.read_json(args.receipts),
                  ex.read_json(args.trust), ex.read_json(args.report), args.report_sha256,
                  ex.read_json(args.campaign), args.approve_sha256)
        opts = {"submissions": ex.read_json(args.submissions) if args.submissions else None,
                "target": args.target}
        if args.next_campaign:
            result = continue_round(*inputs, ex.read_json(args.next_campaign), args.next_approve_sha256,
                                    args.handoff_sha256, **opts, allow_run=args.allow_experimental_run)
        else:
            if args.allow_experimental_run or args.next_approve_sha256 or args.handoff_sha256:
                raise ValueError("Next campaign required")
            result = handoff(*inputs, **opts)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 1 if result["body"]["status"] == "no-passing-candidate" else 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError, RecursionError):
        p.exit(1, "Feature transition rejected; no application authorized\n")


if __name__ == "__main__":
    raise SystemExit(main())
