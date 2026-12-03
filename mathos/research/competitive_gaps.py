"""Evidence-gated Topological Gap Analysis for competitive research readiness.

This graph is an engineering acceptance model, not a mathematical proof or
a ranking against competitors. No caller-supplied Boolean can close a gate.
Two scoped gates have artifact verifiers and consolidation has a live
GitHub evidence check; remaining gates require separate independent evidence.
"""
import argparse
import json
from pathlib import Path

from remetheon.memory.theorem_memory import _digest
from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.tga_level6 import report, replay
from mathos.research.benchmark_coverage import audit
from mathos.research.theorem_benchmark import verify_package

GATES = {
    "inventory": "Exact frozen external test inventory mapped without omissions or duplicates",
    "proof_replay": "At least one resolved external-policy benchmark proof independently kernel-replayed",
    "live_provider": "Real pinned learned prover evaluated with independently recorded execution",
    "competitive_results": "Full held-out comparative trials under documented equal resource budgets",
    "semantic_refinement": "End-to-end formally verified translation and domain certificate semantics",
    "consolidation": "Integrated release with all selected research branches and fresh CI",
    "distributed": "Authenticated multi-host operation, recovery, key rotation and isolation exercised",
    "hosted": "Deployed researcher interface connected to verified backend with access controls",
    "security": "Independent security, robustness and resource-exhaustion evaluation",
    "independent_review": "Independent semantic, novelty and scientific review of exact release evidence",
}
# Prerequisites here are scheduling requirements, not logical implications.
PREREQUISITES = {
    "inventory": (), "proof_replay": (), "live_provider": (),
    "competitive_results": ("inventory", "proof_replay", "live_provider"),
    "semantic_refinement": (), "consolidation": (),
    "distributed": ("consolidation",),
    "hosted": ("consolidation", "distributed"),
    "security": ("distributed", "hosted"),
    "independent_review": ("competitive_results", "semantic_refinement", "security"),
}
TARGETS = {
    "proof_assurance": ("proof_replay", "semantic_refinement"),
    "competitive_evaluation": ("inventory", "proof_replay", "live_provider", "competitive_results"),
    "deployment": ("consolidation", "distributed", "hosted", "security"),
    "excellence": ("proof_assurance", "competitive_evaluation", "deployment", "independent_review"),
}
SCOPE = "Finite authored engineering gates; closure is not a 10/10 rating or a Millennium proof"


def _checked_evidence(bundle, *, lean=None, mathlib_root=None, timeout=60):
    """Recompute scoped checks; external authorship and execution are not inferred."""
    if bundle is None:
        return {}
    if type(bundle) is not dict or set(bundle) != {"manifest", "corpus", "package"}:
        raise ValueError("expected exact inventory, corpus and proof package")
    manifest, corpus, package = (bundle[k] for k in ("manifest", "corpus", "package"))
    coverage = audit(manifest, corpus)
    checked = {}
    if coverage["exact_inventory_coverage"]:
        checked["inventory"] = {
            "evidence": _digest(coverage),
            "scope": "Inventory supplied by caller; independent curation and semantic mapping not verified",
        }
    if package is not None:
        if not verify_package(corpus, coverage["corpus_sha256"], package, lean=lean,
                              mathlib_root=mathlib_root, timeout=timeout):
            raise ValueError("benchmark proof package failed fresh replay")
        resolved = [r for r in package["results"]
                    if r["policy"] == "external_proposer" and r["score"] == "matched"
                    and r["direction"] in ("prove", "refute")]
        if resolved:
            checked["proof_replay"] = {
                "evidence": _digest(package),
                "scope": "Exact resolved proof content, not evidence a live model generated it",
                "resolved_cases": len(resolved),
            }
    return checked


