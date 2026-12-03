"""Plan a repository-wide identity migration without rewriting history.

The default is read-only. Apply only in a clean, separately reviewed branch.
Historical evidence and legal notices require explicit separate decisions.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile

OLD = "math" + "os"
PATTERN = re.compile(OLD, re.IGNORECASE)
MAX_FILE = 16 * 1024 * 1024
BRIDGE_NAMES = ("__init__", "math_engine", "agents", "ai_engine", "core", "cli", "web")
BRIDGE_MARKER = b'"""Transitional import for existing research consumers; implementation lives in remetheon."""\n'


# Known research compatibility aliases are retained, not overwritten.
RESEARCH_BRIDGES = frozenset("""
pnp_algebra_frontier pnp_certificate_routes pnp_compositional pnp_constraint_algebra
pnp_evidence_benchmark pnp_evidence_scheduler pnp_failure_synthesis pnp_outcome_engine
pnp_outcome_registry pnp_recursive_frontier pnp_recursive_separators pnp_reduction_portfolio
pnp_resolution_refutation pnp_structural_kernel pnp_triple_parity pnp_unified_portfolio
pnp_abstraction_frontier pnp_adaptive_decision pnp_adaptive_frontier
pnp_analogy pnp_analogy_frontier pnp_budget_scheduler
pnp_budget_scheduler_frontier pnp_certified_learning pnp_composite_paths
pnp_composite_paths_frontier pnp_external_satlib pnp_external_satlib_frontier
pnp_external_satlib_reference pnp_guarded_library_portfolio pnp_guarded_library_portfolio_frontier
pnp_guarded_paths pnp_guarded_paths_frontier pnp_guided_frontier
pnp_guided_inference pnp_implication_paths pnp_implication_paths_frontier
pnp_knowledge_frontier pnp_knowledge_library pnp_learned_gate
pnp_learned_gate_frontier pnp_learning_frontier pnp_library_ablation
pnp_library_adaptive pnp_library_adaptive_frontier pnp_library_admission
pnp_library_admission_frontier pnp_library_canonical pnp_library_canonical_frontier
pnp_library_failure_cones pnp_library_failure_cones_frontier pnp_library_frontier
pnp_library_guard_refinement pnp_library_guard_refinement_frontier pnp_library_incidence
pnp_library_incidence_frontier pnp_library_lemma_macros pnp_library_lemma_macros_frontier
pnp_library_memo pnp_library_memo_frontier pnp_library_orbit_split
pnp_library_orbit_split_frontier pnp_proof_abstraction pnp_proof_library
pnp_schema_portfolio pnp_schema_portfolio_frontier pnp_semantic_frontier
pnp_semantic_implication pnp_signed_horn pnp_signed_horn_frontier
""".split())


def research_bridge(name, raw):
    path = Path(name)
    if path.parent.as_posix() != OLD + "/research" or path.suffix != ".py" or path.stem not in RESEARCH_BRIDGES:
        return False
    try:
        lines = raw.decode("utf-8").splitlines()
    except UnicodeError:
        return False
    if not lines or not re.fullmatch(r'"""Transitional [^"\n]+"""', lines[0]):
        return False
    body = "\n".join(line for line in lines[1:] if line.strip())
    prefix = "import sys\nfrom remetheon.research import " + path.stem + " as _implementation\n"
    alias = "sys.modules[__name__] = _implementation"
    cli = 'if __name__ == "__main__":\n    raise SystemExit(_implementation.main())\n'
    return body in (prefix + alias, prefix + cli + alias,
                    prefix + cli + "else:\n    " + alias)


def rename(value, *, path=False):
    def replacement(match):
        token = match.group()
        if token.isupper():
            return "REMETHEON"
        if token.islower():
            return "remetheon"
        return "Remetheon"
    if not path:
        value = re.sub(r"(?i)(\btltmgnt/)" + OLD + r"(?=/|[\s#?)]|$)",
                       r"\g<1>REMETHEON-AI", value)
    return PATTERN.sub(replacement, value)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, timeout=60).stdout


