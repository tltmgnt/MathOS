"""Finite TGA of the learner-facing interface, not a competitor rating."""
import argparse
import json
from pathlib import Path

from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.tga_level6 import report, replay, digest

# Source observations are not acceptance evidence. All integration gates remain open.
GATES = {
    "workspace": ("Unified accessible workspace and session lifecycle", "partial", "mathos/web.py"),
    "notation": ("Editable typeset mathematical notation", "not_found", "mathos/web.py"),
    "capture": ("Image ingestion and confirmed mathematical OCR", "not_found", "mathos/web.py"),
    "canvas": ("Scratchpad, annotation and region selection", "not_found", "mathos/web.py"),
    "voice": ("Speech input and accessible spoken output", "not_found", "mathos/web.py"),
    "tutor": ("Contextual hints, follow-up and alternative derivations", "partial", "mathos/core.py"),
    "verification": ("Per-step evidence and explicit unsupported-result states", "partial", "mathos/core.py"),
    "learning": ("Curriculum-grounded practice and private learner progression", "partial", "curriculum/academy/PROGRESSION.md"),
    "privacy": ("Independent privacy, security and accessibility acceptance", "open", "apps/tect_x_faculty_review/SCHOLAR.md"),
    "research": ("Interactive proof evidence and research navigation", "partial", "apps/tect_x_faculty_review/EVIDENCE_INSPECTOR.md"),
}
PREREQUISITES = {
    "workspace": (), "notation": ("workspace",), "capture": ("workspace", "notation"),
    "canvas": ("workspace", "capture"), "voice": ("workspace",),
    "tutor": ("workspace", "notation"), "verification": ("tutor",),
    "learning": ("tutor", "privacy"), "privacy": (),
    "research": ("workspace", "verification", "privacy"),
}
TARGETS = {
    "typed_tutor": (("workspace", "notation", "tutor", "verification", "privacy"),),
    "visual_tutor": (("typed_tutor", "capture", "canvas"),),
    "accessible_entry": (("typed_tutor",), ("visual_tutor",), ("workspace", "voice", "tutor", "verification", "privacy")),
    "multimodal": (("visual_tutor", "voice"),),
    "learner": (("multimodal", "learning"),),
    "unified": (("learner", "research"),),
}


def graph():
    nodes = {k: Claim(label, "open", note=f"Source observation: {state}; {path}. Acceptance pending.")
             for k, (label, state, path) in GATES.items()}
    nodes.update({k: Claim(k.replace("_", " "), "derived", routes,
                           "Authored interface acceptance model, not mathematical proof")
                  for k, routes in TARGETS.items()})
    return nodes


def analyze():
    nodes = graph()
    reports = {}
    for target in TARGETS:
        packet = report(nodes, target)
        if packet.get("finite_oracle", {}).get("status") != "PASS":
            raise ValueError("Interface TGA oracle did not pass")
        replay(packet)
        reports[target] = packet
    descendants = {k: set() for k in GATES}
    for gate in GATES:
        stack = list(PREREQUISITES[gate])
        seen = set()
        while stack:
            parent = stack.pop()
            if parent == gate:
                raise ValueError("Scheduling cycle")
            if parent not in seen:
                seen.add(parent)
                descendants[parent].add(gate)
                stack.extend(PREREQUISITES[parent])
    frontier = sorted((k for k in GATES if not PREREQUISITES[k]),
                      key=lambda k: (-len(descendants[k]), k))
    body = {
        "schema": "mathos.interface-gap/1",
        "scope": "Static authored source observations; no live competitor test or acceptance certification",
        "reference": "https://www.educationinsidermagazine.com/mathos-ai-2026",
        "observations": {k: {"label": v[0], "source_status": v[1], "path": v[2]}
                         for k, v in GATES.items()},
        "open_gates": sorted(GATES), "verified_gate_count": 0,
        "frontier": [{"gate": k, "downstream_count": len(descendants[k])} for k in frontier],
        "blocked": {k: sorted(v) for k, v in PREREQUISITES.items() if v},
        "reports": reports,
    }
    return {"body": body, "digest": digest(body)}


def verify(packet):
    """Replay the fixed model; caller assertions cannot close a gate."""
    return packet == analyze()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        if not verify(json.loads(args.verify.read_text(encoding="utf-8"))):
            parser.exit(1, "Interface report does not reproduce\n")
        print("Interface report reproduced; no acceptance certification")
    else:
        print(json.dumps(analyze(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
