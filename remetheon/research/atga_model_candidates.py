"""Offline model-generated workspace candidate intake and isolated comparison.

External agents supply complete UTF-8 assets, not commands or validation code.
Only new workspace HTML and JS are editable; server and legacy integration
are deterministic. Imported authorship is not authenticated. Never auto-apply.
"""
import argparse
import difflib
import json
from pathlib import Path
import re
import subprocess

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_advisory as advisory
from remetheon.research import atga_execute as ex
from remetheon.research import atga_feature_execute as fx
from remetheon.research import atga_repair as planner
from remetheon.research import atga_synthesis as syn

ASSETS = ("mathos/workspace_assets/index.html", "mathos/workspace_assets/workspace.js")
MAX_ASSET = 64 * 1024
MAX_PROPOSALS = 4
MAX_MODELS = 4


def context(checkout, source):
    request, candidate = fx.prepare(checkout, source)
    # No existing repository source, private logs or credentials included.
    assets = {r["path"]: r["content"] for r in candidate["body"]["files"] if r["path"] in ASSETS}
    body = {"schema": "mathos.atga-model-context/1", "gate": "workspace",
            "subject": request["campaign"]["subject"],
            "base_campaign_sha256": request["sha256"],
            "editable_assets": list(ASSETS), "reference_assets": assets,
            "max_asset_bytes": MAX_ASSET,
            "contract": ["Return both complete UTF-8 LF-terminated assets only.",
                         "Preserve /workspace.js and /api/solve same-origin integration.",
                         "Preserve labeled problem input, solve/clear controls, status and result.",
                         "No external resources, credentials, persistent storage or raw HTML rendering.",
                         "Preserve bounded page-local history and ignore stale results after clear.",
                         "Do not supply Python, commands, dependencies or test changes."],
            "release_disposition": "HOLD", "execution_authorized": False}
    return {"body": body, "digest": ex.fingerprint(body)}


def normalize(proposal, ctx, base):
    if (type(proposal) is not dict or set(proposal) != {"provider", "model", "context_sha256", "assets"}
            or proposal["context_sha256"] != ctx["digest"]):
        raise ValueError("Invalid or stale proposal envelope")
    provider, model = proposal["provider"], proposal["model"]
    if type(provider) is not str or provider not in advisory.PROVIDERS or not advisory.model_allowed(provider, model):
        raise ValueError("Invalid provider or model identifier")
    assets = proposal["assets"]
    if type(assets) is not dict or set(assets) != set(ASSETS):
        raise ValueError("Only the two exact workspace assets are editable")
    for value in assets.values():
        if (type(value) is not str or not value.strip() or not value.endswith("\n")
                or "\r" in value or "\0" in value or len(value.encode("utf-8")) > MAX_ASSET):
            raise ValueError("Invalid asset encoding or size")
    if assets == ctx["body"]["reference_assets"]:
        raise ValueError("Proposal must differ from reference")
    body = json.loads(planner.canonical(base["body"]))
    for row in body["files"]:
        if row["path"] in assets:
            data = assets[row["path"]]
            row["content"] = data
            row["after_sha256"] = ex.sha(data.encode())
    # The existing-file diff is retained exactly; rebuild all three additions.
    # Use the deterministic base patch's first file segment, never model diff text.
    marker = "--- /dev/null\n"
    prefix = base["body"]["patch"].split(marker, 1)[0]
    patch = prefix + "".join("".join(difflib.unified_diff([], row["content"].splitlines(keepends=True),
                   "/dev/null", "b/" + row["path"])) for row in body["files"] if row["operation"] == "add")
    body.update(generator="external-model-assets/1", patch=patch, patch_sha256=ex.sha(patch.encode()))
    return {"body": body, "digest": ex.fingerprint(body)}