# Frozen SATLIB datasets and independent acceptance entry points must retain
# their original paths and bytes. A rename candidate is not a proof migration.
FROZEN_PNP_PATHS = frozenset({
    OLD + "/research/pnp_bucket_cdcl_heldout.json",
    OLD + "/research/pnp_color_domain_heldout.json",
    OLD + "/research/pnp_coloring_heldout.json",
    OLD + "/research/pnp_domain_first_heldout.json",
    OLD + "/research/pnp_external_satlib_manifest.json",
    OLD + "/research/pnp_focused_sat_heldout.json",
    OLD + "/research/pnp_indexed_rup_heldout.json",
    OLD + "/research/pnp_v18_frozen_external_manifest.json",
    ".github/workflows/pnp-v18-frozen-external.yml",
    "tests/independent_pnp_v18_frozen_frontier.py",
})


def protected(path, text):
    if path in FROZEN_PNP_PATHS:
        return "frozen-pnp-evidence-contract"
    name = Path(path).name.lower()
    if name.startswith(("license", "notice", "copyright")):
        return "legal-notice"
    if path.startswith(("evidence/", "evidence_tect/")):
        return "historical-evidence"
    if path.endswith(".json") and re.search(r'"[^"]*(?:sha256|digest|signature|fingerprint)[^"]*"\s*:', text, re.I):
        return "digest-or-signature-bearing-record"
    return None


def rewrite_docx(data):
    """Replace contiguous XML strings; flag possible split-run references."""
    output = io.BytesIO()
    residual = False
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        if sum(item.file_size for item in source.infolist()) > 64 * 1024 * 1024:
            raise ValueError("Expanded document too large")
        with zipfile.ZipFile(output, "w") as dest:
            for item in source.infolist():
                raw = source.read(item)
                if item.filename.endswith((".xml", ".rels")):
                    text = raw.decode("utf-8")
                    updated = rename(text)
                    # A word split across runs may survive a literal replacement.
                    from xml.etree import ElementTree as ET
                    root = ET.fromstring(updated)
                    combined = "".join(root.itertext())
                    if PATTERN.search(combined):
                        residual = True
                    raw = updated.encode("utf-8")
                elif PATTERN.search(item.filename):
                    residual = True
                dest.writestr(item, raw)
    return output.getvalue(), residual


