"""Validate a scheduled research report before data-only publication.

This is a provenance and status check, not a proof checker.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from mathos.research.agentic_clay import (
    TARGETS_PATH, OBLIGATIONS, HYPOTHESES, ROUTES_PATH, EXTERNAL_PATH,
    read_checkpoint, _prior_candidate,
)

TRACKS = (
    "Riemann", "P-versus-NP", "Navier-Stokes", "Yang-Mills",
    "Hodge", "Birch-Swinnerton-Dyer", "Poincare",
)


def validate_publication(report, track):
    """Accept only a single live, unverified packet with current source hashes."""
    if track not in TRACKS or type(report) is not dict:
        raise ValueError("invalid autonomous research track/report")
    if (report.get("provider") != "openai_responses"
            or report.get("ai_generated") is not True
            or report.get("selected_tracks") != [track]
            or report.get("clay_prize_readiness") != "NOT_ELIGIBLE"):
        raise ValueError("expected one live unverified research track")
    rounds = report.get("max_rounds")
    cap = report.get("max_model_calls")
    calls = report.get("bounded_model_calls")
    if (type(rounds) is not int or not 1 <= rounds <= 3
            or type(cap) is not int or cap != 1 + 3 * rounds
            or type(calls) is not int or not 4 <= calls <= cap
            or (calls - 1) % 3):
        raise ValueError("invalid session allowance")
    hashes = {name: hashlib.sha256(path.read_bytes()).hexdigest()
              for name, path in (
                  ("clay_targets", TARGETS_PATH), ("obligations", OBLIGATIONS),
                  ("hypotheses", HYPOTHESES), ("routes", ROUTES_PATH),
                  ("external", EXTERNAL_PATH))}
    packets = report.get("packets")
    if type(packets) is not list or len(packets) != 1 or type(packets[0]) is not dict:
        raise ValueError("expected exactly one packet")
    packet = packets[0]
    focus = packet.get("research_focus")
    if (type(focus) is not dict or not isinstance(focus.get("route_id"), str)
            or not isinstance(focus.get("claim_id"), str)):
        raise ValueError("invalid focus")
    prior, status = _prior_candidate(report, hashes, track, focus)
    if prior is None or status != "resumed_unverified_context":
        raise ValueError("publication requires current exact source hashes")
    if len(packet["iterations"]) != (calls - 1) // 3:
        raise ValueError("iteration count differs from call receipt")
    for step in packet["iterations"]:
        if type(step) is not dict or any(step.get(k) is not False for k in (
                "model_statement_is_verified", "formal_proof_checked",
                "falsification_plan_executed", "novelty_search_performed",
                "expert_review_performed")):
            raise ValueError("invalid candidate evidence flags")
    if any(packet.get(k) is not False for k in (
            "route_sufficiency_validated", "counterexample_search_completed",
            "novelty_checked", "formal_verification_completed")):
        raise ValueError("unexpected verification claim")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--track", choices=TRACKS, required=True)
    args = parser.parse_args()
    validate_publication(read_checkpoint(args.report), args.track)
    print("Unverified research packet accepted for data-only publication.")


if __name__ == "__main__":
    main()
