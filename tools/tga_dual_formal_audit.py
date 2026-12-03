"""Run pinned Lean and require the exact scoped declarations' axiom reports."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "formal/TGADualAcceptance.lean"
NAMES = (
    "grounded_contains_enabled", "grounded_contains_external", "grounded_closed",
    "grounded_least", "grounded_target_monotone", "completion_local_minimal",
    "blocker_local_minimal", "coverage_iff_no_uncovered",
    "completion_characterization", "blocker_characterization", "dual_acceptance",
)
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(output):
    rows = {}
    for name in NAMES:
        target = "TGADual." + name
        pattern = r"['\x60]?" + re.escape(target) + r"['\x60]?\s+(does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])"
        matches = list(re.finditer(pattern, output))
        require(len(matches) == 1, "missing or repeated axiom report: " + target)
        raw = matches[0].group(2)
        names = [] if raw is None or not raw.strip() else [v.strip() for v in raw.split(",")]
        require(len(set(names)) == len(names) and set(names) <= ALLOWED,
                "unapproved axiom: " + target)
        rows[target] = sorted(names)
    return rows


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    source = SOURCE.read_bytes()
    ver = subprocess.run(["lean", "--version"], capture_output=True, text=True, timeout=15)
    require(ver.returncode == 0 and ver.stdout.startswith("Lean (version 4.14.0"),
            "wrong Lean toolchain")
    result = subprocess.run(["lean", "-DwarningAsError=true", str(SOURCE)],
                            capture_output=True, text=True, timeout=120)
    (output / "lean-stdout.txt").write_text(result.stdout, encoding="utf-8")
    (output / "lean-stderr.txt").write_text(result.stderr, encoding="utf-8")
    require(result.returncode == 0, "Lean compilation failed")
    rows = parse(result.stdout)
    require(SOURCE.read_bytes() == source, "source changed")
    subject = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD^{tree}"], text=True).strip()
    report = {"schema": "remetheon.tga.dual-formal/1", "subject": subject, "tree": tree,
              "source_sha256": hashlib.sha256(source).hexdigest(), "lean_version": ver.stdout.strip(),
              "theorem_axioms": rows, "theorem_count": len(rows),
              "scope": "abstract least closure and dual-family acceptance, conditional on monotonicity and no uncovered selection",
              "python_refinement_verified": False, "cnf_search_verified": False,
              "mathematical_certification": "NOT_CERTIFIED", "perfect_rating_earned": False,
              "release_disposition": "HOLD"}
    (output / "summary.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (output / "SHA256SUMS").write_text("".join(
        hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n"
        for p in sorted(output.iterdir())))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    run(p.parse_args().output)
