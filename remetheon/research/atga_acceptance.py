"""Governed interface acceptance and recursive replanning.

Two separately configured reviewer keys authenticate exact release-scoped
review statements. Authentication is not proof of reviewer independence,
test execution or mathematical correctness. No code is applied or deployed.
"""
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import re
import subprocess

from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.tga_level6 import report, replay
from remetheon.research import atga_repair as planner
from remetheon.research import atga_execute as ex
from remetheon.research import interface_gaps as gaps

DOMAIN = b"mathos.atga-acceptance/1\0"
ROLES = ("technical", "independent")
CRITERIA = {
    "workspace": ("responsive-navigation", "session-isolation", "keyboard-access"),
    "notation": ("notation-roundtrip", "expression-verification"),
    "capture": ("upload-limits", "ocr-correction", "user-confirmation"),
    "canvas": ("pointer-editing", "undo", "region-selection", "keyboard-alternative"),
    "voice": ("permission-denial", "transcript-confirmation", "nonvoice-alternative"),
    "tutor": ("context-retention", "progressive-hints", "unsupported-problems"),
    "verification": ("step-replay", "unchecked-and-rejected-results"),
    "learning": ("curriculum-grounding", "private-progress", "instructor-review"),
    "privacy": ("security-review", "privacy-review", "accessibility-review"),
    "research": ("authorized-evidence-navigation", "proof-scope"),
}
MAX_ARTIFACTS = 64
MAX_ARTIFACT_BYTES = 8 * 1024 * 1024


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, timeout=15).stdout


def subject(root):
    root = Path(root).resolve(strict=True)
    if Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve() != root:
        raise ValueError("Expected repository root")
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Acceptance requires clean tracked and untracked checkout")
    commit = git(root, "rev-parse", "HEAD").decode().strip()
    tree = git(root, "rev-parse", "HEAD^{tree}").decode().strip()
    if any(not re.fullmatch(r"[0-9a-f]{40}", value) for value in (commit, tree)):
        raise ValueError("Unsupported Git object format")
    return {"commit": commit, "tree": tree}


def trust_keys(trust):
    """Trust configuration must originate outside the candidate/evidence bundle."""
    if type(trust) is not dict or set(trust) != {"schema", "reviewers", "revoked"} or trust["schema"] != "mathos.atga-trust/1":
        raise ValueError("Invalid trust policy")
    reviewers, revoked = trust["reviewers"], trust["revoked"]
    if (type(reviewers) is not dict or set(reviewers) != set(ROLES)
            or type(revoked) is not list or len(revoked) > 1000
            or any(not ex.valid_sha(v) for v in revoked) or len(set(revoked)) != len(revoked)):
        raise ValueError("Invalid reviewer or revocation policy")
    keys = {}
    identities = set()
    for role in ROLES:
        row = reviewers[role]
        if (type(row) is not dict or set(row) != {"id", "key"}
                or type(row["id"]) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", row["id"])
                or not ex.valid_sha(row["key"])):
            raise ValueError("Invalid reviewer key")
        identities.add(row["id"])
        keys[role] = bytes.fromhex(row["key"])
    if len(identities) != 2 or len(set(keys.values())) != 2:
        raise ValueError("Distinct configured reviewers and keys required")
    return keys


def mac(statement, role, identity, key):
    payload = {"role": role, "reviewer": identity, "statement": statement}
    return hmac.new(key, DOMAIN + planner.canonical(payload).encode(), hashlib.sha256).hexdigest()