def _graph(checked):
    graph = {k: Claim(label, "established_external" if k in checked else "open",
                      note=(checked[k]["scope"] if k in checked else "Acceptance evidence not verified"))
             for k, label in GATES.items()}
    for k, deps in TARGETS.items():
        graph[k] = Claim(k.replace("_", " ").title(), "derived", (deps,),
                         "Engineering acceptance model only")
    return graph


def analyze(bundle=None, *, lean=None, mathlib_root=None, timeout=60, release_sha=None):
    checked = _checked_evidence(bundle, lean=lean, mathlib_root=mathlib_root, timeout=timeout)
    release_audit = None
    if release_sha is not None:
        from mathos.research.release_evidence import audit
        release_audit = audit(release_sha)
        if release_audit["accepted"]:
            checked["consolidation"] = {
                "evidence": _digest(release_audit),
                "scope": "Fixed integration PR ancestry and required exact-main-run GitHub CI; not independent runner attestation",
                "release_sha": release_sha,
            }
    graph = _graph(checked)
    packets = {k: report(graph, k) for k in TARGETS}
    for packet in packets.values():
        if packet.get("finite_oracle", {}).get("status") != "PASS":
            raise ValueError("competitive gap oracle did not pass")
        replay(packet)
    remaining = sorted(set(GATES) - set(checked))
    if packets["excellence"]["minimal_completion_sets"] != [remaining]:
        raise ValueError("independent completion union mismatch")
    # Scheduling fanout counts distinct downstream gates, not mathematical difficulty.
    descendants = {k: set() for k in GATES}
    for k in GATES:
        stack, seen = list(PREREQUISITES[k]), set()
        while stack:
            p = stack.pop()
            if p == k:
                raise ValueError("scheduling cycle")
            if p not in seen:
                seen.add(p)
                descendants[p].add(k)
                stack.extend(PREREQUISITES[p])
    frontier = [k for k in remaining if set(PREREQUISITES[k]) <= set(checked)]
    frontier.sort(key=lambda k: (-len(descendants[k] - set(checked)), k))
    body = {"version": "competitive-gap-analysis/v1", "scope": SCOPE,
            "evidence": checked, "open_gates": remaining,
            "gate_count": len(GATES), "verified_gate_count": len(checked),
            "frontier": [{"gate": k, "unblocks_downstream": len(descendants[k] - set(checked))}
                         for k in frontier],
            "blocked": {k: sorted(set(PREREQUISITES[k]) - set(checked))
                        for k in remaining if k not in frontier},
            "reports": packets, "canonical_claim_promotions": 0,
            "competitive_rating": "not_measured"}
    if release_audit is not None:
        body["release_audit"] = release_audit
    return {"body": body, "digest": _digest(body)}


def verify(packet, bundle=None, *, lean=None, mathlib_root=None, timeout=60, release_sha=None):
    """Reconstruct from independently supplied inputs; a rehashed verdict is not evidence."""
    try:
        return packet == analyze(bundle, lean=lean, mathlib_root=mathlib_root,
                                 timeout=timeout, release_sha=release_sha)
    except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
        return False


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence", type=Path)
    p.add_argument("--mathlib-root")
    p.add_argument("--release-sha", help="opt in to live GitHub release evidence")
    p.add_argument("--lean")
    p.add_argument("--timeout", type=float, default=60)
    p.add_argument("--output", type=Path)
    p.add_argument("--verify", type=Path)
    args = p.parse_args(argv)
    bundle = json.loads(args.evidence.read_text()) if args.evidence else None
    kwargs = dict(lean=args.lean, mathlib_root=args.mathlib_root, timeout=args.timeout,
                  release_sha=args.release_sha)
    if args.verify:
        if args.output:
            p.error("choose output or verify")
        if not verify(json.loads(args.verify.read_text()), bundle, **kwargs):
            p.exit(1, "gap report did not reproduce\n")
        print("competitive gap report reproduced; no mathematical certification")
        return
    result = analyze(bundle, **kwargs)
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2, sort_keys=True)
            f.write("\n")
    else:
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
