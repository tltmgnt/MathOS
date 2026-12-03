"""Bounded ATGA-R remediation across independently prepared, reviewed releases.

Every round recomputes acceptance and requires its own approved campaign.
A passing candidate never edits source or closes a gate. A later round
requires a separately committed candidate and fresh review of that release.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner

MAX_ROUNDS = 3


def clean_snapshot(source, files, current):
    """Check manifest against both worktree and exact committed regular blobs."""
    baseline = ex.snapshot(source, files)
    for name, data in baseline.items():
        entry = ac.git(source, "ls-tree", current["commit"], "--", name).decode().strip()
        if not entry.startswith(("100644 blob ", "100755 blob ")) or not entry.endswith("\t" + name):
            raise ValueError("Campaign file is not regular committed source")
        blob = entry.split()[2]
        if planner.blob_id(data) != blob:
            raise ValueError("Campaign bytes differ from committed source")
    return baseline


def assert_transition(previous, expected_digest, source, fresh):
    """Link a reviewed successor to the prior candidate, not just its status.

    expected_digest is an independently retained checkpoint identity.
    It does not authenticate prior execution; current acceptance and campaign
    approval are always independently required.
    """
    if (type(previous) is not dict or set(previous) != {"body", "digest"}
            or not ex.valid_sha(expected_digest) or previous["digest"] != expected_digest
            or ex.fingerprint(previous["body"]) != expected_digest):
        raise ValueError("Previous checkpoint digest mismatch")
    prior = previous["body"]
    if (prior.get("schema") != "mathos.atga-round/1"
            or prior.get("status") != "candidate-review-required"
            or prior.get("execution_authorized") is not False
            or prior.get("release_disposition") != "HOLD"):
        raise ValueError("Previous round has no eligible candidate")
    now = fresh["body"]
    if prior["target"] != now["target"]:
        raise ValueError("Target changed across cycle")
    if prior["gate"] not in now["accepted_reviews"] or not set(prior["accepted_before"]) <= set(now["accepted_reviews"]):
        raise ValueError("Fresh acceptance of candidate and previous gates required")
    parent = ac.git(source, "rev-list", "--parents", "-n", "1", now["subject"]["commit"]).decode().split()
    if parent != [now["subject"]["commit"], prior["subject"]["commit"]]:
        raise ValueError("Expected exact single-parent successor commit")
    # Disable rename detection so additions/deletions cannot be disguised.
    diff = ac.git(source, "diff-tree", "--no-commit-id", "--name-only",
                  "--no-renames", "-r", "-z", prior["subject"]["commit"], now["subject"]["commit"])
    path = prior["candidate"]["path"]
    if not ex.valid_path(path) or diff != path.encode() + b"\0":
        raise ValueError("Successor includes unrelated changes")
    candidate = ex.read_source(Path(source).resolve(strict=True), path)
    if ex.sha(candidate) != prior["candidate"]["sha256"]:
        raise ValueError("Successor does not contain selected candidate")
    old_entry = ac.git(source, "ls-tree", prior["subject"]["commit"], "--", path).decode().strip()
    new_entry = ac.git(source, "ls-tree", now["subject"]["commit"], "--", path).decode().strip()
    if (not old_entry.startswith(("100644 blob ", "100755 blob "))
            or not new_entry.startswith(old_entry.split()[0] + " blob ")
            or not new_entry.endswith("\t" + path)
            or planner.blob_id(candidate) != new_entry.split()[2]):
        raise ValueError("Successor changed source mode or committed bytes")


def step(checkout, source, artifacts, receipts, trust, campaign, approved, *,
         target="unified", previous=None, previous_digest=None, allow_run=False):
    """Recompute a review-bound plan and execute one approved frontier task."""
    if allow_run is not True:
        raise ValueError("Explicit experimental execution opt-in required")
    fresh = ac.replan(checkout, source, artifacts, receipts, trust, target=target)
    if (previous is None) != (previous_digest is None):
        raise ValueError("Both checkpoint and independently retained digest required")
    if previous is not None:
        assert_transition(previous, previous_digest, source, fresh)
    ex.validate_campaign(campaign, approved, fresh)
    current = fresh["body"]["subject"]
    baseline = clean_snapshot(source, campaign["files"], current)
    # Give the executor only a disposable approved snapshot, never the live repo.
    with tempfile.TemporaryDirectory(prefix="atga-cycle-") as tmp:
        staged = Path(tmp) / "source"
        ex.stage(staged, baseline)
        execution = ex._execute_planned(checkout, staged, campaign, approved, fresh)
    if clean_snapshot(source, campaign["files"], current) != baseline:
        raise ValueError("Original source changed")
    again = ac.replan(checkout, source, artifacts, receipts, trust, target=target)
    if planner.canonical(again) != planner.canonical(fresh):
        raise ValueError("Release or acceptance changed during execution")
    body = execution["body"]
    index = body["selected_index"]
    candidate = None
    if index is not None:
        data, patch = ex.candidate_patch(baseline[campaign["target"]], campaign["old"],
                                         campaign["replacements"][index], campaign["target"])
        candidate = {"path": campaign["target"], "sha256": ex.sha(data),
                     "patch_sha256": ex.sha(patch.encode())}
    result = {"schema": "mathos.atga-round/1", "subject": current, "target": target,
              "gate": campaign["gate"], "replan_digest": fresh["digest"],
              "accepted_before": sorted(fresh["body"]["accepted_reviews"]),
              "campaign_sha256": approved, "previous_digest": previous_digest,
              "execution": execution, "candidate": candidate,
              "status": "candidate-review-required" if candidate else "no-passing-candidate",
              "open_gates": fresh["body"]["open_gates"],
              "release_disposition": "HOLD", "execution_authorized": False,
              "source_mutation_authorized": False}
    return {"body": result, "digest": ex.fingerprint(result)}


def run(checkout, artifacts, trust, rounds, *, target="unified", allow_run=False,
        previous=None, previous_digest=None):
    """Process at most three preapproved release snapshots, stopping on failure.

    Each row supplies its own release, receipts, campaign and approval.
    The next release must contain the exact preceding candidate and fresh
    acceptance. No automatic commit, patch application or review generation.
    """
    if allow_run is not True or type(rounds) is not list or not 1 <= len(rounds) <= MAX_ROUNDS:
        raise ValueError("Explicit opt-in and one to three rounds required")
    if any(type(row) is not dict or set(row) != {"source", "receipts", "campaign", "approved"}
           for row in rounds):
        raise ValueError("Invalid round descriptor")
    checkpoints = []
    for row in rounds:
        checkpoint = step(checkout, row["source"], artifacts, row["receipts"], trust,
                          row["campaign"], row["approved"], target=target,
                          previous=previous, previous_digest=previous_digest, allow_run=True)
        checkpoints.append(checkpoint)
        if checkpoint["body"]["candidate"] is None:
            break
        previous, previous_digest = checkpoint, checkpoint["digest"]
    body = {"schema": "mathos.atga-cycle/1", "target": target, "rounds": checkpoints,
            "requested_rounds": len(rounds), "executed_rounds": len(checkpoints),
            "status": ("no-passing-candidate" if checkpoints[-1]["body"]["candidate"] is None
                       else "awaiting-successor-review"),
            "release_disposition": "HOLD", "execution_authorized": False}
    return {"body": body, "digest": ex.fingerprint(body)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("artifacts", type=Path)
    p.add_argument("receipts", type=Path)
    p.add_argument("trust", type=Path)
    p.add_argument("campaign", type=Path)
    p.add_argument("--approve-sha256", required=True)
    p.add_argument("--previous", type=Path)
    p.add_argument("--previous-sha256")
    p.add_argument("--target", choices=sorted(ac.gaps.TARGETS), default="unified")
    p.add_argument("--allow-experimental-run", action="store_true")
    args = p.parse_args()
    try:
        source = args.source.resolve(strict=True)
        paths = [args.artifacts, args.receipts, args.trust, args.campaign]
        if args.previous:
            paths.append(args.previous)
        if any(path.resolve(strict=True).is_relative_to(source) for path in paths):
            raise ValueError("Review and campaign inputs must be outside source")
        if args.trust.stat().st_mode & 0o077:
            raise ValueError("Trust policy must be private")
        result = step(args.checkout, source, args.artifacts, ex.read_json(args.receipts),
                      ex.read_json(args.trust), ex.read_json(args.campaign), args.approve_sha256,
                      target=args.target, previous=ex.read_json(args.previous) if args.previous else None,
                      previous_digest=args.previous_sha256, allow_run=args.allow_experimental_run)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["body"]["candidate"] else 1
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        p.exit(1, "Cycle rejected; no patch published\n")


if __name__ == "__main__":
    raise SystemExit(main())
