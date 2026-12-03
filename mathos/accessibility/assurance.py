"""Evidence-bound accessibility checklist for a specific release.

Hashes establish artifact integrity, not the truth of an observation.
No disability data or user identity is required.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

REQUIREMENTS = {
    "keyboard": ("Keyboard and focus navigation", True),
    "screen_reader": ("Independent screen reader task completion", True),
    "math": ("Equivalent mathematical notation and proof navigation", True),
    "braille": ("Refreshable Braille interoperability", False),
    "low_vision": ("Zoom, reflow and contrast", True),
    "documents": ("Accessible full documents and exports", True),
    "contact": ("Accessible accommodation and human support channel", True),
    "contract": ("Independent review, explicit consent and record access", True),
    "privacy": ("Private use without unnecessary disability disclosure", True),
}
HEX = re.compile(r"[0-9a-f]{64}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def assess(release, observations, evidence_root):
    """Return gaps, verified coverage, and release blockers.

    Observations are explicit human-reviewed pass/fail records; no record
    counts without a matching artifact. Unknown, stale or corrupt evidence
    fails closed. The caller must independently authenticate reviewers.
    """
    if not isinstance(release, str) or not release.strip():
        raise ValueError("A release identifier is required")
    if not isinstance(observations, dict) or set(observations) - set(REQUIREMENTS):
        raise ValueError("Unknown requirements or invalid observations")
    root = Path(evidence_root).resolve()
    verified, gaps, blockers = [], {}, []
    for key, (label, critical) in REQUIREMENTS.items():
        item = observations.get(key)
        reason = "missing evidence"
        if isinstance(item, dict):
            reason = "not a passing reviewed observation"
            if (item.get("status") == "pass" and item.get("release") == release
                    and item.get("reviewed") is True
                    and isinstance(item.get("method"), str) and item["method"].strip()
                    and isinstance(item.get("artifact"), str)
                    and isinstance(item.get("sha256"), str)
                    and HEX.fullmatch(item["sha256"])):
                reason = "artifact missing, unsafe, or digest mismatch"
                try:
                    path = (root / item["artifact"]).resolve()
                    if (not Path(item["artifact"]).is_absolute()
                            and root in path.parents and path.is_file()
                            and digest(path.read_bytes()) == item["sha256"]):
                        verified.append(key)
                        continue
                except (OSError, ValueError, RuntimeError):
                    pass
        gaps[key] = {"requirement": label, "reason": reason, "critical": critical}
        if critical:
            blockers.append(key)
    return {"release": release, "verified": verified, "gaps": gaps,
            "coverage_percent": 100 * len(verified) / len(REQUIREMENTS),
            "critical_blockers": blockers, "release_gate": "blocked" if blockers else "review_required",
            "legal_compliance": "not_determined"}


def contract_review_packet(text, *, electronic_records_disclosed=False,
                           access_confirmed=False, explicit_intent=False,
                           retention_available=False):
    """Preserve full text and evaluate prerequisites; never sign or infer assent."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Full contract text is required")
    checks = {"electronic_records_disclosed": electronic_records_disclosed is True,
              "access_confirmed": access_confirmed is True,
              "explicit_intent": explicit_intent is True,
              "retention_available": retention_available is True}
    return {"full_text": text, "sha256": digest(text.encode("utf-8")),
            "missing": [key for key, passed in checks.items() if not passed],
            "ready_for_human_review": all(checks.values()), "signed": False,
            "legal_validity": "not_determined"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--require-reviewed", action="store_true",
                        help="Exit nonzero when any registered requirement is unresolved")
    args = parser.parse_args()
    register = json.loads(args.register.read_text(encoding="utf-8"))
    result = assess(register["release"], register["observations"], args.evidence_root)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(args.require_reviewed and bool(result["gaps"]))


if __name__ == "__main__":
    raise SystemExit(main())
