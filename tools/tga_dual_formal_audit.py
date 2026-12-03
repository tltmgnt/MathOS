"""Run pinned Lean and require the exact scoped declarations' axiom reports."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "formal/TGADualAcceptance.lean"
ENCODING = ROOT / "formal/TGACoverageEncoding.lean"
NAMES = (
    "grounded_contains_enabled", "grounded_contains_external", "grounded_closed",
    "grounded_least", "grounded_target_monotone", "completion_local_minimal",
    "blocker_local_minimal", "coverage_iff_no_uncovered",
    "completion_characterization", "blocker_characterization", "dual_acceptance",
    "trace_sound", "trace_contains_seeds", "saturated_trace_exact",
)
ENCODING_NAMES = ("mapped_clause_iff", "encoded_cnf_iff", "opposite_iff_not_all", "coverage_encoding_iff",
                  "falsified_not_true", "conflict_unsat", "unit_unsat", "split_unsat",
                  "refutation_sound", "root_refutation_unsat", "root_refutation_no_uncovered")
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(output, namespace="TGADual", names=NAMES):
    rows = {}
    for name in names:
        target = namespace + "." + name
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
    encoding_source = ENCODING.read_bytes()
    ver = subprocess.run(["lean", "--version"], capture_output=True, text=True, timeout=15)
    require(ver.returncode == 0 and ver.stdout.startswith("Lean (version 4.14.0"),
            "wrong Lean toolchain")
    result = subprocess.run(["lean", "-DwarningAsError=true", str(SOURCE)],
                            capture_output=True, text=True, timeout=120)
    (output / "lean-stdout.txt").write_text(result.stdout, encoding="utf-8")
    (output / "lean-stderr.txt").write_text(result.stderr, encoding="utf-8")
    require(result.returncode == 0, "Lean compilation failed")
    rows = parse(result.stdout)
    encoding_result = subprocess.run(["lean", "-DwarningAsError=true", str(ENCODING)],
                                     capture_output=True, text=True, timeout=120)
    (output / "encoding-stdout.txt").write_text(encoding_result.stdout, encoding="utf-8")
    (output / "encoding-stderr.txt").write_text(encoding_result.stderr, encoding="utf-8")
    require(encoding_result.returncode == 0, "Lean encoding compilation failed")
    rows.update(parse(encoding_result.stdout, "TGACoverage", ENCODING_NAMES))
    require(SOURCE.read_bytes() == source and ENCODING.read_bytes() == encoding_source,
            "source changed")
    subject = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD^{tree}"], text=True).strip()
    report = {"schema": "remetheon.tga.dual-formal/1", "subject": subject, "tree": tree,
              "source_sha256": hashlib.sha256(source).hexdigest(),
              "encoding_source_sha256": hashlib.sha256(encoding_source).hexdigest(),
              "lean_version": ver.stdout.strip(),
              "theorem_axioms": rows, "theorem_count": len(rows),
              "scope": "abstract least closure and dual-family acceptance, conditional on monotonicity and no uncovered selection",
              "abstract_signed_encoding_verified": True, "abstract_saturated_trace_verified": True,
              "abstract_search_rules_verified": True, "abstract_refutation_induction_verified": True,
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