def plan(root):
    root = Path(root).resolve(strict=True)
    if Path(git(root, "rev-parse", "--show-toplevel").decode().strip()) != root:
        raise ValueError("Use repository root")
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Clean checkout required")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    tracked = git(root, "ls-files", "-z").decode().split("\0")[:-1]
    rows, blocked, changes = [], [], {}
    destinations = {}
    for name in sorted(tracked):
        file = root / name
        if (file.is_symlink() or any(p.is_symlink() for p in file.parents if p != root and p.is_relative_to(root))
                or not file.is_file() or file.stat().st_size > MAX_FILE):
            blocked.append({"path": name, "reason": "unsupported-file"})
            continue
        raw = file.read_bytes()
        target = rename(name, path=True)
        # Retain explicitly identified compatibility files pending consumer migration.
        # A normal conflicting implementation must still fail closed.
        if (name in {OLD + "/" + n + ".py" for n in BRIDGE_NAMES}
                and (root / target).is_file() and target != name
                and (raw.startswith(BRIDGE_MARKER)
                     or (name == OLD + "/__init__.py" and
                         raw == (root / target).read_bytes()))):
            blocked.append({"path": name, "reason": "transitional-import-review"})
            continue
        if (target != name and target in tracked and (root / target).is_file()
                and not (root / target).is_symlink()
                and not any(p.is_symlink() for p in (root / target).parents
                            if p != root and p.is_relative_to(root))
                and research_bridge(name, raw)):
            blocked.append({"path": name, "reason": "transitional-research-import-review"})
            continue
        # Both research package initializers are currently docstring-only.
        # Preserve the exact known pair for manual review, never overwrite either.
        if (name == OLD + "/research/__init__.py"
                and target == "remetheon/research/__init__.py"
                and target in tracked and not (root / target).is_symlink()
                and not (root / target).parent.is_symlink()
                and (root / target).is_file()
                and raw == b'"""Bounded mathematical research probes; not Millennium proof certification."""\n'
                and (root / target).read_bytes() == b'"""Scoped mathematical research and governed repair; not theorem certification."""\n'):
            blocked.append({"path": name, "reason": "research-package-initializer-review"})
            continue
        if target in destinations and destinations[target] != name:
            raise ValueError("Destination collision: " + target)
        destinations[target] = name
        try:
            if name.lower().endswith(".docx"):
                updated, residual = rewrite_docx(raw)
                # Do not repack documents whose relevant XML did not change.
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    has_old = any(PATTERN.search(z.read(i).decode("utf-8"))
                                  for i in z.namelist() if i.endswith((".xml", ".rels")))
                if not has_old:
                    updated = raw
                if residual:
                    blocked.append({"path": name, "reason": "split-run-document-review"})
                    continue
                if updated != raw:
                    blocked.append({"path": name, "reason": "document-layout-and-provenance-review"})
                    continue
            else:
                text = raw.decode("utf-8")
                if "\0" in text:
                    raise UnicodeError("Binary content")
                updated = rename(text).encode("utf-8")
                reason = protected(name, text)
                if reason and (updated != raw or target != name):
                    blocked.append({"path": name, "reason": reason})
                    continue
        except (UnicodeError, zipfile.BadZipFile, ValueError):
            blocked.append({"path": name, "reason": "manual-binary-or-format-review"})
            continue
        if updated != raw or target != name:
            rows.append({"path": name, "destination": target, "before": digest(raw), "after": digest(updated)})
            changes[name] = (target, updated)
    for name, (target, _) in changes.items():
        if any(p.is_symlink() for p in (root / target).parents if p != root and p.is_relative_to(root)):
            raise ValueError("Destination symlink ancestor")
        if target != name and ((root / target).exists() or (root / target).is_symlink()):
            raise ValueError("Existing destination: " + target)
    body = {"schema": "remetheon.brand-migration/1", "subject": head,
            "tracked_files": len(tracked), "changes": rows, "manual_review": blocked,
            "release_disposition": "HOLD", "scope": "Working-tree candidate only; historical commits retained"}
    return {"body": body, "digest": digest(json.dumps(body, sort_keys=True, separators=(",", ":")).encode())}, changes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--approve-sha256")
    p.add_argument("--allow-reviewed-residuals", action="store_true")
    args = p.parse_args()
    root = args.root.resolve(strict=True)
    packet, changes = plan(root)
    if args.apply:
        if packet["digest"] != args.approve_sha256:
            p.error("Exact reviewed migration digest required")
        if packet["body"]["manual_review"] and not args.allow_reviewed_residuals:
            p.error("Manual review entries remain; no files modified")
        branch = git(root, "branch", "--show-current").decode().strip()
        if not branch or branch in ("main", "master"):
            p.error("Use a separate named review branch")
        # This is a working-tree migration, not an atomic transaction. Review in a disposable branch.
        if git(root, "status", "--porcelain", "--untracked-files=all") or git(root, "rev-parse", "HEAD").decode().strip() != packet["body"]["subject"]:
            p.error("Subject changed before application")
        for name, (target, data) in changes.items():
            old, new = root / name, root / target
            new.parent.mkdir(parents=True, exist_ok=True)
            if old != new:
                old.rename(new)
            new.write_bytes(data)
        # Empty obsolete directories are not tracked by Git.
    print(json.dumps(packet, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