def verify_statement(statement, current, artifact_root):
    expected = {"schema", "subject", "gate", "criteria", "artifacts", "decision"}
    if type(statement) is not dict or set(statement) != expected or statement["schema"] != "mathos.atga-review/1":
        raise ValueError("Invalid review statement")
    gate = statement["gate"]
    if (type(gate) is not str or gate not in CRITERIA or statement["subject"] != current
            or statement["decision"] != "accept"):
        raise ValueError("Wrong release, gate or decision")
    criteria, artifacts = statement["criteria"], statement["artifacts"]
    if (type(criteria) is not dict or set(criteria) != set(CRITERIA[gate])
            or type(artifacts) is not dict or not 1 <= len(artifacts) <= MAX_ARTIFACTS
            or any(not ex.valid_path(k) or not ex.valid_sha(v) for k, v in artifacts.items())
            or any(type(paths) is not list or not paths
                   or any(type(p) is not str or p not in artifacts for p in paths)
                   or len(set(paths)) != len(paths) for paths in criteria.values())):
        raise ValueError("Incomplete criterion evidence")
    if set(artifacts) != {p for paths in criteria.values() for p in paths}:
        raise ValueError("Unreferenced artifact")
    root = Path(artifact_root).resolve(strict=True)
    total = 0
    for path, expected_digest in artifacts.items():
        data = ex.read_source(root, path)
        total += len(data)
        if not data or total > MAX_ARTIFACT_BYTES or ex.sha(data) != expected_digest:
            raise ValueError("Evidence artifact mismatch")
    return gate


def accepted_reviews(current, artifact_root, receipts, trust):
    keys = trust_keys(trust)
    if type(receipts) is not list or len(receipts) > len(gaps.GATES):
        raise ValueError("Invalid receipt collection")
    accepted = {}
    seen = set()
    for receipt in receipts:
        if type(receipt) is not dict or set(receipt) != {"statement", "signatures"}:
            raise ValueError("Invalid receipt")
        statement, signatures = receipt["statement"], receipt["signatures"]
        identity = ex.fingerprint(statement)
        if identity in trust["revoked"]:
            # Revoked receipts never confer acceptance; descendants are reopened below.
            continue
        gate = verify_statement(statement, current, artifact_root)
        if gate in seen or type(signatures) is not dict or set(signatures) != set(ROLES):
            raise ValueError("Duplicate gate or incomplete reviewer signatures")
        seen.add(gate)
        for role in ROLES:
            reviewer = trust["reviewers"][role]["id"]
            expected = mac(statement, role, reviewer, keys[role])
            supplied = signatures[role]
            if not ex.valid_sha(supplied) or not hmac.compare_digest(supplied, expected):
                raise ValueError("Review authentication failed")
        accepted[gate] = identity
    # A signed descendant cannot close while any scheduling prerequisite is open.
    closed = {}
    while True:
        eligible = {k: v for k, v in accepted.items()
                    if k not in closed and set(gaps.PREREQUISITES[k]) <= set(closed)}
        if not eligible:
            break
        closed.update(eligible)
    return closed, {k: v for k, v in accepted.items() if k not in closed}