def prepare(checkout, source, submissions):
    ctx = context(checkout, source)
    base_request, base = fx.prepare(checkout, source)
    if ctx["body"]["base_campaign_sha256"] != base_request["sha256"]:
        raise ValueError("Baseline changed")
    if type(submissions) is not list or not 1 <= len(submissions) <= MAX_PROPOSALS:
        raise ValueError("One to four proposals required")
    rows, candidates, seen = [], [], set()
    for proposal in submissions:
        candidate = normalize(proposal, ctx, base)
        identity = (proposal["provider"], proposal["model"])
        if identity in seen:
            raise ValueError("Duplicate provider/model")
        seen.add(identity)
        if candidate["digest"] in {c["digest"] for c in candidates}:
            raise ValueError("Duplicate candidate")
        candidates.append(candidate)
        rows.append({"provider": identity[0], "model": identity[1],
                     "submission_sha256": ex.fingerprint(proposal), "candidate_digest": candidate["digest"],
                     "asset_bytes": sum(len(v.encode()) for v in proposal["assets"].values())})
    campaign = {"schema": "mathos.atga-model-campaign/1", "context_sha256": ctx["digest"],
                "base_campaign": base_request, "proposals": rows,
                "selection": "smallest-passing-asset-byte-count-then-digest"}
    return {"campaign": campaign, "sha256": ex.fingerprint(campaign)}, candidates


def execute(checkout, source, submissions, request, approved, *, allow_run=False):
    if allow_run is not True:
        raise ValueError("Explicit experimental execution opt-in required")
    fresh, candidates = prepare(checkout, source, submissions)
    if not ex.valid_sha(approved) or approved != fresh["sha256"] or planner.canonical(request) != planner.canonical(fresh):
        raise ValueError("Exact fresh campaign approval required")
    campaign = fresh["campaign"]["base_campaign"]["campaign"]
    modules = ex.pinned_modules(checkout)
    modules["feature_runner.py"] = fx.RUNNER.encode()
    code, probe = ex.invoke(modules, "isolation.py", ["--probe"], 30)
    if code != 0 or probe != fx.PROBE or probe["probe_passed"] is not True or probe["execution_authorized"] is not False:
        raise ValueError("Required isolation probe failed")
    attempts = []
    passing = []
    for index, candidate in enumerate(candidates):
        before, after = fx.snapshots(source, campaign, candidate)
        results = {}
        steps = [("baseline-regression", before, fx.GATES["regression"], 42)]
        steps += [(k, after, v, 0) for k, v in fx.GATES.items()]
        for name, snapshot, script, expected in steps:
            results[name] = (fx.checked_gate(modules, snapshot, script, expected)
                             if all(r["status"] == "passed" for r in results.values())
                             else {"status": "blocked"})
        passed = all(row["status"] == "passed" for row in results.values())
        row = fresh["campaign"]["proposals"][index]
        attempts.append({**row, "results": results, "status": "fixture-pass" if passed else "failed"})
        if passed:
            passing.append((row["asset_bytes"], row["candidate_digest"], index))
    again, again_candidates = prepare(checkout, source, submissions)
    if planner.canonical((again, again_candidates)) != planner.canonical((fresh, candidates)):
        raise ValueError("Source, proposal or campaign changed")
    selected = min(passing)[2] if passing else None
    body = {"schema": "mathos.atga-model-comparison/1", "campaign_sha256": approved,
            "subject": campaign["subject"], "gate": "workspace", "probe": probe,
            "tru_commit": planner.TRU_COMMIT, "module_pins": ex.PINS,
            "attempts": attempts, "selected_index": selected,
            "status": "candidate-review-required" if selected is not None else "no-passing-candidate",
            "verified_gate_count": 0, "release_disposition": "HOLD",
            "execution_authorized": False, "source_mutation_authorized": False,
            "scope": "Static asset fixtures only; untrusted JS/HTML not executed; browser and security review required"}
    if selected is not None:
        body["candidate"] = candidates[selected]
    return {"body": body, "digest": ex.fingerprint(body)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("--submissions", type=Path)
    p.add_argument("--campaign", type=Path)
    p.add_argument("--approve-sha256")
    p.add_argument("--allow-experimental-run", action="store_true")
    args = p.parse_args()
    try:
        if args.campaign:
            if not args.submissions:
                raise ValueError("Submissions required")
            result = execute(args.checkout, args.source, ex.read_json(args.submissions),
                             ex.read_json(args.campaign), args.approve_sha256,
                             allow_run=args.allow_experimental_run)
        elif args.approve_sha256 or args.allow_experimental_run:
            raise ValueError("Campaign required")
        elif args.submissions:
            result, _ = prepare(args.checkout, args.source, ex.read_json(args.submissions))
        else:
            result = context(args.checkout, args.source)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 1 if result.get("body", {}).get("status") == "no-passing-candidate" else 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError, RecursionError):
        p.exit(1, "Model candidate rejected; no application authorized\n")


if __name__ == "__main__":
    raise SystemExit(main())
