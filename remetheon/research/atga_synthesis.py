"""Bounded deterministic feature synthesis for the workspace gate.

Produces reviewable multi-file candidates, not arbitrary model-generated code.
No source mutation, shell execution, provider calls, gate closure or deployment.
"""
import argparse
import difflib
import json
from pathlib import Path

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_execute as ex
from remetheon.research import atga_repair as planner

TEMPLATES = Path(__file__).with_name("feature_templates")
FILES = {
    "mathos/workspace.py": "workspace.py.txt",
    "mathos/workspace_assets/index.html": "workspace.html.txt",
    "mathos/workspace_assets/workspace.js": "workspace.js.txt",
}
WEB = "mathos/web.py"
ANCHOR = '<p>Offline mathematical engine — no API key required.</p>'
LINK = ANCHOR + '\n<p>Optional local learner workspace: start <code>python -m mathos.workspace</code> and visit http://127.0.0.1:8001.</p>'


def synthesize(checkout, source):
    """Derive an exact candidate against a clean reviewed baseline."""
    root = Path(source).resolve(strict=True)
    subject = ac.subject(root)
    plan = planner.plan(checkout)
    if "workspace" not in {t["gate"] for t in plan["body"]["tasks"] if t["status"] == "review-required"}:
        raise ValueError("Workspace gate is not actionable")
    original = ex.read_source(root, WEB)
    entry = ac.git(root, "ls-tree", subject["commit"], "--", WEB).decode().strip()
    if not entry.startswith("100644 blob ") or not entry.endswith("\t" + WEB) or entry.split()[2] != planner.blob_id(original):
        raise ValueError("Baseline source differs from regular committed blob")
    text = original.decode("utf-8")
    if text.count(ANCHOR) != 1 or LINK in text:
        raise ValueError("Unsupported baseline anchor or existing feature")
    revised = text.replace(ANCHOR, LINK, 1)
    if len(revised.encode()) > ex.MAX_FILE:
        raise ValueError("Candidate exceeds file limit")
    rows = [{"path": WEB, "operation": "modify", "before_sha256": ex.sha(original),
             "after_sha256": ex.sha(revised.encode()), "content": revised}]
    for path, template in sorted(FILES.items()):
        candidate = root / path
        if candidate.exists() or candidate.is_symlink() or ac.git(root, "ls-tree", subject["commit"], "--", path):
            raise ValueError("Refuse overwrite of existing feature path")
        # Reject symlink ancestors even if the new path does not exist.
        if any(p.is_symlink() for p in candidate.parents if p != root and p.is_relative_to(root)):
            raise ValueError("Symlink ancestor")
        data = ex.read_source(TEMPLATES, template)
        rows.append({"path": path, "operation": "add", "before_sha256": None,
                     "after_sha256": ex.sha(data), "content": data.decode("utf-8")})
    if ac.subject(root) != subject:
        raise ValueError("Subject changed during synthesis")
    patch = "".join("".join(difflib.unified_diff(
        text.splitlines(keepends=True) if row["operation"] == "modify" else [],
        row["content"].splitlines(keepends=True),
        "a/" + row["path"] if row["operation"] == "modify" else "/dev/null",
        "b/" + row["path"])) for row in rows)
    body = {"schema": "mathos.atga-feature/1", "subject": subject,
            "planning_digest": plan["digest"], "gate": "workspace",
            "generator": "workspace-template/1", "tru_commit": planner.TRU_COMMIT,
            "files": rows, "patch": patch, "patch_sha256": ex.sha(patch.encode()),
            "acceptance": planner.ACCEPTANCE["workspace"],
            "status": "candidate-review-required", "verified_gate_count": 0,
            "release_disposition": "HOLD", "execution_authorized": False,
            "source_mutation_authorized": False}
    return {"body": body, "digest": ex.fingerprint(body)}


def verify(checkout, source, packet):
    return planner.canonical(packet) == planner.canonical(synthesize(checkout, source))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("--verify", type=Path)
    args = p.parse_args()
    try:
        result = synthesize(args.checkout, args.source)
        if args.verify:
            if planner.canonical(result) != planner.canonical(ex.read_json(args.verify)):
                p.exit(1, "Candidate failed exact replay\n")
            print("Candidate reproduced; release HOLD")
        else:
            print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError):
        p.exit(1, "Feature synthesis rejected; no source mutation\n")


if __name__ == "__main__":
    main()