def replan(checkout, source, artifacts, receipts, trust, *, target="unified", costs=None, risk_weight=1):
    if target not in gaps.TARGETS:
        raise ValueError("Unknown target")
    if costs is None:
        costs = dict.fromkeys(gaps.GATES, 1)
    if (type(costs) is not dict or set(costs) != set(gaps.GATES)
            or any(type(v) is not int or not 0 <= v <= 1000000 for v in costs.values())
            or type(risk_weight) is not int or not 0 <= risk_weight <= 1000000):
        raise ValueError("Invalid cost configuration")
    current = subject(source)
    pinned = planner.pinned_source(checkout)
    closed, blocked_reviews = accepted_reviews(current, artifacts, receipts, trust)
    for gate in set(closed) | set(blocked_reviews):
        path = gaps.GATES[gate][2]
        entry = git(source, "ls-tree", "HEAD", "--", path).decode().strip()
        if not entry.startswith(("100644 blob ", "100755 blob ")) or not entry.endswith("\t" + path):
            raise ValueError("Reviewed gate source is not a regular tracked file")
    nodes = gaps.graph()
    for gate, identity in closed.items():
        nodes[gate] = Claim(gaps.GATES[gate][0], "established_external",
                            note="Authenticated operator-configured review: " + identity)
    packet = report(nodes, target)
    if packet.get("finite_oracle", {}).get("status") != "PASS":
        raise ValueError("TGA oracle did not pass")
    replay(packet)
    graph = {k: sorted(v) for k, v in gaps.PREREQUISITES.items()}
    remaining = set(gaps.GATES) - set(closed)
    routes = []
    for route in packet["minimal_completion_sets"]:
        pending = planner.prerequisites(route) & remaining
        advisory = planner.tru_analyze(pinned, graph, pending)
        footprint = advisory["report"]["affected"]
        cost = sum(costs[k] for k in pending)
        routes.append({"completion_set": route, "scheduled_set": sorted(pending),
                       "cost": cost, "impact_count": len(footprint),
                       "score": cost + risk_weight * len(footprint), "advisory": advisory})
    routes.sort(key=lambda r: (r["score"], r["scheduled_set"], r["completion_set"]))
    selected = routes[0]
    tasks = [{"gate": k, "source": gaps.GATES[k][2], "acceptance": planner.ACCEPTANCE[k],
              "prerequisites": graph[k], "open_prerequisites": sorted(set(graph[k]) & remaining),
              "status": "blocked" if set(graph[k]) & remaining else "review-required",
              "execution_authorized": False}
             for k in selected["advisory"]["report"]["affected"] if k in selected["scheduled_set"]]
    if subject(source) != current:
        raise ValueError("Source changed during evaluation")
    body = {"schema": "mathos.atga-replan/1", "subject": current, "target": target,
            "tru_commit": planner.TRU_COMMIT, "costs": costs, "risk_weight": risk_weight,
            "accepted_reviews": closed, "blocked_reviews": blocked_reviews,
            "revoked": sorted(trust["revoked"]), "reviewer_ids": {k: v["id"] for k, v in trust["reviewers"].items()},
            "review_accepted_gate_count": len(closed), "independently_measured_gate_count": 0,
            "open_gates": sorted(remaining), "tga": packet, "routes": routes, "selected": selected,
            "tasks": tasks, "frontier": [t["gate"] for t in tasks if t["status"] == "review-required"],
            "status": "modeled-target-reviewed" if not selected["scheduled_set"] else "review-required",
            "release_disposition": "HOLD", "execution_authorized": False,
            "scope": "Authenticated scoped review statements; no independent execution or production certification"}
    return {"body": body, "digest": ex.fingerprint(body)}


def verify(checkout, source, artifacts, receipts, trust, packet, **kwargs):
    return planner.canonical(packet) == planner.canonical(
        replan(checkout, source, artifacts, receipts, trust, **kwargs))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("artifacts", type=Path)
    p.add_argument("receipts", type=Path)
    p.add_argument("trust", type=Path)
    p.add_argument("--target", choices=sorted(gaps.TARGETS), default="unified")
    p.add_argument("--verify", type=Path)
    args = p.parse_args()
    try:
        source = args.source.resolve(strict=True)
        # Keep keys, review artifacts and receipts outside the candidate checkout.
        for path in (args.trust, args.receipts, args.artifacts):
            if path.resolve(strict=True).is_relative_to(source):
                raise ValueError("Review material must be outside candidate checkout")
        if args.trust.stat().st_mode & 0o077:
            raise ValueError("Trust policy must be private")
        inputs = (args.checkout, source, args.artifacts, ex.read_json(args.receipts), ex.read_json(args.trust))
        if args.verify:
            if not verify(*inputs, ex.read_json(args.verify), target=args.target):
                p.exit(1, "Replan did not reproduce\n")
            print("ATGA-R replan reproduced; release HOLD")
        else:
            print(json.dumps(replan(*inputs, target=args.target), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        p.exit(1, "Acceptance rejected; no gate update published\n")


if __name__ == "__main__":
    main()
